import { useState } from 'react'
import {
  ArrowLeft,
  BookOpen,
  CheckCircle2,
  Clock,
  Flame,
  RotateCcw,
  Target,
  Trophy,
  XCircle,
} from 'lucide-react'
import type { AnsweredItem, Language, SessionRecord } from '../types'
import { STRINGS } from '../lib/i18n'

interface SessionSummaryProps {
  lang: Language
  record: SessionRecord
  endReason: string
  answered: AnsweredItem[]
  onPlayAgain: () => void
  onBackHome: () => void
}

export function SessionSummary({
  lang,
  record,
  endReason,
  answered,
  onPlayAgain,
  onBackHome,
}: SessionSummaryProps) {
  const s = STRINGS[lang]
  const missedCount = answered.filter((a) => !a.isCorrect).length
  const [reviewFilter, setReviewFilter] = useState<'missed' | 'all'>(
    missedCount > 0 ? 'missed' : 'all'
  )

  const displayed =
    reviewFilter === 'missed' ? answered.filter((a) => !a.isCorrect) : answered

  const qPerMin =
    record.durationSec > 0 ? ((record.total / record.durationSec) * 60).toFixed(1) : '0.0'

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-8 sm:px-6">
      <div className="animate-pop overflow-hidden rounded-3xl border border-stone-200/90 bg-white p-6 shadow-sm sm:p-8 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-stone-100 px-3 py-1 text-xs font-bold text-stone-700 dark:bg-slate-800 dark:text-slate-300">
                {record.modeLabel} · {record.scopeLabel}
              </span>
              {record.isPersonalBest && (
                <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-3 py-1 text-xs font-extrabold text-amber-800 dark:bg-amber-500/20 dark:text-amber-300">
                  <Trophy className="h-3.5 w-3.5" />
                  {s.newPersonalBest}
                </span>
              )}
            </div>
            <h1 className="font-display mt-3 text-3xl font-semibold text-stone-900 sm:text-4xl dark:text-white">
              {endReason}
            </h1>
            <p className="mt-1 text-sm text-stone-600 dark:text-slate-400">
              {s.summaryAnswered(
                record.correct,
                record.total,
                Math.floor(record.durationSec / 60),
                record.durationSec % 60
              )}
            </p>
          </div>

          <div className="flex flex-wrap gap-2.5">
            <button
              type="button"
              onClick={onPlayAgain}
              className="inline-flex items-center gap-2 rounded-xl bg-amber-600 px-5 py-2.5 text-sm font-bold text-white shadow-xs transition hover:bg-amber-500 dark:bg-amber-500 dark:text-slate-950"
            >
              <RotateCcw className="h-4 w-4" />
              {s.playAgain}
            </button>
            <button
              type="button"
              onClick={onBackHome}
              className="inline-flex items-center gap-2 rounded-xl border border-stone-200 bg-white px-4 py-2.5 text-sm font-semibold text-stone-700 transition hover:bg-stone-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
            >
              <ArrowLeft className="h-4 w-4" />
              {s.changeSetup}
            </button>
          </div>
        </div>

        <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
          <div className="rounded-2xl border border-stone-100 bg-stone-50/70 p-4 dark:border-slate-800 dark:bg-slate-800/40">
            <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-stone-400 dark:text-slate-500">
              <Trophy className="h-3.5 w-3.5 text-amber-500" />
              {s.score}
            </div>
            <div className="mt-1 text-2xl font-extrabold tabular-nums text-stone-900 dark:text-white">
              {record.score.toLocaleString()}
            </div>
          </div>

          <div className="rounded-2xl border border-stone-100 bg-stone-50/70 p-4 dark:border-slate-800 dark:bg-slate-800/40">
            <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-stone-400 dark:text-slate-500">
              <Target className="h-3.5 w-3.5 text-emerald-500" />
              {s.accuracy}
            </div>
            <div className="mt-1 text-2xl font-extrabold tabular-nums text-stone-900 dark:text-white">
              {record.accuracy}%
            </div>
          </div>

          <div className="rounded-2xl border border-stone-100 bg-stone-50/70 p-4 dark:border-slate-800 dark:bg-slate-800/40">
            <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-stone-400 dark:text-slate-500">
              <Flame className="h-3.5 w-3.5 text-orange-500" />
              {s.bestStreak}
            </div>
            <div className="mt-1 text-2xl font-extrabold tabular-nums text-stone-900 dark:text-white">
              {record.bestStreak}
            </div>
          </div>

          <div className="rounded-2xl border border-stone-100 bg-stone-50/70 p-4 dark:border-slate-800 dark:bg-slate-800/40">
            <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-stone-400 dark:text-slate-500">
              <Clock className="h-3.5 w-3.5 text-sky-500" />
              {s.pace}
            </div>
            <div className="mt-1 text-2xl font-extrabold tabular-nums text-stone-900 dark:text-white">
              {qPerMin}{' '}
              <span className="text-xs font-semibold text-stone-400">{s.qPerMin}</span>
            </div>
          </div>
        </div>
      </div>

      {answered.length > 0 && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="font-display text-xl font-semibold text-stone-900 dark:text-white">
              {s.sessionReviewTitle}
            </h2>
            <div className="flex items-center gap-1 rounded-xl border border-stone-200 bg-white p-1 dark:border-slate-800 dark:bg-slate-900">
              <button
                type="button"
                onClick={() => setReviewFilter('missed')}
                className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                  reviewFilter === 'missed'
                    ? 'bg-rose-600 text-white'
                    : 'text-stone-600 hover:text-stone-900 dark:text-slate-400 dark:hover:text-white'
                }`}
              >
                {s.missedFilter(missedCount)}
              </button>
              <button
                type="button"
                onClick={() => setReviewFilter('all')}
                className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                  reviewFilter === 'all'
                    ? 'bg-stone-900 text-white dark:bg-amber-500 dark:text-slate-950'
                    : 'text-stone-600 hover:text-stone-900 dark:text-slate-400 dark:hover:text-white'
                }`}
              >
                {s.allFilter(answered.length)}
              </button>
            </div>
          </div>

          {displayed.length === 0 ? (
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50/70 p-8 text-center dark:border-emerald-500/30 dark:bg-emerald-500/10">
              <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-600 dark:text-emerald-400" />
              <div className="font-display mt-2 text-lg font-semibold text-emerald-900 dark:text-emerald-200">
                {s.flawlessRun}
              </div>
            </div>
          ) : (
            <div className="space-y-3">
              {displayed.map((item, i) => {
                const chosenTexts = item.selectedIndices.map((idx) => item.question.options[idx])
                const correctTexts = item.question.correctIndices.map(
                  (idx) => item.question.options[idx]
                )
                return (
                  <div
                    key={`${item.question.source.i}-${i}`}
                    className="rounded-2xl border border-stone-200/90 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex items-start gap-2.5">
                        {item.isCorrect ? (
                          <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600 dark:text-emerald-400" />
                        ) : (
                          <XCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600 dark:text-rose-400" />
                        )}
                        <h3 className="font-display text-base font-semibold text-stone-900 dark:text-stone-100">
                          {item.question.source.q}
                        </h3>
                      </div>
                      <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-bold text-amber-800 dark:bg-amber-500/15 dark:text-amber-300">
                        <BookOpen className="h-3 w-3" />
                        {item.question.source.r}
                      </span>
                    </div>

                    <div className="mt-3 space-y-1.5 pl-7 text-sm">
                      {!item.isCorrect && (
                        <div className="text-rose-700 dark:text-rose-400">
                          <span className="font-semibold">{s.yourAnswer}</span>{' '}
                          {chosenTexts.join(' · ')}
                        </div>
                      )}
                      <div className="text-emerald-700 dark:text-emerald-400">
                        <span className="font-semibold">{s.correctAnswer}</span>{' '}
                        {correctTexts.join(' · ')}
                      </div>
                      {item.question.source.v && (
                        <blockquote className="font-display mt-2 border-l-2 border-amber-400/70 pl-3 text-xs italic leading-relaxed text-stone-600 dark:text-slate-300">
                          &ldquo;{item.question.source.v}&rdquo;
                        </blockquote>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
