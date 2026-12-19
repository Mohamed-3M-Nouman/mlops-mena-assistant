"""
Centralized configuration for MLOps MENA Assistant.
Reads settings from environment variables / .env file with safe $0 defaults.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv_if_present(env_path: Path) -> None:
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


PROJECT_ROOT = Path(__file__).resolve().parents[1]
_load_dotenv_if_present(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    project_root: Path = PROJECT_ROOT
    raw_pdf_path: Path = field(
        default_factory=lambda: PROJECT_ROOT / "data" / "raw" / "mlops-mena-knowledge-base-messy.pdf"
    )
    processed_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "data" / "processed")
    index_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "data" / "index")

    # Primary LLM: Sovereign Egypt (Qwen Free Tier — 4M free tokens)
    sovereign_api_key: str = field(default_factory=lambda: os.getenv("SOVEREIGN_API_KEY", ""))
    sovereign_base_url: str = field(
        default_factory=lambda: os.getenv("SOVEREIGN_BASE_URL", "https://backend.sovereigneg.com/v1")
    )
    sovereign_llm_model: str = field(
        default_factory=lambda: os.getenv("SOVEREIGN_LLM_MODEL", "SovereignEG/Qwen4-35B-A3B")
    )

    # Fallback LLM 1: Groq Free Tier
    groq_api_key: str = field(default_factory=lambda: os.getenv("GROQ_API_KEY", ""))
    groq_llm_model: str = field(
        default_factory=lambda: os.getenv("GROQ_LLM_MODEL", "llama-3.3-70b-versatile")
    )

    # Fallback LLM 2: Google Gemini Free Tier
    gemini_api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""))
    gemini_llm_model: str = field(
        default_factory=lambda: os.getenv("GEMINI_LLM_MODEL", "gemini-2.5-flash")
    )

    # Embeddings
    embedding_provider: str = field(default_factory=lambda: os.getenv("EMBEDDING_PROVIDER", "local"))
    local_embedding_model: str = field(
        default_factory=lambda: os.getenv(
            "LOCAL_EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        )
    )
    sovereign_embedding_model: str = field(
        default_factory=lambda: os.getenv("SOVEREIGN_EMBEDDING_MODEL", "")
    )
    gemini_embedding_model: str = field(
        default_factory=lambda: os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")
    )

    # Retrieval
    use_reranker: bool = field(
        default_factory=lambda: os.getenv("USE_RERANKER", "true").lower() in ("1", "true", "yes")
    )
    reranker_model: str = field(
        default_factory=lambda: os.getenv("RERANKER_MODEL", "BAAI/bge-reranker-v2-m3")
    )
    retrieval_top_k: int = field(default_factory=lambda: int(os.getenv("RETRIEVAL_TOP_K", "5")))
    confidence_threshold: float = field(
        default_factory=lambda: float(os.getenv("CONFIDENCE_THRESHOLD", "0.35"))
    )

    # Telegram & Server
    telegram_bot_token: str = field(default_factory=lambda: os.getenv("TELEGRAM_BOT_TOKEN", ""))
    telegram_webhook_secret: str = field(default_factory=lambda: os.getenv("TELEGRAM_WEBHOOK_SECRET", ""))
    public_base_url: str = field(default_factory=lambda: os.getenv("PUBLIC_BASE_URL", ""))
    port: int = field(default_factory=lambda: int(os.getenv("PORT", "7860")))
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))


settings = Settings()
