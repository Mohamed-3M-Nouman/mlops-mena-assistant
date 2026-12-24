import React from "react";

interface LogoMarkProps {
  size?: "sm" | "md";
}

export function LogoMark({ size = "md" }: LogoMarkProps) {
  const boxClass =
    size === "sm"
      ? "h-8 w-8 rounded-lg p-1"
      : "h-10 w-10 rounded-[10px] p-1.5";

  return (
    <div
      className={`${boxClass} shrink-0 bg-white border border-[var(--line)] shadow-[0_1px_3px_rgba(8,20,46,0.08)] flex items-center justify-center`}
      aria-hidden="true"
    >
      <svg
        viewBox="0 0 48 48"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="h-full w-full"
      >
        {/* Left interlocking teal/cyan concentric loop */}
        <circle
          cx="18.5"
          cy="24"
          r="12.5"
          stroke="#33cec0"
          strokeWidth="2.4"
        />
        <circle
          cx="18.5"
          cy="24"
          r="8.8"
          stroke="#2cacd1"
          strokeWidth="2.1"
          strokeOpacity="0.9"
        />
        <circle
          cx="18.5"
          cy="24"
          r="5.2"
          stroke="#22c3e6"
          strokeWidth="1.7"
          strokeOpacity="0.75"
        />

        {/* Right interlocking amber/gold concentric loop */}
        <circle
          cx="29.5"
          cy="24"
          r="12.5"
          stroke="#ec9723"
          strokeWidth="2.4"
        />
        <circle
          cx="29.5"
          cy="24"
          r="8.8"
          stroke="#f5a623"
          strokeWidth="2.1"
          strokeOpacity="0.9"
        />
        <circle
          cx="29.5"
          cy="24"
          r="5.2"
          stroke="#ec9723"
          strokeWidth="1.7"
          strokeOpacity="0.75"
        />

        {/* Subtle center weave highlight */}
        <path
          d="M24 14.2C26.1 16.7 27.3 20.1 27.3 24C27.3 27.9 26.1 31.3 24 33.8"
          stroke="#33cec0"
          strokeWidth="2"
          strokeLinecap="round"
        />
      </svg>
    </div>
  );
}
