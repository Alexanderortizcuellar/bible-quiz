import { useState } from 'react'
import {
  BookOpen,
  Clock,
  Flame,
  Heart,
  RotateCcw,
  Target,
  Trash2,
  Trophy,
} from 'lucide-react'
import type { Language, PlayerStats, QuizMeta } from '../types'
import { getBookName, getBookShort, STRINGS } from '../lib/i18n'

interface StatsViewProps {
  lang: Language
  meta: QuizMeta
  stats: PlayerStats
  onPracticeBook: (bookId: number) => void
  onResetSeen: () => void
  onResetAll: () => void
}

export function StatsView({
  lang,
  meta,
  stats,
  onPracticeBook,
  onResetSeen,
  onResetAll,
}: StatsViewProps) {
  const s = STRINGS[lang]
  const [confirmReset, setConfirmReset] = useState(false)

  const bestPresets = [
    { key: 'timed_120', label: s.presetTimed2, icon: Clock, color: 'text-amber-600 dark:text-amber-400' },
    { key: 'timed_240', label: s.presetTimed4, icon: Clock, color: 'text-amber-600 dark:text-amber-400' },
    { key: 'timed_300', label: s.presetTimed5, icon: Clock, color: 'text-amber-600 dark:text-amber-400' },
    { key: 'survival_3', label: s.presetSurv3, icon: Heart, color: 'text-rose-600 dark:text-rose-400' },
    { key: 'survival_2', label: s.presetSurv2, icon: Heart, color: 'text-rose-600 dark:text-rose-400' },
    { key: 'survival_1', label: s.presetSurv1, icon: Heart, color: 'text-rose-600 dark:text-rose-400' },
  ]

  const accuracy =
    stats.totalAnswered > 0
      ? Math.round((stats.totalCorrect / stats.totalAnswered) * 100)
      : 0
  const seenPct = Math.min(100, (stats.seenIds.length / meta.totalQuestions) * 100)

  const otBooks = meta.books.filter((b) => b.testament === 'Old Testament')
  const ntBooks = meta.books.filter((b) => b.testament === 'New Testament')

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-semibold text-stone-900 dark:text-white">
            {s.progressTitle}
          </h1>
          <p className="mt-1 text-sm text-stone-600 dark:text-slate-400">
            {s.progressSub}
          </p>
        </div>

        <div className="flex items-center gap-2">
          {stats.seenIds.length > 0 && (
            <button
              type="button"
              onClick={onResetSeen}
              className="inline-flex items-center gap-1.5 rounded-xl border border-stone-200 bg-white px-3.5 py-2 text-xs font-semibold text-stone-700 hover:bg-stone-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              {s.resetSeenPool}
            </button>
          )}
          {!confirmReset ? (
            <button
              type="button"
              onClick={() => setConfirmReset(true)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50/70 px-3.5 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-100 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300"
            >
              <Trash2 className="h-3.5 w-3.5" />
              {s.resetStats}
            </button>
          ) : (
            <div className="flex items-center gap-2 rounded-xl border border-rose-300 bg-rose-50 px-3 py-1.5 dark:border-rose-500/40 dark:bg-rose-500/15">
              <span className="text-xs font-bold text-rose-700 dark:text-rose-300">{s.sure}</span>
              <button
                type="button"
                onClick={() => {
                  onResetAll()
                  setConfirmReset(false)
                }}
                className="rounded-lg bg-rose-600 px-2.5 py-1 text-xs font-bold text-white"
              >
                {s.yesWipe}
              </button>
              <button
                type="button"
                onClick={() => setConfirmReset(false)}
                className="text-xs font-semibold text-stone-600 dark:text-slate-300"
              >
                {s.cancel}
              </button>
            </div>
          )}
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="rounded-2xl border border-stone-200/90 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-stone-400">
            <BookOpen className="h-4 w-4 text-amber-500" />
            {s.totalAnswered}
          </div>
          <div className="mt-2 text-3xl font-extrabold tabular-nums text-stone-900 dark:text-white">
            {stats.totalAnswered.toLocaleString()}
          </div>
          <div className="mt-1 text-xs text-stone-500 dark:text-slate-400">
            {stats.totalCorrect.toLocaleString()} {s.correctLower}
          </div>
        </div>

        <div className="rounded-2xl border border-stone-200/90 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-stone-400">
            <Target className="h-4 w-4 text-emerald-500" />
            {s.overallAccuracy}
          </div>
          <div className="mt-2 text-3xl font-extrabold tabular-nums text-stone-900 dark:text-white">
            {accuracy}%
          </div>
          <div className="mt-1 text-xs text-stone-500 dark:text-slate-400">
            {s.acrossSessions(stats.history.length)}
          </div>
        </div>

        <div className="rounded-2xl border border-stone-200/90 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-stone-400">
            <Flame className="h-4 w-4 text-orange-500" />
            {s.longestStreak}
          </div>
          <div className="mt-2 text-3xl font-extrabold tabular-nums text-stone-900 dark:text-white">
            {stats.longestStreak}
          </div>
          <div className="mt-1 text-xs text-stone-500 dark:text-slate-400">
            {s.consecutiveRight}
          </div>
        </div>

        <div className="rounded-2xl border border-stone-200/90 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-stone-400">
            <Trophy className="h-4 w-4 text-sky-500" />
            {s.bankCoverage}
          </div>
          <div className="mt-2 text-3xl font-extrabold tabular-nums text-stone-900 dark:text-white">
            {seenPct.toFixed(1)}%
          </div>
          <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-stone-100 dark:bg-slate-800">
            <div
              className="h-full rounded-full bg-gradient-to-r from-amber-500 to-emerald-500"
              style={{ width: `${seenPct}%` }}
            />
          </div>
          <div className="mt-1 text-xs text-stone-500 dark:text-slate-400">
            {s.seenOf(stats.seenIds.length, meta.totalQuestions)}
          </div>
        </div>
      </div>

      {/* Personal Bests */}
      <section className="rounded-2xl border border-stone-200/90 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
        <h2 className="font-display mb-4 text-lg font-semibold text-stone-900 dark:text-white">
          {s.personalBestsTitle}
        </h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {bestPresets.map((p) => {
            const Icon = p.icon
            const best = stats.personalBests[p.key]
            return (
              <div
                key={p.key}
                className="flex items-center justify-between rounded-xl border border-stone-100 bg-stone-50/70 px-4 py-3 dark:border-slate-800 dark:bg-slate-800/40"
              >
                <div className="flex items-center gap-2.5">
                  <Icon className={`h-4 w-4 ${p.color}`} />
                  <span className="text-sm font-semibold text-stone-800 dark:text-slate-200">
                    {p.label}
                  </span>
                </div>
                {best ? (
                  <div className="text-right">
                    <div className="text-sm font-extrabold tabular-nums text-stone-900 dark:text-white">
                      {best.score.toLocaleString()} {s.pts}
                    </div>
                    <div className="text-[11px] text-stone-500 dark:text-slate-400">
                      {best.correct} {s.correctLower}
                    </div>
                  </div>
                ) : (
                  <span className="text-xs font-medium text-stone-400 dark:text-slate-500">
                    {s.notPlayed}
                  </span>
                )}
              </div>
            )
          })}
        </div>
      </section>

      {/* 66-Book Mastery Map */}
      <section className="rounded-2xl border border-stone-200/90 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="font-display text-lg font-semibold text-stone-900 dark:text-white">
              {s.masteryTitle}
            </h2>
            <p className="text-xs text-stone-500 dark:text-slate-400">{s.masterySub}</p>
          </div>
          <div className="flex items-center gap-3 text-[11px] font-semibold text-stone-500 dark:text-slate-400">
            <span className="flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-xs bg-stone-200 dark:bg-slate-800" /> {s.legendUnplayed}
            </span>
            <span className="flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-xs bg-amber-400" /> {s.legendLearning}
            </span>
            <span className="flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-xs bg-emerald-500" /> {s.legendMastered}
            </span>
          </div>
        </div>

        <div className="space-y-4">
          {[
            { title: s.otLabel, books: otBooks },
            { title: s.ntLabel, books: ntBooks },
          ].map((section) => (
            <div key={section.title}>
              <div className="mb-2 text-[11px] font-bold uppercase tracking-wider text-stone-400 dark:text-slate-500">
                {section.title}
              </div>
              <div className="grid grid-cols-3 gap-1.5 sm:grid-cols-6 md:grid-cols-8 lg:grid-cols-10">
                {section.books.map((b) => {
                  const prog = stats.bookProgress[b.id]
                  const acc = prog && prog.answered > 0 ? Math.round((prog.correct / prog.answered) * 100) : null
                  let bg =
                    'border-stone-200/80 bg-stone-50/70 text-stone-600 hover:border-amber-400 dark:border-slate-800 dark:bg-slate-800/40 dark:text-slate-400'
                  if (acc !== null) {
                    if (acc >= 80) {
                      bg =
                        'border-emerald-300 bg-emerald-50 text-emerald-900 hover:border-emerald-500 dark:border-emerald-500/40 dark:bg-emerald-500/15 dark:text-emerald-200'
                    } else if (acc >= 50) {
                      bg =
                        'border-amber-300 bg-amber-50 text-amber-900 hover:border-amber-500 dark:border-amber-500/40 dark:bg-amber-500/15 dark:text-amber-200'
                    } else {
                      bg =
                        'border-rose-300 bg-rose-50 text-rose-900 hover:border-rose-500 dark:border-rose-500/40 dark:bg-rose-500/15 dark:text-rose-200'
                    }
                  }
                  return (
                    <button
                      key={b.id}
                      type="button"
                      onClick={() => onPracticeBook(b.id)}
                      title={
                        prog
                          ? `${getBookName(b, lang)}: ${prog.correct}/${prog.answered} (${acc}%)`
                          : `${getBookName(b, lang)}: ${b.count}`
                      }
                      className={`rounded-lg border p-2 text-left transition ${bg}`}
                    >
                      <div className="truncate text-xs font-bold">{getBookShort(b, lang)}</div>
                      <div className="mt-0.5 text-[10px] opacity-80">
                        {acc !== null ? `${acc}% (${prog.answered})` : s.qsShort(b.count)}
                      </div>
                    </button>
                  )
                })}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Recent History */}
      <section className="rounded-2xl border border-stone-200/90 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
        <h2 className="font-display mb-4 text-lg font-semibold text-stone-900 dark:text-white">
          {s.recentSessionsTitle}
        </h2>
        {stats.history.length === 0 ? (
          <p className="py-6 text-center text-sm text-stone-500 dark:text-slate-400">
            {s.noSessionsYet}
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-stone-100 text-xs font-bold uppercase tracking-wider text-stone-400 dark:border-slate-800 dark:text-slate-500">
                  <th className="pb-2.5 pr-4">{s.colMode}</th>
                  <th className="pb-2.5 pr-4">{s.colScope}</th>
                  <th className="pb-2.5 pr-4">{s.colScore}</th>
                  <th className="pb-2.5 pr-4">{s.colAccuracy}</th>
                  <th className="pb-2.5 pr-4">{s.colStreak}</th>
                  <th className="pb-2.5">{s.colDate}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stone-100 dark:divide-slate-800/80">
                {stats.history.map((item) => (
                  <tr key={item.id} className="text-stone-700 dark:text-slate-300">
                    <td className="py-2.5 pr-4 font-semibold text-stone-900 dark:text-white">
                      {item.modeLabel}
                      {item.isPersonalBest && (
                        <span className="ml-1.5 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-800 dark:bg-amber-500/20 dark:text-amber-300">
                          PB
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 pr-4">{item.scopeLabel}</td>
                    <td className="py-2.5 pr-4 font-bold tabular-nums">
                      {item.score.toLocaleString()}
                    </td>
                    <td className="py-2.5 pr-4 tabular-nums">
                      {item.accuracy}% ({item.correct}/{item.total})
                    </td>
                    <td className="py-2.5 pr-4 tabular-nums">{item.bestStreak}</td>
                    <td className="py-2.5 text-xs text-stone-500 dark:text-slate-400">
                      {new Date(item.dateIso).toLocaleDateString(lang === 'es' ? 'es' : undefined, {
                        month: 'short',
                        day: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}
