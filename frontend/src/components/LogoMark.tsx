import React from "react";

interface LogoMarkProps {
  size?: "sm" | "md";
}

export function LogoMark({ size = "md" }: LogoMarkProps) {
  const boxClass =
    size === "sm"
      ? "h-8 w-8 rounded-lg p-1"
      : "h-10 w-10 rounded-[10px] p-1.5";
  const imgSize = size === "sm" ? 24 : 28;

  return (
    <div
      className={`${boxClass} aspect-square shrink-0 bg-white border border-[var(--line)] shadow-[0_1px_3px_rgba(8,20,46,0.08)] flex items-center justify-center`}
    >
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src="/mlops-mena-logo.webp"
        alt="MLOps MENA"
        width={imgSize}
        height={imgSize}
        decoding="async"
        className="h-full w-full object-contain"
      />
    </div>
  );
}
