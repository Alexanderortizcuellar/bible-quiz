// Lightweight procedural Web Audio chimes (zero external audio files needed)
let ctx: AudioContext | null = null

function getCtx(): AudioContext | null {
  if (typeof window === 'undefined') return null
  if (!ctx) {
    const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
    if (!AudioCtx) return null
    ctx = new AudioCtx()
  }
  if (ctx.state === 'suspended') {
    ctx.resume().catch(() => {})
  }
  return ctx
}

function tone(
  freq: number,
  startOffset: number,
  duration: number,
  gainVal = 0.09,
  type: OscillatorType = 'sine'
) {
  const ac = getCtx()
  if (!ac) return
  const now = ac.currentTime + startOffset
  const osc = ac.createOscillator()
  const gain = ac.createGain()
  osc.type = type
  osc.frequency.setValueAtTime(freq, now)
  gain.gain.setValueAtTime(0.0001, now)
  gain.gain.exponentialRampToValueAtTime(gainVal, now + 0.015)
  gain.gain.exponentialRampToValueAtTime(0.0001, now + duration)
  osc.connect(gain)
  gain.connect(ac.destination)
  osc.start(now)
  osc.stop(now + duration + 0.02)
}

export function playCorrect(enabled: boolean, streak = 1): void {
  if (!enabled) return
  const lift = Math.min(streak - 1, 6) * 18
  tone(523.25 + lift, 0, 0.13, 0.08, 'triangle')
  tone(659.25 + lift, 0.065, 0.2, 0.09, 'triangle')
}

export function playWrong(enabled: boolean): void {
  if (!enabled) return
  tone(220, 0, 0.14, 0.08, 'sine')
  tone(174.61, 0.09, 0.22, 0.08, 'sine')
}

export function playTick(enabled: boolean): void {
  if (!enabled) return
  tone(880, 0, 0.045, 0.035, 'sine')
}

export function playFinish(enabled: boolean, isPersonalBest: boolean): void {
  if (!enabled) return
  const notes = isPersonalBest ? [523.25, 659.25, 783.99, 1046.5] : [440, 554.37, 659.25]
  notes.forEach((f, idx) => tone(f, idx * 0.085, 0.28, 0.08, 'triangle'))
}
