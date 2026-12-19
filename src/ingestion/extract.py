"""
Hybrid PDF Extractor for mlops-mena-knowledge-base-messy.pdf.

Root cause discovered via scripts/benchmark_extractors.py:
- Pure English/Latin text & English table cells use standard fonts (Georgia, TimesNewRoman)
  and extract losslessly via PyMuPDF / pdfplumber.
- Arabic body text uses custom Type3 fonts with dotless glyphs + broken ToUnicode mappings
  (\x00), so plain text extraction shatters Arabic letters — while Latin spans and Arabic-Indic
  digits remain intact in the PDF text layer.
- Pages 6 (3c team members) and 15 (Paper Club) contain embedded full-resolution raster
  scan images with zero PDF text layer.

Extraction Strategy (Two-Layer Fusion):
1. Pure English/Latin blocks (including those with only Arabic-Indic digits): lossless PyMuPDF,
   with RTL-reversed Arabic-Indic digit correction.
2. Pure Arabic blocks: 150 DPI crop (+ 6pt horizontal pad + 24px white margin) -> Tesseract
   OCR (lang="ara", tessdata_best). 150 DPI reliably reads bold Arabic Type3 lines.
3. Bilingual Arabic+English blocks: 200 DPI crop (145 DPI fallback) -> Tesseract OCR
   (lang="ara+eng"), PLUS lossless Latin spans & lossless Arabic-Indic digits stored in `meta`
   so downstream cleaning never loses exact English names, URLs, or numbers.
4. Structured tables: pdfplumber grid (logical-order Indic digits translated without reversing!)
   + per-cell adaptive OCR for cells containing Arabic letters + raw digit anchors in `meta`.
5. Embedded raster scan images (Pages 6 & 15): native resolution -> Tesseract OCR (eng+ara).
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import pdfplumber
import pymupdf
import pytesseract
from PIL import Image, ImageOps

from src.config import PROJECT_ROOT, settings

ARABIC_LETTER_RE = re.compile(r"[\u0621-\u064A\u0671-\u06D3\uFB50-\uFDFF\uFE70-\uFEFF]")
INDIC_DIGITS_RUN_RE = re.compile(r"[\u0660-\u0669]+(?:[٬٫.,][\u0660-\u0669]+)?")
LATIN_WORD_RE = re.compile(r"[A-Za-z]{2,}")
BIDI_CONTROL_RE = re.compile(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]")

ARABIC_TO_WESTERN = str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789.,")


def configure_tesseract() -> tuple[str | None, str | None]:
    """Locate Tesseract executable and tessdata directory cross-platform (Windows & Linux)."""
    candidates = [
        os.getenv("TESSERACT_CMD", ""),
        shutil.which("tesseract") or "",
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
    ]
    tess_cmd = next((c for c in candidates if c and Path(c).exists()), None)
    if tess_cmd:
        pytesseract.pytesseract.tesseract_cmd = tess_cmd

    local_tessdata = PROJECT_ROOT / ".tessdata"
    tessdata_dir: str | None = None
    if (local_tessdata / "ara.traineddata").exists() and (local_tessdata / "eng.traineddata").exists():
        tessdata_dir = str(local_tessdata)
    elif os.getenv("TESSDATA_PREFIX"):
        tessdata_dir = os.getenv("TESSDATA_PREFIX")

    return tess_cmd, tessdata_dir


def ocr_image(img: Image.Image, lang: str = "ara+eng", psm: int = 6, tessdata_dir: str | None = None) -> str:
    """Run Tesseract OCR on a PIL Image with optional local tessdata_best directory."""
    if tessdata_dir:
        os.environ["TESSDATA_PREFIX"] = str(tessdata_dir)
    config = f"--psm {psm} --oem 3"
    text = pytesseract.image_to_string(img, lang=lang, config=config)
    text = BIDI_CONTROL_RE.sub("", text)
    return text.strip()


def _crop_bbox_to_pil(
    page: pymupdf.Page,
    bbox: tuple[float, float, float, float],
    dpi: int = 150,
    pad_x: float = 6.0,
    pad_y: float = 2.0,
    white_border: int = 24,
) -> Image.Image:
    rect = pymupdf.Rect(
        max(0.0, bbox[0] - pad_x),
        max(0.0, bbox[1] - pad_y),
        min(page.rect.width, bbox[2] + pad_x),
        min(page.rect.height, bbox[3] + pad_y),
    )
    pix = page.get_pixmap(clip=rect, dpi=dpi, alpha=False)
    img = Image.open(io.BytesIO(pix.tobytes("png")))
    if white_border > 0:
        img = ImageOps.expand(img, border=white_border, fill="white")
    return img


def _run_ocr_job(job: tuple[Image.Image, Image.Image | None, str, int, str | None]) -> str:
    img_primary, img_fallback, lang, psm, tessdata_dir = job
    text = ocr_image(img_primary, lang=lang, psm=psm, tessdata_dir=tessdata_dir)
    if len(text) < 2 and img_fallback is not None:
        text = ocr_image(img_fallback, lang=lang, psm=6, tessdata_dir=tessdata_dir)
    return text


def _plain_block_text(block_dict: dict[str, Any]) -> str:
    lines_out: list[str] = []
    for line in block_dict.get("lines", []):
        line_str = "".join(span.get("text", "") for span in line.get("spans", []))
        if line_str.strip():
            lines_out.append(line_str.rstrip())
    return "\n".join(lines_out).strip()


def _extract_latin_spans(block_dict: dict[str, Any]) -> list[str]:
    spans_out: list[str] = []
    for line in block_dict.get("lines", []):
        for s in line.get("spans", []):
            txt = s.get("text", "").strip()
            if txt and not ARABIC_LETTER_RE.search(txt) and LATIN_WORD_RE.search(txt):
                spans_out.append(txt)
    return spans_out


def _fix_rtl_indic_digits_in_pymupdf(text: str) -> str:
    """In PyMuPDF raw spans, Arabic-Indic digits are stored visually reversed (e.g. '٠٠٠٤' -> '4000')."""
    def _repl(match: re.Match[str]) -> str:
        return match.group(0)[::-1].translate(ARABIC_TO_WESTERN)
    return INDIC_DIGITS_RUN_RE.sub(_repl, text)


def _extract_pymupdf_indic_digits(plain: str) -> list[str]:
    return [m.group(0)[::-1].translate(ARABIC_TO_WESTERN) for m in INDIC_DIGITS_RUN_RE.finditer(plain)]


def _extract_pdfplumber_indic_digits(raw_cell: str) -> list[str]:
    """In pdfplumber cells, Arabic-Indic digits are ALREADY in logical order (e.g. '٩٠٠+' -> '900+')."""
    return [m.group(0).translate(ARABIC_TO_WESTERN) for m in INDIC_DIGITS_RUN_RE.finditer(raw_cell)]


def _bbox_overlaps(a: tuple[float, float, float, float], b: tuple[float, float, float, float], margin: float = 2.0) -> bool:
    return not (
        a[2] <= b[0] + margin
        or a[0] >= b[2] - margin
        or a[3] <= b[1] + margin
        or a[1] >= b[3] - margin
    )


@dataclass
class ExtractedBlock:
    page: int
    kind: str  # "text", "table", "image_ocr"
    bbox: list[float]
    y_norm_top: float
    y_norm_bottom: float
    method: str
    text: str = ""
    rows: list[list[str]] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)


def extract_pdf(pdf_path: Path | None = None, output_json: Path | None = None, max_workers: int = 4) -> dict[str, Any]:
    """Run hybrid extraction across every page of the PDF with parallel OCR execution."""
    pdf_path = pdf_path or settings.raw_pdf_path
    tess_cmd, tessdata_dir = configure_tesseract()
    if not tess_cmd:
        raise RuntimeError(
            "Tesseract OCR executable not found. Install Tesseract OCR (ara+eng) or set TESSERACT_CMD."
        )
    if tessdata_dir:
        os.environ["TESSDATA_PREFIX"] = str(tessdata_dir)

    doc = pymupdf.open(pdf_path)
    plumber_doc = pdfplumber.open(pdf_path)

    pages_blocks: list[list[ExtractedBlock]] = []
    pages_dims: list[tuple[float, float]] = []
    # Pending OCR tasks: (target_type, page_idx, block_idx, row_idx, col_idx, job_tuple)
    ocr_tasks: list[tuple[str, int, int, int, int, tuple[Image.Image, Image.Image | None, str, int, str | None]]] = []

    stats = {
        "pymupdf_blocks": 0,
        "ocr_ara_blocks": 0,
        "ocr_bilingual_blocks": 0,
        "table_blocks": 0,
        "ocr_table_cells": 0,
        "image_ocr_blocks": 0,
    }

    for idx in range(len(doc)):
        page_num = idx + 1
        fitz_page = doc[idx]
        plumber_page = plumber_doc.pages[idx]
        pw, ph = fitz_page.rect.width, fitz_page.rect.height
        pages_dims.append((pw, ph))

        blocks: list[ExtractedBlock] = []

        # 1. Tables via pdfplumber
        table_bboxes: list[tuple[float, float, float, float]] = []
        found_tables = plumber_page.find_tables()
        for t_idx, tbl in enumerate(found_tables):
            tbbox = tuple(float(v) for v in tbl.bbox)
            table_bboxes.append(tbbox)
            raw_rows = tbl.extract() or []
            clean_rows: list[list[str]] = []
            cell_raw_digits: dict[str, list[str]] = {}
            used_cell_ocr = False
            blk_idx = len(blocks)

            for r_i, (r_obj, raw_row) in enumerate(zip(tbl.rows, raw_rows)):
                out_row: list[str] = []
                for c_i, (cell_bbox, cell_val) in enumerate(zip(r_obj.cells, raw_row)):
                    val = (cell_val or "").strip()
                    if val and ARABIC_LETTER_RE.search(val) and cell_bbox is not None:
                        raw_digs = _extract_pdfplumber_indic_digits(val)
                        if raw_digs:
                            cell_raw_digits[f"{r_i},{c_i}"] = raw_digs
                        cb = tuple(float(v) for v in cell_bbox)
                        inner_cb = (cb[0] + 1.8, cb[1] + 1.8, cb[2] - 1.8, cb[3] - 1.8)
                        if inner_cb[2] > inner_cb[0] + 4 and inner_cb[3] > inner_cb[1] + 4:
                            has_latin = bool(LATIN_WORD_RE.search(val))
                            cell_lang = "ara+eng" if has_latin else "ara"
                            dpi1 = 155 if cell_lang == "ara" else 200
                            img1 = _crop_bbox_to_pil(fitz_page, inner_cb, dpi=dpi1, pad_x=0.0, pad_y=0.0)
                            img2 = _crop_bbox_to_pil(fitz_page, inner_cb, dpi=135, pad_x=0.0, pad_y=0.0)
                            # Always use psm 6 for table cells (handles both 1-line and 2-line cells cleanly)
                            ocr_tasks.append(("cell", idx, blk_idx, r_i, c_i, (img1, img2, cell_lang, 6, tessdata_dir)))
                            used_cell_ocr = True
                            stats["ocr_table_cells"] += 1
                    elif val and INDIC_DIGITS_RUN_RE.search(val):
                        # pdfplumber Indic digits are ALREADY in logical order!
                        val = re.sub(r"\s+", " ", val).translate(ARABIC_TO_WESTERN).strip()
                    else:
                        val = re.sub(r"\s+", " ", val).strip()
                    out_row.append(val)
                clean_rows.append(out_row)

            meta_tbl: dict[str, Any] = {"table_index": t_idx}
            if cell_raw_digits:
                meta_tbl["cell_raw_digits"] = cell_raw_digits

            blocks.append(
                ExtractedBlock(
                    page=page_num,
                    kind="table",
                    bbox=[round(v, 2) for v in tbbox],
                    y_norm_top=round(tbbox[1] / ph, 4),
                    y_norm_bottom=round(tbbox[3] / ph, 4),
                    method="pdfplumber+ocr" if used_cell_ocr else "pdfplumber",
                    rows=clean_rows,
                    meta=meta_tbl,
                )
            )
            stats["table_blocks"] += 1

        # 2. Text blocks via PyMuPDF
        page_dict = fitz_page.get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT)
        raw_text_blocks = [b for b in page_dict.get("blocks", []) if b.get("type") == 0]

        for b in raw_text_blocks:
            bb = tuple(float(v) for v in b["bbox"])
            if any(_bbox_overlaps(bb, tb, margin=3.0) for tb in table_bboxes):
                continue

            plain = _plain_block_text(b)
            if not plain:
                continue

            has_ar_letters = bool(ARABIC_LETTER_RE.search(plain))
            raw_indic_nums = _extract_pymupdf_indic_digits(plain)
            meta_txt: dict[str, Any] = {}
            if raw_indic_nums:
                meta_txt["raw_indic_digits"] = raw_indic_nums

            if has_ar_letters:
                has_latin = bool(LATIN_WORD_RE.search(plain))
                lang = "ara+eng" if has_latin else "ara"
                if has_latin:
                    meta_txt["raw_latin_spans"] = _extract_latin_spans(b)
                is_single = len(b.get("lines", [])) == 1
                psm = 7 if (is_single and lang == "ara") else 6
                dpi1 = 150 if lang == "ara" else 200
                img1 = _crop_bbox_to_pil(fitz_page, bb, dpi=dpi1, pad_x=6.0, pad_y=2.0)
                img2 = _crop_bbox_to_pil(fitz_page, bb, dpi=135, pad_x=6.0, pad_y=2.0)

                blk_idx = len(blocks)
                blocks.append(
                    ExtractedBlock(
                        page=page_num,
                        kind="text",
                        bbox=[round(v, 2) for v in bb],
                        y_norm_top=round(bb[1] / ph, 4),
                        y_norm_bottom=round(bb[3] / ph, 4),
                        method=f"pymupdf+ocr({lang})",
                        text="",
                        meta=meta_txt,
                    )
                )
                ocr_tasks.append(("text", idx, blk_idx, -1, -1, (img1, img2, lang, psm, tessdata_dir)))
                if lang == "ara":
                    stats["ocr_ara_blocks"] += 1
                else:
                    stats["ocr_bilingual_blocks"] += 1
            else:
                text = _fix_rtl_indic_digits_in_pymupdf(plain)
                blocks.append(
                    ExtractedBlock(
                        page=page_num,
                        kind="text",
                        bbox=[round(v, 2) for v in bb],
                        y_norm_top=round(bb[1] / ph, 4),
                        y_norm_bottom=round(bb[3] / ph, 4),
                        method="pymupdf",
                        text=text,
                        meta=meta_txt,
                    )
                )
                stats["pymupdf_blocks"] += 1

        # 3. Embedded raster scan images (Pages 6 & 15)
        for img_idx, img_info in enumerate(fitz_page.get_images(full=True)):
            xref = img_info[0]
            img_rects = fitz_page.get_image_rects(xref)
            ibbox = (
                tuple(float(v) for v in img_rects[0])
                if img_rects
                else (0.0, ph * 0.3, pw, ph * 0.7)
            )
            base_img = doc.extract_image(xref)
            pil_img = Image.open(io.BytesIO(base_img["image"]))
            blk_idx = len(blocks)
            blocks.append(
                ExtractedBlock(
                    page=page_num,
                    kind="image_ocr",
                    bbox=[round(v, 2) for v in ibbox],
                    y_norm_top=round(ibbox[1] / ph, 4),
                    y_norm_bottom=round(ibbox[3] / ph, 4),
                    method="image_ocr",
                    text="",
                    meta={
                        "xref": xref,
                        "image_index": img_idx,
                        "width": pil_img.width,
                        "height": pil_img.height,
                    },
                )
            )
            ocr_tasks.append(("image", idx, blk_idx, -1, -1, (pil_img, None, "eng+ara", 6, tessdata_dir)))
            stats["image_ocr_blocks"] += 1

        pages_blocks.append(blocks)

    doc.close()
    plumber_doc.close()

    # Execute all OCR jobs in parallel across worker threads!
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        ocr_results = list(pool.map(_run_ocr_job, [t[5] for t in ocr_tasks]))

    for (target_type, p_idx, b_idx, r_i, c_i, _), ocr_text in zip(ocr_tasks, ocr_results):
        blk = pages_blocks[p_idx][b_idx]
        if target_type == "cell":
            if ocr_text:
                blk.rows[r_i][c_i] = re.sub(r"\s+", " ", ocr_text).strip()
        else:
            blk.text = ocr_text

    pages_out: list[dict[str, Any]] = []
    for idx, (blocks, (pw, ph)) in enumerate(zip(pages_blocks, pages_dims)):
        # Drop any empty text blocks and sort in reading order
        non_empty = [b for b in blocks if b.kind == "table" or b.text.strip()]
        non_empty.sort(key=lambda blk: (round(blk.bbox[1], 1), round(blk.bbox[0], 1)))
        pages_out.append(
            {
                "page": idx + 1,
                "width": round(pw, 2),
                "height": round(ph, 2),
                "blocks": [asdict(blk) for blk in non_empty],
            }
        )

    result = {
        "source_pdf": pdf_path.name,
        "num_pages": len(pages_out),
        "tesseract_cmd": tess_cmd,
        "tessdata_dir": tessdata_dir,
        "stats": stats,
        "pages": pages_out,
    }

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    return result


if __name__ == "__main__":
    out_path = settings.processed_dir / "extracted_raw.json"
    data = extract_pdf(output_json=out_path)
    print("Extraction complete:", json.dumps(data["stats"], ensure_ascii=False))
    print(f"Saved to {out_path}")
