import React from "react";
import type { OpticalMode } from "./api";

interface OpticalCoreProps {
  mode: OpticalMode;
  size?: number;
  reducedMotion?: boolean;
  advancedActive?: boolean;
  onClick?: () => void;
}

/**
 * Procedural Optical Core SVG geometry:
 * - standard: Accurate 3-tomoe Sharingan (crimson iris, orbit ring, 3 evenly spaced curved tomoe at 120 deg)
 * - advanced: Itachi Uchiha's accurate 3-bladed Mangekyo Sharingan (three sweeping sickle blades at 120 deg)
 * - original: Minimalist geometric aperture ring alternative for public distribution
 */
export const OpticalCore: React.FC<OpticalCoreProps> = ({
  mode,
  size = 128,
  reducedMotion = false,
  advancedActive = false,
  onClick,
}) => {
  const isOriginal = mode === "original";
  const isAdvanced = mode === "advanced";

  return (
    <button
      type="button"
      className={`optical-core ${isAdvanced ? "is-advanced" : ""} ${isOriginal ? "is-original" : ""} ${
        reducedMotion ? "reduced-motion" : ""
      }`}
      style={{ width: size, height: size }}
      onClick={onClick}
      aria-label={`ITACHI Optical Core (${mode}${isAdvanced && !advancedActive ? " preview" : ""})`}
      title={
        isAdvanced && !advancedActive
          ? "Mangekyo visual preview — no advanced LLM provider active"
          : `Optical Core: ${mode}`
      }
    >
      <svg viewBox="0 0 200 200" width="100%" height="100%" role="img">
        <defs>
          <radialGradient id="irisGrad" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#991420" />
            <stop offset="58%" stopColor="#C82333" />
            <stop offset="86%" stopColor="#8A101B" />
            <stop offset="100%" stopColor="#260508" />
          </radialGradient>
          <radialGradient id="origGrad" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#14232E" />
            <stop offset="72%" stopColor="#1D3A4C" />
            <stop offset="100%" stopColor="#0C141C" />
          </radialGradient>
        </defs>

        {/* Outer iris */}
        <circle
          cx="100"
          cy="100"
          r="92"
          fill={isOriginal ? "url(#origGrad)" : "url(#irisGrad)"}
          stroke={isOriginal ? "#5ED3F3" : "#0A0A0D"}
          strokeWidth={isOriginal ? "3" : "7"}
        />

        {/* Subtle inner technical ring */}
        <circle
          cx="100"
          cy="100"
          r="84"
          fill="none"
          stroke={isOriginal ? "rgba(94,211,243,0.35)" : "rgba(10,10,13,0.45)"}
          strokeWidth="1.5"
        />

        {/* ORIGINAL public-distribution geometric aperture */}
        {isOriginal && (
          <g className="optical-layer">
            <circle cx="100" cy="100" r="56" fill="none" stroke="#5ED3F3" strokeWidth="1.5" strokeDasharray="8 6" />
            <circle cx="100" cy="100" r="24" fill="#0B1117" stroke="#5ED3F3" strokeWidth="2.5" />
            {[0, 60, 120, 180, 240, 300].map((deg) => (
              <line
                key={deg}
                x1="100"
                y1="22"
                x2="100"
                y2="34"
                stroke="#EEF4FA"
                strokeWidth="2"
                transform={`rotate(${deg} 100 100)`}
              />
            ))}
          </g>
        )}

        {/* STANDARD: Accurate 3-tomoe Sharingan */}
        {!isOriginal && (
          <g className={`optical-layer layer-standard ${isAdvanced ? "hidden" : "visible"}`}>
            <circle cx="100" cy="100" r="54" fill="none" stroke="#0A0A0D" strokeWidth="3.5" />
            <circle cx="100" cy="100" r="20" fill="#0A0A0D" />
            {[0, 120, 240].map((deg) => (
              <g key={deg} transform={`rotate(${deg} 100 100)`}>
                {/* Curved tomoe head + tapered tail hugging the r=54 orbit */}
                <circle cx="100" cy="46" r="10.5" fill="#0A0A0D" />
                <path
                  d="M 105 37 C 118 42, 122 54, 113 62 C 116 53, 111 46, 102 45 Z"
                  fill="#0A0A0D"
                />
              </g>
            ))}
          </g>
        )}

        {/* ADVANCED: Itachi Uchiha accurate 3-bladed Mangekyo Sharingan */}
        {!isOriginal && (
          <g className={`optical-layer layer-mangekyo ${isAdvanced ? "visible" : "hidden"}`}>
            {[0, 120, 240].map((deg) => (
              <path
                key={deg}
                transform={`rotate(${deg} 100 100)`}
                d="M 100 100
                   C 100 58, 124 22, 146 16
                   C 140 50, 162 72, 178 100
                   C 144 96, 122 102, 100 100 Z"
                fill="#0A0A0D"
              />
            ))}
            {/* Inner crimson aperture dot characteristic of Itachi's Mangekyo */}
            <circle cx="100" cy="100" r="11" fill="#C82333" stroke="#0A0A0D" strokeWidth="2.5" />
          </g>
        )}

        {/* Subtle top-left specular highlight */}
        <ellipse cx="72" cy="58" rx="14" ry="7" fill="rgba(255,255,255,0.16)" transform="rotate(-28 72 58)" />
      </svg>
    </button>
  );
};
