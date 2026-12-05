import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  ArrowRight,
  BookOpen,
  Check,
  CheckSquare,
  Clock,
  Flame,
  Heart,
  LogOut,
  Pause,
  SkipForward,
  Square,
  X,
} from 'lucide-react'
import type {
  AnsweredItem,
  BookMeta,
  CompactQuestion,
  SessionConfig,
  ShuffledQuestion,
} from '../types'
import {
  calculatePoints,
  getModeLabel,
  isSelectionCorrect,
  prepareShuffledQuestion,
} from '../lib/quizEngine'
import { playCorrect, playTick, playWrong } from '../lib/sound'

interface QuizArenaProps {
  config: SessionConfig
  queue: CompactQuestion[]
  bookMap: Map<number, BookMeta>
  soundEnabled: boolean
  onFinish: (answered: AnsweredItem[], score: number, bestStreak: number, durationSec: number, endReason: string) => void
  onQuit: () => void
}

function formatClock(sec: number): string {
  const s = Math.max(0, Math.ceil(sec))
  const m = Math.floor(s / 60)
  const rem = s % 60
  return `${m}:${rem.toString().padStart(2, '0')}`
}

export function QuizArena({
  config,
  queue,
  bookMap,
  soundEnabled,
  onFinish,
  onQuit,
}: QuizArenaProps) {
  const [cursor, setCursor] = useState(0)
  const [current, setCurrent] = useState<ShuffledQuestion>(() =>
    prepareShuffledQuestion(queue[0])
  )
  const [selected, setSelected] = useState<number[]>([])
  const [submitted, setSubmitted] = useState(false)
  const [lastCorrect, setLastCorrect] = useState<boolean | null>(null)
  const [shakeCard, setShakeCard] = useState(false)

  const [answered, setAnswered] = useState<AnsweredItem[]>([])
  const [score, setScore] = useState(0)
  const [streak, setStreak] = useState(0)
  const [bestStreak, setBestStreak] = useState(0)
  const [mistakes, setMistakes] = useState(0)

  const [timeLeft, setTimeLeft] = useState(config.durationSec)
  const [autoAdvancePaused, setAutoAdvancePaused] = useState(false)

  const sessionStartRef = useRef(Date.now())
  const questionStartRef = useRef(Date.now())
  const finishedRef = useRef(false)

  // Keep latest state in refs for clean timer callback
  const latestRef = useRef({ answered, score, bestStreak })
  latestRef.current = { answered, score, bestStreak }

  const triggerFinish = useCallback(
    (
      finalAnswered: AnsweredItem[],
      finalScore: number,
      finalBestStreak: number,
      reason: string
    ) => {
      if (finishedRef.current) return
      finishedRef.current = true
      const elapsed = Math.max(1, Math.round((Date.now() - sessionStartRef.current) / 1000))
      onFinish(finalAnswered, finalScore, finalBestStreak, elapsed, reason)
    },
    [onFinish]
  )

  // Countdown timer for Timed Mode
  useEffect(() => {
    if (config.mode !== 'timed') return
    const endAt = sessionStartRef.current + config.durationSec * 1000
    let lastWholeSec = config.durationSec

    const interval = window.setInterval(() => {
      const remMs = endAt - Date.now()
      const remSec = Math.max(0, remMs / 1000)
      setTimeLeft(remSec)

      const whole = Math.ceil(remSec)
      if (whole < lastWholeSec && whole <= 10 && whole > 0) {
        playTick(soundEnabled)
      }
      lastWholeSec = whole

      if (remMs <= 0) {
        window.clearInterval(interval)
        const { answered: ans, score: sc, bestStreak: bs } = latestRef.current
        triggerFinish(ans, sc, bs, "Time's up!")
      }
    }, 100)

    return () => window.clearInterval(interval)
  }, [config.mode, config.durationSec, soundEnabled, triggerFinish])

  const isMulti = current.source.t === 1

  const advanceToNext = useCallback(() => {
    if (finishedRef.current) return

    // Survival check: did we hit maxMistakes?
    if (config.mode === 'survival' && mistakes >= config.maxMistakes) {
      triggerFinish(answered, score, bestStreak, 'Out of lives!')
      return
    }

    // Practice finite count check
    if (
      config.mode === 'practice' &&
      config.practiceCount > 0 &&
      answered.length >= config.practiceCount
    ) {
      triggerFinish(answered, score, bestStreak, 'Practice complete!')
      return
    }

    const nextIdx = (cursor + 1) % queue.length
    setCursor(nextIdx)
    setCurrent(prepareShuffledQuestion(queue[nextIdx]))
    setSelected([])
    setSubmitted(false)
    setLastCorrect(null)
    setAutoAdvancePaused(false)
    questionStartRef.current = Date.now()
  }, [
    answered,
    bestStreak,
    config.maxMistakes,
    config.mode,
    config.practiceCount,
    cursor,
    mistakes,
    queue,
    score,
    triggerFinish,
  ])

  const submitAnswer = useCallback(
    (chosen: number[]) => {
      if (submitted || finishedRef.current || chosen.length === 0) return
      const correct = isSelectionCorrect(chosen, current.correctIndices)
      const timeMs = Date.now() - questionStartRef.current

      const nextStreak = correct ? streak + 1 : 0
      const nextBestStreak = Math.max(bestStreak, nextStreak)
      const pts = correct ? calculatePoints(nextStreak, current.source.t === 1) : 0
      const nextScore = score + pts
      const nextMistakes = correct ? mistakes : mistakes + 1

      const item: AnsweredItem = {
        question: current,
        selectedIndices: [...chosen].sort((a, b) => a - b),
        isCorrect: correct,
        timeMs,
        pointsEarned: pts,
      }
      const nextAnswered = [...answered, item]

      setSelected(chosen)
      setSubmitted(true)
      setLastCorrect(correct)
      setStreak(nextStreak)
      setBestStreak(nextBestStreak)
      setScore(nextScore)
      setMistakes(nextMistakes)
      setAnswered(nextAnswered)

      if (correct) {
        playCorrect(soundEnabled, nextStreak)
      } else {
        playWrong(soundEnabled)
        setShakeCard(true)
        window.setTimeout(() => setShakeCard(false), 400)
      }

      // Auto-finish Survival after a brief pause so user sees the final verse/correction?
      // Better: let user see the correction and click "View Results" (or Enter)!
    },
    [answered, bestStreak, current, mistakes, score, soundEnabled, streak, submitted]
  )

  // Auto-advance timer in Timed Mode if enabled
  useEffect(() => {
    if (
      !submitted ||
      config.mode !== 'timed' ||
      !config.autoAdvanceTimed ||
      autoAdvancePaused
    ) {
      return
    }
    const delay = lastCorrect ? 1050 : 1800
    const t = window.setTimeout(() => {
      advanceToNext()
    }, delay)
    return () => window.clearTimeout(t)
  }, [submitted, config.mode, config.autoAdvanceTimed, autoAdvancePaused, lastCorrect, advanceToNext])

  const handleOptionClick = useCallback(
    (idx: number) => {
      if (submitted) return
      if (!isMulti) {
        submitAnswer([idx])
      } else {
        setSelected((prev) =>
          prev.includes(idx) ? prev.filter((x) => x !== idx) : [...prev, idx]
        )
      }
    },
    [isMulti, submitAnswer, submitted]
  )

  // Keyboard shortcuts: 1-9 select options, Enter/Space submits or advances
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return
      if (e.key >= '1' && e.key <= '9') {
        const idx = Number(e.key) - 1
        if (idx < current.options.length && !submitted) {
          e.preventDefault()
          handleOptionClick(idx)
        }
      } else if (e.key === 'Enter' || e.key === ' ') {
        if (submitted) {
          e.preventDefault()
          advanceToNext()
        } else if (isMulti && selected.length > 0 && e.key === 'Enter') {
          e.preventDefault()
          submitAnswer(selected)
        }
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [advanceToNext, current.options.length, handleOptionClick, isMulti, selected, submitAnswer, submitted])

  const bookMeta = useMemo(
    () => (current.source.b > 0 ? bookMap.get(current.source.b) : undefined),
    [bookMap, current.source.b]
  )

  const timerPct =
    config.mode === 'timed' ? Math.max(0, Math.min(100, (timeLeft / config.durationSec) * 100)) : 100
  const isUrgent = config.mode === 'timed' && timeLeft <= 15
  const isWarning = config.mode === 'timed' && timeLeft <= 35 && !isUrgent

  const isRunOverAfterThis =
    submitted &&
    ((config.mode === 'survival' && mistakes >= config.maxMistakes) ||
      (config.mode === 'practice' &&
        config.practiceCount > 0 &&
        answered.length >= config.practiceCount))

  return (
    <div className="mx-auto max-w-3xl px-4 py-5 sm:px-6 sm:py-8">
      {/* Top HUD */}
      <div className="mb-5 overflow-hidden rounded-2xl border border-stone-200/90 bg-white/95 shadow-xs dark:border-slate-800 dark:bg-slate-900/90">
        {config.mode === 'timed' && (
          <div className="h-1.5 w-full bg-stone-100 dark:bg-slate-800">
            <div
              className={`h-full transition-all duration-150 ${
                isUrgent
                  ? 'bg-rose-600'
                  : isWarning
                  ? 'bg-amber-500'
                  : 'bg-gradient-to-r from-amber-500 to-emerald-500'
              }`}
              style={{ width: `${timerPct}%` }}
            />
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-5">
          {/* Left: Mode status (Clock / Hearts / Practice progress) */}
          <div className="flex items-center gap-3">
            {config.mode === 'timed' && (
              <div
                className={`flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-base font-extrabold tabular-nums ${
                  isUrgent
                    ? 'animate-pulse bg-rose-100 text-rose-700 dark:bg-rose-500/20 dark:text-rose-300'
                    : isWarning
                    ? 'bg-amber-100 text-amber-800 dark:bg-amber-500/20 dark:text-amber-300'
                    : 'bg-stone-100 text-stone-900 dark:bg-slate-800 dark:text-white'
                }`}
              >
                <Clock className="h-4 w-4" />
                {formatClock(timeLeft)}
              </div>
            )}

            {config.mode === 'survival' && (
              <div className="flex items-center gap-1.5" title="Lives remaining">
                {Array.from({ length: config.maxMistakes }).map((_, idx) => {
                  const alive = idx < config.maxMistakes - mistakes
                  return (
                    <Heart
                      key={idx}
                      className={`h-5 w-5 transition-all ${
                        alive
                          ? 'fill-rose-500 text-rose-500'
                          : 'animate-heart-break fill-stone-200 text-stone-300 dark:fill-slate-800 dark:text-slate-700'
                      }`}
                    />
                  )
                })}
              </div>
            )}

            {config.mode === 'practice' && (
              <span className="rounded-xl bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-800 dark:bg-emerald-500/15 dark:text-emerald-300">
                {getModeLabel(config)}
              </span>
            )}

            <span className="text-xs font-semibold text-stone-500 dark:text-slate-400">
              Q {answered.length + (submitted ? 0 : 1)}
              {config.mode === 'practice' && config.practiceCount > 0
                ? ` / ${config.practiceCount}`
                : ''}
            </span>
          </div>

          {/* Right: Score + Streak + End/Quit */}
          <div className="flex items-center gap-3">
            {streak >= 2 && (
              <div className="flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-1 text-xs font-bold text-amber-800 dark:bg-amber-500/20 dark:text-amber-300">
                <Flame className="h-3.5 w-3.5 fill-amber-500 text-amber-500" />
                {streak}
              </div>
            )}

            <div className="text-right">
              <div className="text-[10px] font-bold uppercase tracking-wider text-stone-400 dark:text-slate-500">
                Score
              </div>
              <div className="text-sm font-extrabold tabular-nums text-stone-900 dark:text-white">
                {score.toLocaleString()}
              </div>
            </div>

            {config.mode === 'practice' && answered.length > 0 ? (
              <button
                type="button"
                onClick={() => triggerFinish(answered, score, bestStreak, 'Practice session ended')}
                className="rounded-xl border border-stone-200 px-3 py-1.5 text-xs font-semibold text-stone-700 transition hover:bg-stone-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
              >
                Finish
              </button>
            ) : (
              <button
                type="button"
                onClick={onQuit}
                title="Exit session"
                className="flex h-8 w-8 items-center justify-center rounded-xl border border-stone-200 text-stone-500 transition hover:border-rose-300 hover:bg-rose-50 hover:text-rose-600 dark:border-slate-700 dark:text-slate-400 dark:hover:border-rose-500/40 dark:hover:bg-rose-500/10 dark:hover:text-rose-300"
              >
                <LogOut className="h-4 w-4" />
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Main Question Card */}
      <div
        key={current.source.i + '-' + cursor}
        className={`animate-pop rounded-3xl border border-stone-200/90 bg-white p-6 shadow-sm sm:p-8 dark:border-slate-800 dark:bg-slate-900 ${
          shakeCard ? 'animate-shake' : ''
        }`}
      >
        {/* Question Metadata Row */}
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-stone-100 px-3 py-1 text-xs font-semibold text-stone-700 dark:bg-slate-800 dark:text-slate-300">
              <BookOpen className="h-3.5 w-3.5 text-amber-600 dark:text-amber-400" />
              {bookMeta ? `${bookMeta.name}` : 'General Bible'}
            </span>
            {isMulti && (
              <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-3 py-1 text-xs font-bold text-amber-800 dark:bg-amber-500/20 dark:text-amber-300">
                <CheckSquare className="h-3.5 w-3.5" />
                Select all that apply ({current.correctIndices.length})
              </span>
            )}
            {current.source.t === 2 && (
              <span className="rounded-full bg-sky-100 px-3 py-1 text-xs font-bold text-sky-800 dark:bg-sky-500/20 dark:text-sky-300">
                True / False
              </span>
            )}
          </div>

          {config.mode === 'practice' && !submitted && (
            <button
              type="button"
              onClick={advanceToNext}
              className="inline-flex items-center gap-1 text-xs font-semibold text-stone-400 hover:text-stone-700 dark:text-slate-500 dark:hover:text-slate-300"
            >
              <SkipForward className="h-3.5 w-3.5" />
              Skip
            </button>
          )}
        </div>

        {/* Question Prompt */}
        <h2 className="font-display text-xl font-semibold leading-snug text-stone-900 sm:text-2xl dark:text-stone-50">
          {current.source.q}
        </h2>

        {/* Options List */}
        <div
          className={`mt-6 grid gap-3 ${
            current.options.length === 2 ? 'sm:grid-cols-2' : 'grid-cols-1'
          }`}
        >
          {current.options.map((opt, idx) => {
            const isChosen = selected.includes(idx)
            const isRightOption = current.correctIndices.includes(idx)

            let cardStyle =
              'border-stone-200/90 bg-stone-50/50 text-stone-800 hover:border-amber-400 hover:bg-amber-50/50 dark:border-slate-800 dark:bg-slate-800/40 dark:text-slate-100 dark:hover:border-amber-500/60 dark:hover:bg-amber-500/10'

            if (!submitted && isChosen) {
              cardStyle =
                'border-amber-500 bg-amber-50 text-amber-950 ring-2 ring-amber-500/20 dark:border-amber-400 dark:bg-amber-500/15 dark:text-amber-100'
            } else if (submitted) {
              if (isRightOption && isChosen) {
                cardStyle =
                  'border-emerald-500 bg-emerald-50 text-emerald-950 dark:border-emerald-500 dark:bg-emerald-500/15 dark:text-emerald-100'
              } else if (isRightOption && !isChosen) {
                cardStyle =
                  'border-emerald-500/80 bg-emerald-50/60 text-emerald-950 ring-1 ring-emerald-500/40 dark:border-emerald-400/70 dark:bg-emerald-500/10 dark:text-emerald-200'
              } else if (!isRightOption && isChosen) {
                cardStyle =
                  'border-rose-500 bg-rose-50 text-rose-950 dark:border-rose-500 dark:bg-rose-500/15 dark:text-rose-100'
              } else {
                cardStyle =
                  'border-stone-200/60 bg-stone-50/30 text-stone-400 opacity-65 dark:border-slate-800/60 dark:bg-slate-900/30 dark:text-slate-500'
              }
            }

            return (
              <button
                key={idx}
                type="button"
                disabled={submitted}
                onClick={() => handleOptionClick(idx)}
                className={`group flex items-center gap-3.5 rounded-2xl border p-4 text-left transition-all ${cardStyle}`}
              >
                {/* Key badge / checkbox / status icon */}
                <div className="flex shrink-0 items-center justify-center">
                  {submitted ? (
                    isRightOption ? (
                      <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-emerald-600 text-white">
                        <Check className="h-4 w-4 stroke-[3]" />
                      </span>
                    ) : isChosen ? (
                      <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-rose-600 text-white">
                        <X className="h-4 w-4 stroke-[3]" />
                      </span>
                    ) : (
                      <span className="flex h-7 w-7 items-center justify-center rounded-lg border border-stone-200 text-xs font-bold text-stone-400 dark:border-slate-700 dark:text-slate-600">
                        {idx + 1}
                      </span>
                    )
                  ) : isMulti ? (
                    isChosen ? (
                      <CheckSquare className="h-5 w-5 text-amber-600 dark:text-amber-400" />
                    ) : (
                      <Square className="h-5 w-5 text-stone-400 group-hover:text-amber-600 dark:text-slate-500" />
                    )
                  ) : (
                    <span className="flex h-7 w-7 items-center justify-center rounded-lg border border-stone-200 bg-white text-xs font-bold text-stone-500 group-hover:border-amber-400 group-hover:text-amber-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-400">
                      {idx + 1}
                    </span>
                  )}
                </div>

                <span className="flex-1 text-sm font-medium leading-snug sm:text-base">
                  {opt}
                </span>

                {submitted && isRightOption && !isChosen && (
                  <span className="shrink-0 rounded-md bg-emerald-100 px-2 py-0.5 text-[11px] font-bold text-emerald-800 dark:bg-emerald-500/20 dark:text-emerald-300">
                    Correct
                  </span>
                )}
              </button>
            )
          })}
        </div>

        {/* Multi-select submit button */}
        {isMulti && !submitted && (
          <div className="mt-5 flex items-center justify-between gap-3">
            <span className="text-xs font-medium text-stone-500 dark:text-slate-400">
              {selected.length} selected · press Enter to submit
            </span>
            <button
              type="button"
              disabled={selected.length === 0}
              onClick={() => submitAnswer(selected)}
              className="inline-flex items-center gap-2 rounded-xl bg-amber-600 px-5 py-2.5 text-sm font-bold text-white shadow-xs transition hover:bg-amber-500 disabled:cursor-not-allowed disabled:opacity-40 dark:bg-amber-500 dark:text-slate-950"
            >
              Submit Answer
              <Check className="h-4 w-4" />
            </button>
          </div>
        )}

        {/* Post-Answer Feedback & ESV Scripture Proof */}
        {submitted && (
          <div className="animate-pop mt-6 space-y-4 border-t border-stone-100 pt-5 dark:border-slate-800">
            <div
              className={`rounded-2xl border p-4 ${
                lastCorrect
                  ? 'border-emerald-200 bg-emerald-50/70 dark:border-emerald-500/30 dark:bg-emerald-500/10'
                  : 'border-rose-200 bg-rose-50/70 dark:border-rose-500/30 dark:bg-rose-500/10'
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span
                    className={`text-sm font-extrabold ${
                      lastCorrect
                        ? 'text-emerald-800 dark:text-emerald-300'
                        : 'text-rose-800 dark:text-rose-300'
                    }`}
                  >
                    {lastCorrect ? 'Correct!' : 'Not quite'}
                  </span>
                  {lastCorrect && answered.length > 0 && (
                    <span className="rounded-full bg-emerald-600/15 px-2 py-0.5 text-xs font-bold text-emerald-800 dark:text-emerald-300">
                      +{answered[answered.length - 1].pointsEarned} pts
                    </span>
                  )}
                </div>
                <span className="inline-flex items-center gap-1 rounded-full bg-white/90 px-2.5 py-0.5 text-xs font-bold text-amber-800 shadow-2xs dark:bg-slate-900 dark:text-amber-300">
                  <BookOpen className="h-3 w-3" />
                  {current.source.r}
                  {current.source.v ? ' (ESV)' : ''}
                </span>
              </div>

              {current.source.v && (
                <blockquote className="font-display mt-2.5 border-l-2 border-amber-500/70 pl-3 text-sm italic leading-relaxed text-stone-700 dark:text-slate-200">
                  &ldquo;{current.source.v}&rdquo;
                </blockquote>
              )}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              {config.mode === 'timed' && config.autoAdvanceTimed && !autoAdvancePaused ? (
                <button
                  type="button"
                  onClick={() => setAutoAdvancePaused(true)}
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-stone-500 hover:text-stone-900 dark:text-slate-400 dark:hover:text-white"
                >
                  <Pause className="h-3.5 w-3.5" />
                  Pause auto-advance to read verse
                </button>
              ) : (
                <span className="text-xs text-stone-400 dark:text-slate-500">
                  Press Enter or Space to continue
                </span>
              )}

              <button
                type="button"
                onClick={advanceToNext}
                className="inline-flex items-center gap-2 rounded-xl bg-stone-900 px-5 py-2.5 text-sm font-bold text-white transition hover:bg-stone-800 dark:bg-amber-500 dark:text-slate-950 dark:hover:bg-amber-400"
              >
                {isRunOverAfterThis ? 'View Results' : 'Next Question'}
                <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
