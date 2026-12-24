import React from "react";

export function HexMotifs() {
  return (
    <>
      {/* Start-side hexagonal node wireframe */}
      <svg
        viewBox="0 0 220 220"
        fill="none"
        aria-hidden="true"
        className="pointer-events-none hidden lg:block absolute start-4 top-1/2 -translate-y-1/2 w-48 h-48 opacity-75 select-none"
      >
        <polygon
          points="75,26 128,56 128,116 75,146 22,116 22,56"
          stroke="var(--line-strong)"
          strokeWidth="1"
          opacity="0.55"
        />
        <polygon
          points="128,86 181,116 181,176 128,206 75,176 75,116"
          stroke="var(--line-strong)"
          strokeWidth="1"
          opacity="0.4"
        />
        <line
          x1="75"
          y1="26"
          x2="128"
          y2="116"
          stroke="var(--line)"
          strokeWidth="1"
          strokeDasharray="3 4"
        />
        <circle cx="75" cy="26" r="3.5" fill="#33cec0" />
        <circle cx="128" cy="116" r="4" fill="#2cacd1" />
        <circle cx="22" cy="116" r="3" fill="#ec9723" />
        <circle cx="128" cy="206" r="3" fill="#33cec0" opacity="0.7" />
      </svg>

      {/* End-side hexagonal node wireframe */}
      <svg
        viewBox="0 0 220 220"
        fill="none"
        aria-hidden="true"
        className="pointer-events-none hidden lg:block absolute end-4 top-1/2 -translate-y-1/2 w-48 h-48 opacity-75 select-none"
      >
        <polygon
          points="145,26 198,56 198,116 145,146 92,116 92,56"
          stroke="var(--line-strong)"
          strokeWidth="1"
          opacity="0.55"
        />
        <polygon
          points="92,86 145,116 145,176 92,206 39,176 39,116"
          stroke="var(--line-strong)"
          strokeWidth="1"
          opacity="0.4"
        />
        <line
          x1="145"
          y1="26"
          x2="92"
          y2="116"
          stroke="var(--line)"
          strokeWidth="1"
          strokeDasharray="3 4"
        />
        <circle cx="145" cy="26" r="3.5" fill="#ec9723" />
        <circle cx="198" cy="116" r="3.5" fill="#33cec0" />
        <circle cx="92" cy="116" r="4" fill="#f5a623" />
        <circle cx="92" cy="206" r="3" fill="#2cacd1" opacity="0.75" />
      </svg>
    </>
  );
}
