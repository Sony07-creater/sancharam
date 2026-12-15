import React, { useEffect, useState } from 'react'
import { Volume2, VolumeX, ArrowRight, Music } from 'lucide-react'
import { startTravelSong, stopTravelSong, unlockAndPlayTravelSong } from '../utils/travelSong'

const WORDMARK = 'SANCHARAM'.split('')
const INTRO_HOLD_MS = 4300
const FADE_OUT_MS = 650

export default function CartoonIntro({ onFinish }) {
  const [songState, setSongState] = useState({ playing: false, blocked: false })
  const [fadingOut, setFadingOut] = useState(false)
  const [progress, setProgress] = useState(0)

  useEffect(() => {
    let mounted = true

    startTravelSong({
      onStateChange: (st) => {
        if (mounted) setSongState(st)
      },
    })

    const handleFirstInteraction = () => {
      unlockAndPlayTravelSong({
        onStateChange: (st) => {
          if (mounted) setSongState(st)
        },
      })
    }

    window.addEventListener('pointerdown', handleFirstInteraction, { once: true })
    window.addEventListener('keydown', handleFirstInteraction, { once: true })

    // Progress bar + automatic transition to main page
    const startTs = Date.now()
    const progInterval = setInterval(() => {
      const elapsed = Date.now() - startTs
      setProgress(Math.min(100, Math.round((elapsed / INTRO_HOLD_MS) * 100)))
    }, 60)

    const fadeTimer = setTimeout(() => {
      if (mounted) setFadingOut(true)
    }, INTRO_HOLD_MS)

    const doneTimer = setTimeout(() => {
      stopTravelSong()
      if (mounted) onFinish()
    }, INTRO_HOLD_MS + FADE_OUT_MS)

    return () => {
      mounted = false
      clearInterval(progInterval)
      clearTimeout(fadeTimer)
      clearTimeout(doneTimer)
      window.removeEventListener('pointerdown', handleFirstInteraction)
      window.removeEventListener('keydown', handleFirstInteraction)
      stopTravelSong()
    }
  }, [onFinish])

  const toggleMusic = async (e) => {
    e.stopPropagation()
    if (songState.playing) {
      stopTravelSong()
      setSongState({ playing: false, blocked: false })
    } else {
      await unlockAndPlayTravelSong({ onStateChange: setSongState })
    }
  }

  const handleSkip = (e) => {
    e.stopPropagation()
    setFadingOut(true)
    setTimeout(() => {
      stopTravelSong()
      onFinish()
    }, 350)
  }

  return (
    <div
      onClick={() => {
        if (!songState.playing) {
          unlockAndPlayTravelSong({ onStateChange: setSongState })
        }
      }}
      className={`fixed inset-0 z-50 flex flex-col items-center justify-center overflow-hidden bg-gradient-to-b from-sky-200 via-cream-100 to-emerald-100 px-4 transition-all duration-700 ${
        fadingOut ? 'pointer-events-none scale-105 opacity-0' : 'scale-100 opacity-100'
      }`}
    >
      {/* Top Controls */}
      <div className="absolute right-5 top-5 flex items-center gap-2.5">
        <button
          type="button"
          onClick={toggleMusic}
          className={`inline-flex items-center gap-1.5 rounded-full border-2 px-4 py-1.5 text-xs font-bold shadow-md transition-transform hover:scale-105 ${
            songState.playing
              ? 'border-forest-800 bg-forest-800 text-cream-50'
              : 'border-terracotta-500 bg-terracotta-500 text-white animate-bounce'
          }`}
        >
          {songState.playing ? (
            <>
              <Volume2 className="h-3.5 w-3.5 text-terracotta-400" />
              <span>Travel Song ♪</span>
            </>
          ) : (
            <>
              <VolumeX className="h-3.5 w-3.5" />
              <span>Tap for Sound ♪</span>
            </>
          )}
        </button>

        <button
          type="button"
          onClick={handleSkip}
          className="inline-flex items-center gap-1 rounded-full border-2 border-forest-900 bg-white px-3.5 py-1.5 text-xs font-bold text-forest-950 shadow-md hover:bg-cream-200"
        >
          <span>Skip</span>
          <ArrowRight className="h-3.5 w-3.5" />
        </button>
      </div>

      {/* Movie-like Animated Travel Scene: Plane, Steam Express Train on Viaduct, Sailboat & Camper Bus */}
      <div className="w-full max-w-3xl">
        <svg viewBox="0 0 720 340" className="w-full drop-shadow-2xl" aria-label="Movie-like animated Sancharam travel scene">
          {/* Smiling Sun */}
          <g className="animate-cartoon-sun">
            <circle cx="610" cy="64" r="32" fill="#FBBF24" stroke="#0D2419" strokeWidth="4" />
            <line x1="610" y1="18" x2="610" y2="8" stroke="#F59E0B" strokeWidth="5" strokeLinecap="round" />
            <line x1="610" y1="120" x2="610" y2="110" stroke="#F59E0B" strokeWidth="5" strokeLinecap="round" />
            <line x1="564" y1="64" x2="554" y2="64" stroke="#F59E0B" strokeWidth="5" strokeLinecap="round" />
            <line x1="666" y1="64" x2="656" y2="64" stroke="#F59E0B" strokeWidth="5" strokeLinecap="round" />
            <circle cx="600" cy="59" r="3.2" fill="#0D2419" />
            <circle cx="620" cy="59" r="3.2" fill="#0D2419" />
            <path d="M600 71 Q610 80 620 71" fill="none" stroke="#0D2419" strokeWidth="3" strokeLinecap="round" />
          </g>

          {/* Drifting Cartoon Clouds */}
          <g className="animate-cartoon-cloud">
            <path
              d="M78 72 Q78 50 102 50 Q112 34 134 40 Q156 34 164 54 Q182 56 180 72 Z"
              fill="#FFFFFF"
              stroke="#0D2419"
              strokeWidth="3.5"
              strokeLinejoin="round"
            />
            <path
              d="M360 54 Q360 38 378 38 Q388 26 406 32 Q424 30 428 46 Q442 48 438 60 L360 60 Z"
              fill="#FFFFFF"
              stroke="#0D2419"
              strokeWidth="3"
              strokeLinejoin="round"
            />
          </g>

          {/* Cartoon Airplane soaring across sky */}
          <g className="animate-cartoon-plane">
            <line x1="-65" y1="22" x2="-8" y2="22" stroke="#FFFFFF" strokeWidth="3" strokeDasharray="6 6" />
            <path d="M0 18 L52 18 Q64 18 68 23 Q64 28 52 28 L4 28 L-6 14 L4 14 Z" fill="#FFFDF9" stroke="#0D2419" strokeWidth="3" strokeLinejoin="round" />
            <path d="M22 18 L12 4 L25 4 L37 18 Z" fill="#D97736" stroke="#0D2419" strokeWidth="2.5" strokeLinejoin="round" />
            <circle cx="24" cy="23" r="2.2" fill="#38BDF8" />
            <circle cx="34" cy="23" r="2.2" fill="#38BDF8" />
            <circle cx="44" cy="23" r="2.2" fill="#38BDF8" />
          </g>

          {/* Layered Mountains */}
          <path
            d="M0 220 Q120 110 250 195 Q380 95 520 190 Q620 120 720 185 L720 265 L0 265 Z"
            fill="#2D6A4F"
            stroke="#0D2419"
            strokeWidth="4"
          />

          {/* Mountain Viaduct Bridge & Express Train */}
          <g>
            {/* Stone viaduct deck + arches */}
            <rect x="0" y="198" width="720" height="12" fill="#9CA3AF" stroke="#0D2419" strokeWidth="3" />
            <path d="M0 210 L0 245 L45 245 Q65 215 85 245 L165 245 Q185 215 205 245 L285 245 Q305 215 325 245 L405 245 Q425 215 445 245 L525 245 Q545 215 565 245 L645 245 Q665 215 685 245 L720 245 L720 210 Z" fill="#D6CFC2" stroke="#0D2419" strokeWidth="3" />

            {/* Moving Cartoon Express Train */}
            <g className="animate-cartoon-train">
              {/* Passenger Coach 2 */}
              <rect x="0" y="156" width="84" height="38" rx="8" fill="#1B4332" stroke="#0D2419" strokeWidth="3.5" />
              <rect x="8" y="164" width="18" height="14" rx="3" fill="#FDE68A" stroke="#0D2419" strokeWidth="2" />
              <rect x="33" y="164" width="18" height="14" rx="3" fill="#FDE68A" stroke="#0D2419" strokeWidth="2" />
              <rect x="58" y="164" width="18" height="14" rx="3" fill="#FDE68A" stroke="#0D2419" strokeWidth="2" />
              <circle cx="20" cy="196" r="6" fill="#1F2937" stroke="#0D2419" strokeWidth="2.5" />
              <circle cx="64" cy="196" r="6" fill="#1F2937" stroke="#0D2419" strokeWidth="2.5" />

              {/* Connector */}
              <rect x="84" y="182" width="10" height="5" fill="#0D2419" />

              {/* Passenger Coach 1 */}
              <rect x="94" y="156" width="84" height="38" rx="8" fill="#FAF6EE" stroke="#0D2419" strokeWidth="3.5" />
              <rect x="94" y="180" width="84" height="7" fill="#D97736" />
              <rect x="103" y="164" width="18" height="13" rx="3" fill="#BAE6FD" stroke="#0D2419" strokeWidth="2" />
              <rect x="128" y="164" width="18" height="13" rx="3" fill="#BAE6FD" stroke="#0D2419" strokeWidth="2" />
              <rect x="153" y="164" width="18" height="13" rx="3" fill="#BAE6FD" stroke="#0D2419" strokeWidth="2" />
              <circle cx="114" cy="196" r="6" fill="#1F2937" stroke="#0D2419" strokeWidth="2.5" />
              <circle cx="158" cy="196" r="6" fill="#1F2937" stroke="#0D2419" strokeWidth="2.5" />

              {/* Connector */}
              <rect x="178" y="182" width="10" height="5" fill="#0D2419" />

              {/* Steam Engine Locomotive */}
              <rect x="188" y="150" width="92" height="44" rx="10" fill="#D97736" stroke="#0D2419" strokeWidth="3.5" />
              <rect x="188" y="144" width="36" height="22" rx="5" fill="#1B4332" stroke="#0D2419" strokeWidth="3" />
              <rect x="195" y="150" width="18" height="12" rx="2" fill="#BAE6FD" stroke="#0D2419" strokeWidth="2" />
              {/* Funnel & Steam Puffs */}
              <rect x="252" y="132" width="14" height="18" rx="3" fill="#0D2419" />
              <circle cx="256" cy="122" r="8" fill="#FFFFFF" stroke="#0D2419" strokeWidth="2" className="animate-cartoon-steam" />
              <circle cx="244" cy="112" r="10" fill="#F3F4F6" stroke="#0D2419" strokeWidth="2" className="animate-cartoon-steam" />
              {/* Headlight */}
              <circle cx="280" cy="176" r="5" fill="#FDE047" stroke="#0D2419" strokeWidth="2" />
              <circle cx="206" cy="196" r="7" fill="#1F2937" stroke="#0D2419" strokeWidth="2.5" />
              <circle cx="235" cy="196" r="7" fill="#1F2937" stroke="#0D2419" strokeWidth="2.5" />
              <circle cx="264" cy="196" r="7" fill="#1F2937" stroke="#0D2419" strokeWidth="2.5" />
            </g>
          </g>

          {/* Shimmering Lake + Cartoon Sailboat */}
          <rect x="0" y="238" width="720" height="36" fill="#38BDF8" stroke="#0D2419" strokeWidth="3" />
          <g className="animate-cartoon-boat">
            <path d="M510 245 L566 245 L556 258 L520 258 Z" fill="#D97736" stroke="#0D2419" strokeWidth="2.5" />
            <line x1="538" y1="245" x2="538" y2="215" stroke="#0D2419" strokeWidth="3" />
            <polygon points="538,217 538,242 560,242" fill="#FFFDF9" stroke="#0D2419" strokeWidth="2.2" />
          </g>

          {/* Pine Trees */}
          <g>
            <polygon points="75,212 53,262 97,262" fill="#1B4332" stroke="#0D2419" strokeWidth="3" />
            <polygon points="75,190 58,230 92,230" fill="#40916C" stroke="#0D2419" strokeWidth="3" />
            <polygon points="650,212 628,262 672,262" fill="#1B4332" stroke="#0D2419" strokeWidth="3" />
            <polygon points="650,190 633,230 667,230" fill="#40916C" stroke="#0D2419" strokeWidth="3" />
          </g>

          {/* Foreground Highway Road */}
          <rect x="0" y="268" width="720" height="68" fill="#374151" stroke="#0D2419" strokeWidth="4" />
          <line
            x1="0"
            y1="302"
            x2="720"
            y2="302"
            stroke="#FDE68A"
            strokeWidth="5"
            strokeDasharray="24 24"
            className="animate-cartoon-road"
          />

          {/* Floating Musical Notes */}
          <g className="animate-cartoon-note-1">
            <text x="200" y="160" fontSize="28" fontWeight="bold" fill="#D97736" stroke="#0D2419" strokeWidth="1">
              ♪
            </text>
          </g>
          <g className="animate-cartoon-note-2">
            <text x="450" y="150" fontSize="30" fontWeight="bold" fill="#1B4332" stroke="#FFFDF9" strokeWidth="1">
              ♫
            </text>
          </g>

          {/* Cruising Bouncing Cartoon Camper Bus */}
          <g className="animate-cartoon-bus-cruise">
            <g className="animate-cartoon-bus">
              {/* Roof luggage */}
              <rect x="278" y="178" width="106" height="10" rx="4" fill="#0D2419" />
              <rect x="288" y="163" width="40" height="18" rx="5" fill="#D97736" stroke="#0D2419" strokeWidth="3" />
              <rect x="334" y="166" width="38" height="15" rx="4" fill="#FBBF24" stroke="#0D2419" strokeWidth="3" />

              {/* Bus body */}
              <rect x="240" y="186" width="205" height="88" rx="24" fill="#FAF6EE" stroke="#0D2419" strokeWidth="4.5" />
              <path
                d="M240 232 L445 232 L445 250 Q445 274 421 274 L264 274 Q240 274 240 250 Z"
                fill="#1B4332"
                stroke="#0D2419"
                strokeWidth="4"
              />
              <rect x="243" y="226" width="199" height="9" fill="#D97736" />

              {/* Windows & Compass Mascot */}
              <rect x="256" y="198" width="44" height="26" rx="7" fill="#BAE6FD" stroke="#0D2419" strokeWidth="3" />
              <rect x="310" y="198" width="48" height="26" rx="7" fill="#BAE6FD" stroke="#0D2419" strokeWidth="3" />
              <rect x="368" y="198" width="58" height="26" rx="7" fill="#BAE6FD" stroke="#0D2419" strokeWidth="3" />
              <circle cx="397" cy="211" r="10" fill="#FBBF24" stroke="#0D2419" strokeWidth="2.5" />
              <circle cx="393" cy="209" r="1.6" fill="#0D2419" />
              <circle cx="401" cy="209" r="1.6" fill="#0D2419" />
              <path d="M393 214 Q397 218 401 214" fill="none" stroke="#0D2419" strokeWidth="2" strokeLinecap="round" />

              {/* Headlight & Exhaust */}
              <circle cx="444" cy="252" r="7" fill="#FDE047" stroke="#0D2419" strokeWidth="2.5" />
              <circle cx="224" cy="264" r="6" fill="#E5E7EB" stroke="#0D2419" strokeWidth="2" />
              <circle cx="208" cy="258" r="9" fill="#F3F4F6" stroke="#0D2419" strokeWidth="2" />

              {/* Wheels */}
              <g className="animate-cartoon-wheel">
                <circle cx="292" cy="276" r="20" fill="#1F2937" stroke="#0D2419" strokeWidth="4" />
                <circle cx="292" cy="276" r="9" fill="#FAF6EE" stroke="#0D2419" strokeWidth="2.5" />
                <line x1="292" y1="267" x2="292" y2="285" stroke="#D97736" strokeWidth="2.5" />
                <line x1="283" y1="276" x2="301" y2="276" stroke="#D97736" strokeWidth="2.5" />
              </g>
              <g className="animate-cartoon-wheel">
                <circle cx="394" cy="276" r="20" fill="#1F2937" stroke="#0D2419" strokeWidth="4" />
                <circle cx="394" cy="276" r="9" fill="#FAF6EE" stroke="#0D2419" strokeWidth="2.5" />
                <line x1="394" y1="267" x2="394" y2="285" stroke="#D97736" strokeWidth="2.5" />
                <line x1="385" y1="276" x2="403" y2="276" stroke="#D97736" strokeWidth="2.5" />
              </g>
            </g>
          </g>
        </svg>
      </div>

      {/* Bouncy Cartoon SANCHARAM Wordmark */}
      <div className="mt-1 text-center">
        <div className="flex flex-wrap justify-center gap-1 sm:gap-2">
          {WORDMARK.map((ch, idx) => (
            <span
              key={idx}
              style={{ animationDelay: `${idx * 0.08}s` }}
              className="cartoon-letter font-display text-4xl font-extrabold tracking-wider text-forest-900 drop-shadow-[0_4px_0_#D97736] sm:text-6xl"
            >
              {ch}
            </span>
          ))}
        </div>

        <p className="mt-3 inline-flex items-center gap-2 rounded-full border-2 border-forest-900 bg-cream-50 px-5 py-1.5 text-sm font-bold text-forest-900 shadow-sm">
          <Music className="h-4 w-4 text-terracotta-500" />
          <span>Your Journey, Intelligently Planned!</span>
        </p>

        {/* Smooth Transition Progress Bar */}
        <div className="mx-auto mt-5 w-64 overflow-hidden rounded-full border border-forest-900/30 bg-white/80 p-0.5 shadow-inner">
          <div
            className="h-2 rounded-full bg-gradient-to-r from-forest-800 to-terracotta-500 transition-all duration-100"
            style={{ width: `${progress}%` }}
          />
        </div>
        <p className="mt-2 text-xs font-semibold text-forest-800/80">
          {songState.playing
            ? '🎶 Launching your travel workspace...'
            : '👆 Tap anywhere for the travel song • Opening SANCHARAM...'}
        </p>
      </div>
    </div>
  )
}
