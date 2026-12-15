// Upbeat Cartoon Travel Song Synthesizer (Web Audio API — no external audio files needed)

let activeCtx = null
let activeTimers = []
let isPlaying = false

// Cheerful road-trip melody (MIDI note numbers & duration in beats at 136 BPM)
const MELODY_NOTES = [
  // Bar 1: C5 E5 G5 A5 G5 E5
  [72, 0.5], [76, 0.5], [79, 0.5], [81, 0.5], [79, 0.75], [76, 0.25], [74, 1.0],
  // Bar 2: D5 F5 A5 G5 F5 D5 C5
  [74, 0.5], [77, 0.5], [81, 0.5], [79, 0.5], [77, 0.5], [74, 0.5], [72, 1.0],
  // Bar 3: E5 G5 C6 B5 A5 G5
  [76, 0.5], [79, 0.5], [84, 0.75], [83, 0.25], [81, 0.5], [79, 0.5], [76, 1.0],
  // Bar 4: F5 A5 G5 E5 D5 C5!
  [77, 0.5], [81, 0.5], [79, 0.5], [76, 0.5], [74, 0.5], [72, 1.25],
]

const BASS_NOTES = [
  [48, 1.0], [55, 1.0], [48, 1.0], [55, 1.0],
  [50, 1.0], [55, 1.0], [48, 1.0], [55, 1.0],
  [48, 1.0], [52, 1.0], [53, 1.0], [55, 1.0],
  [53, 1.0], [55, 1.0], [48, 1.5],
]

function midiToFreq(midi) {
  return 440 * Math.pow(2, (midi - 69) / 12)
}

function scheduleNote(ctx, freq, startTime, durationSec, type = 'triangle', peakGain = 0.14) {
  const osc = ctx.createOscillator()
  const gain = ctx.createGain()
  osc.type = type
  osc.frequency.setValueAtTime(freq, startTime)

  // Cartoon plucky marimba envelope
  gain.gain.setValueAtTime(0.0001, startTime)
  gain.gain.linearRampToValueAtTime(peakGain, startTime + 0.02)
  gain.gain.exponentialRampToValueAtTime(0.0008, startTime + Math.max(0.08, durationSec * 0.92))

  osc.connect(gain)
  gain.connect(ctx.destination)
  osc.start(startTime)
  osc.stop(startTime + durationSec)
}

function schedulePercussion(ctx, startTime) {
  // Light cartoon woodblock / shaker tick
  const osc = ctx.createOscillator()
  const gain = ctx.createGain()
  osc.type = 'sine'
  osc.frequency.setValueAtTime(920, startTime)
  osc.frequency.exponentialRampToValueAtTime(340, startTime + 0.04)
  gain.gain.setValueAtTime(0.04, startTime)
  gain.gain.exponentialRampToValueAtTime(0.0005, startTime + 0.045)
  osc.connect(gain)
  gain.connect(ctx.destination)
  osc.start(startTime)
  osc.stop(startTime + 0.05)
}

export function stopTravelSong() {
  isPlaying = false
  activeTimers.forEach((t) => clearTimeout(t))
  activeTimers = []
  if (activeCtx) {
    try {
      activeCtx.close()
    } catch {
      // ignore
    }
    activeCtx = null
  }
}

export async function startTravelSong({ onStateChange } = {}) {
  stopTravelSong()

  const AudioCtx = window.AudioContext || window.webkitAudioContext
  if (!AudioCtx) return { playing: false, blocked: true }

  const ctx = new AudioCtx()
  activeCtx = ctx

  if (ctx.state === 'suspended') {
    try {
      await ctx.resume()
    } catch {
      // browser blocked autoplay until user clicks
    }
  }

  if (ctx.state !== 'running') {
    if (onStateChange) onStateChange({ playing: false, blocked: true })
    return { playing: false, blocked: true }
  }

  isPlaying = true
  if (onStateChange) onStateChange({ playing: true, blocked: false })

  const beatSec = 60 / 138

  const playLoop = () => {
    if (!isPlaying || !activeCtx || activeCtx.state !== 'running') return
    const now = activeCtx.currentTime + 0.05

    let offset = 0
    MELODY_NOTES.forEach(([midi, beats]) => {
      const dur = beats * beatSec
      scheduleNote(activeCtx, midiToFreq(midi), now + offset, dur, 'triangle', 0.15)
      offset += dur
    })

    let bassOffset = 0
    BASS_NOTES.forEach(([midi, beats]) => {
      const dur = beats * beatSec
      scheduleNote(activeCtx, midiToFreq(midi), now + bassOffset, dur * 0.85, 'sine', 0.09)
      bassOffset += dur
    })

    const totalBeats = Math.ceil(offset / beatSec)
    for (let b = 0; b < totalBeats; b++) {
      schedulePercussion(activeCtx, now + b * beatSec + beatSec * 0.5)
    }

    const loopTimer = setTimeout(playLoop, offset * 1000 - 40)
    activeTimers.push(loopTimer)
  }

  playLoop()
  return { playing: true, blocked: false }
}

export async function unlockAndPlayTravelSong({ onStateChange } = {}) {
  if (activeCtx && activeCtx.state === 'suspended') {
    try {
      await activeCtx.resume()
      if (activeCtx.state === 'running') {
        return startTravelSong({ onStateChange })
      }
    } catch {
      // fall through
    }
  }
  return startTravelSong({ onStateChange })
}
