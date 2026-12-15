import React from 'react'

/**
 * Reusable Animated Cartoon SANCHARAM Logo featuring train, bus, airplane & mountain scenery.
 * Variants:
 *  - "navbar": Compact animated emblem + wordmark for header context
 *  - "context": Medium movie-like animated travel emblem for the Hero / Landing context
 */
export default function SancharamLogo({ variant = 'navbar' }) {
  if (variant === 'context') {
    return (
      <div className="inline-flex items-center gap-4 rounded-2xl border-2 border-cream-200/25 bg-forest-950/65 px-4 py-2.5 shadow-lg backdrop-blur-md">
        <svg viewBox="0 0 180 74" className="h-14 w-36 shrink-0" aria-label="Animated Sancharam Travel Emblem">
          {/* Sky backdrop */}
          <rect x="2" y="2" width="176" height="70" rx="14" fill="#BAE6FD" stroke="#FAF6EE" strokeWidth="2.5" />
          {/* Smiling sun */}
          <circle cx="152" cy="18" r="9" fill="#FBBF24" stroke="#0D2419" strokeWidth="2" className="animate-cartoon-sun" />
          {/* Airplane soaring */}
          <g className="animate-mini-vehicle">
            <path d="M18 17 L34 17 L40 14 L35 19 L18 20 Z" fill="#FFFDF9" stroke="#0D2419" strokeWidth="1.5" />
            <path d="M24 17 L21 11 L26 11 L29 17 Z" fill="#D97736" stroke="#0D2419" strokeWidth="1.2" />
          </g>
          {/* Hills */}
          <path d="M2 52 Q36 22 76 46 Q118 20 178 44 L178 70 L2 70 Z" fill="#2D6A4F" />
          {/* Viaduct with moving mini train */}
          <rect x="2" y="45" width="176" height="4" fill="#78716C" />
          <g className="animate-mini-vehicle">
            <rect x="6" y="36" width="24" height="9" rx="2.5" fill="#D97736" stroke="#0D2419" strokeWidth="1.5" />
            <rect x="33" y="37" width="20" height="8" rx="2" fill="#FAF6EE" stroke="#0D2419" strokeWidth="1.5" />
            <circle cx="13" cy="45" r="2.2" fill="#0D2419" />
            <circle cx="24" cy="45" r="2.2" fill="#0D2419" />
            <circle cx="43" cy="45" r="2.2" fill="#0D2419" />
          </g>
          {/* Foreground road + bouncing bus */}
          <rect x="2" y="55" width="176" height="16" rx="0" fill="#374151" />
          <line x1="6" y1="63" x2="174" y2="63" stroke="#FDE68A" strokeWidth="2" strokeDasharray="8 8" className="animate-cartoon-road" />
          <g className="animate-cartoon-bus">
            <rect x="68" y="47" width="44" height="18" rx="5" fill="#FAF6EE" stroke="#0D2419" strokeWidth="2" />
            <rect x="69" y="57" width="42" height="7" rx="2" fill="#1B4332" />
            <rect x="73" y="49" width="10" height="6" rx="1.5" fill="#7DD3FC" stroke="#0D2419" strokeWidth="1.2" />
            <rect x="86" y="49" width="10" height="6" rx="1.5" fill="#7DD3FC" stroke="#0D2419" strokeWidth="1.2" />
            <rect x="99" y="49" width="9" height="6" rx="1.5" fill="#7DD3FC" stroke="#0D2419" strokeWidth="1.2" />
            <circle cx="79" cy="65" r="4" fill="#1F2937" stroke="#FFFDF9" strokeWidth="1.5" />
            <circle cx="101" cy="65" r="4" fill="#1F2937" stroke="#FFFDF9" strokeWidth="1.5" />
          </g>
        </svg>

        <div className="text-left">
          <div className="font-display text-lg font-extrabold tracking-wider text-cream-50">
            SANCHARAM
          </div>
          <div className="text-[11px] font-semibold text-terracotta-400">
            Bus • Train • Flight • Multi-Agent AI
          </div>
        </div>
      </div>
    )
  }

  // Compact animated Navbar variant
  return (
    <div className="flex items-center gap-3 text-left">
      <div className="relative flex h-11 w-14 items-center justify-center overflow-hidden rounded-xl border-2 border-forest-950 bg-gradient-to-b from-sky-200 to-emerald-100 shadow-[0_3px_0_#D97736] transition-transform group-hover:-translate-y-0.5">
        <svg viewBox="0 0 56 44" className="h-full w-full" aria-hidden="true">
          <circle cx="45" cy="10" r="5" fill="#FBBF24" stroke="#0D2419" strokeWidth="1.4" className="animate-cartoon-sun" />
          <path d="M0 30 Q16 15 32 27 Q44 17 56 26 L56 44 L0 44 Z" fill="#1B4332" />
          <rect x="0" y="34" width="56" height="10" fill="#374151" />
          <line x1="0" y1="39" x2="56" y2="39" stroke="#FDE68A" strokeWidth="1.5" strokeDasharray="5 5" className="animate-cartoon-road" />
          <g className="animate-cartoon-bus">
            <rect x="13" y="22" width="28" height="13" rx="4" fill="#FAF6EE" stroke="#0D2419" strokeWidth="1.8" />
            <rect x="14" y="29" width="26" height="5" fill="#D97736" />
            <rect x="17" y="24" width="7" height="4" rx="1" fill="#7DD3FC" stroke="#0D2419" strokeWidth="1" />
            <rect x="27" y="24" width="9" height="4" rx="1" fill="#7DD3FC" stroke="#0D2419" strokeWidth="1" />
            <circle cx="20" cy="35.5" r="2.8" fill="#111827" stroke="#FAF6EE" strokeWidth="1" />
            <circle cx="34" cy="35.5" r="2.8" fill="#111827" stroke="#FAF6EE" strokeWidth="1" />
          </g>
        </svg>
      </div>
      <div>
        <span className="block font-display text-xl font-bold tracking-wide text-forest-900">
          SANCHARAM
        </span>
        <span className="hidden text-[11px] font-medium tracking-wider text-forest-700/80 uppercase sm:block">
          Your Journey, Intelligently Planned
        </span>
      </div>
    </div>
  )
}
