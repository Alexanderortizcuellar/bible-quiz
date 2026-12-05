import { useMemo, useState } from 'react'
import {
  BookOpen,
  Check,
  Clock,
  Filter,
  Flame,
  Heart,
  Play,
  Search,
  Sparkles,
  Trophy,
  X,
} from 'lucide-react'
import type {
  BookMeta,
  GameMode,
  PlayerStats,
  QuizMeta,
  ScopeKind,
  SessionConfig,
} from '../types'
import { getModeKey, getModeLabel, getScopeLabel } from '../lib/quizEngine'

interface PlaySetupProps {
  meta: QuizMeta
  bookMap: Map<number, BookMeta>
  config: SessionConfig
  onConfigChange: (next: SessionConfig) => void
  matchingCount: number
  unseenMatchingCount: number
  questionsReady: boolean
  stats: PlayerStats
  onStart: () => void
}

const TIMED_OPTIONS = [
  { sec: 60, label: '1 min' },
  { sec: 120, label: '2 min' },
  { sec: 240, label: '4 min' },
  { sec: 300, label: '5 min' },
]

const SURVIVAL_OPTIONS = [
  { lives: 3, label: '3 Lives' },
  { lives: 2, label: '2 Lives' },
  { lives: 1, label: '1 Life (Sudden Death)' },
]

const PRACTICE_OPTIONS = [
  { count: 10, label: '10 Qs' },
  { count: 20, label: '20 Qs' },
  { count: 50, label: '50 Qs' },
  { count: 0, label: 'Endless' },
]

export function PlaySetup({
  meta,
  bookMap,
  config,
  onConfigChange,
  matchingCount,
  unseenMatchingCount,
  questionsReady,
  stats,
  onStart,
}: PlaySetupProps) {
  const [bookSearch, setBookSearch] = useState('')

  const otBooks = useMemo(
    () => meta.books.filter((b) => b.testament === 'Old Testament'),
    [meta.books]
  )
  const ntBooks = useMemo(
    () => meta.books.filter((b) => b.testament === 'New Testament'),
    [meta.books]
  )

  const filterBooks = (list: BookMeta[]) => {
    const q = bookSearch.trim().toLowerCase()
    if (!q) return list
    return list.filter(
      (b) =>
        b.name.toLowerCase().includes(q) ||
        b.short.toLowerCase().includes(q) ||
        b.category.toLowerCase().includes(q)
    )
  }

  const updateMode = (mode: GameMode) => onConfigChange({ ...config, mode })
  const updateFilter = (patch: Partial<SessionConfig['filter']>) =>
    onConfigChange({ ...config, filter: { ...config.filter, ...patch } })

  const toggleCategory = (cat: string) => {
    const set = new Set(config.filter.categories)
    if (set.has(cat)) set.delete(cat)
    else set.add(cat)
    updateFilter({ scope: 'category', categories: Array.from(set) })
  }

  const toggleBook = (bookId: number) => {
    const set = new Set(config.filter.bookIds)
    if (set.has(bookId)) set.delete(bookId)
    else set.add(bookId)
    updateFilter({ scope: 'books', bookIds: Array.from(set) })
  }

  const currentModeKey = getModeKey(config)
  const currentBest = stats.personalBests[currentModeKey]
  const canStart = questionsReady && matchingCount > 0

  const modeCards: {
    id: GameMode
    title: string
    subtitle: string
    icon: typeof Clock
    accent: string
    bestKey: string
  }[] = [
    {
      id: 'timed',
      title: 'Timed Blitz',
      subtitle: 'Race the clock for 2 or 4 minutes. Chain streaks for bonus points.',
      icon: Clock,
      accent: 'from-amber-500 to-orange-600',
      bestKey: `timed_${config.durationSec}`,
    },
    {
      id: 'survival',
      title: 'Survival Mode',
      subtitle: 'Answer as many as you can. Make 2 or 3 mistakes and the run ends.',
      icon: Heart,
      accent: 'from-rose-500 to-red-600',
      bestKey: `survival_${config.maxMistakes}`,
    },
    {
      id: 'practice',
      title: 'Practice & Study',
      subtitle: 'Untimed Scripture exploration with full ESV verse context after every question.',
      icon: BookOpen,
      accent: 'from-emerald-500 to-teal-600',
      bestKey: '',
    },
  ]

  const scopeTabs: { id: ScopeKind; label: string }[] = [
    { id: 'all', label: 'Whole Bible' },
    { id: 'old', label: 'Old Testament' },
    { id: 'new', label: 'New Testament' },
    { id: 'category', label: 'By Category' },
    { id: 'books', label: 'By Book (66)' },
  ]

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-8 sm:px-6 sm:py-10">
      {/* Hero */}
      <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <div className="mb-2 inline-flex items-center gap-1.5 rounded-full border border-amber-300/70 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-300">
            <Sparkles className="h-3.5 w-3.5" />
            All 66 Books · Scripture-Verified Bank
          </div>
          <h1 className="font-display text-3xl font-semibold tracking-tight text-stone-900 sm:text-4xl dark:text-stone-50">
            Test your knowledge of Scripture
          </h1>
          <p className="mt-1.5 max-w-2xl text-sm text-stone-600 sm:text-base dark:text-slate-400">
            Choose a timed sprint, test your endurance in survival mode, or study specific books with instant ESV verse references.
          </p>
        </div>
        {stats.totalAnswered > 0 && (
          <div className="flex items-center gap-4 self-start rounded-2xl border border-stone-200/90 bg-white/90 px-4 py-2.5 shadow-xs sm:self-auto dark:border-slate-800 dark:bg-slate-900/90">
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-wider text-stone-400 dark:text-slate-500">
                Accuracy
              </div>
              <div className="text-lg font-bold text-stone-900 dark:text-white">
                {Math.round((stats.totalCorrect / stats.totalAnswered) * 100)}%
              </div>
            </div>
            <div className="h-7 w-px bg-stone-200 dark:bg-slate-800" />
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-wider text-stone-400 dark:text-slate-500">
                Best Streak
              </div>
              <div className="flex items-center gap-1 text-lg font-bold text-amber-600 dark:text-amber-400">
                <Flame className="h-4 w-4" />
                {stats.longestStreak}
              </div>
            </div>
          </div>
        )}
      </section>

      {/* Step 1: Game Mode Selector */}
      <section className="space-y-4">
        <div className="grid gap-4 md:grid-cols-3">
          {modeCards.map((card) => {
            const Icon = card.icon
            const selected = config.mode === card.id
            const best = card.bestKey ? stats.personalBests[card.bestKey] : undefined
            return (
              <button
                key={card.id}
                type="button"
                onClick={() => updateMode(card.id)}
                className={`group relative flex flex-col justify-between rounded-2xl border p-5 text-left transition-all ${
                  selected
                    ? 'border-amber-500 bg-white shadow-md shadow-amber-900/5 ring-2 ring-amber-500/20 dark:border-amber-400 dark:bg-slate-900 dark:ring-amber-400/20'
                    : 'border-stone-200/90 bg-white/75 hover:border-stone-300 hover:bg-white dark:border-slate-800 dark:bg-slate-900/60 dark:hover:border-slate-700 dark:hover:bg-slate-900'
                }`}
              >
                <div>
                  <div className="mb-3 flex items-center justify-between">
                    <div
                      className={`flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br ${card.accent} text-white shadow-sm`}
                    >
                      <Icon className="h-5 w-5" />
                    </div>
                    {selected && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-bold text-amber-800 dark:bg-amber-500/20 dark:text-amber-300">
                        <Check className="h-3 w-3" /> Selected
                      </span>
                    )}
                  </div>
                  <h2 className="font-display text-xl font-semibold text-stone-900 dark:text-stone-100">
                    {card.title}
                  </h2>
                  <p className="mt-1 text-sm leading-relaxed text-stone-600 dark:text-slate-400">
                    {card.subtitle}
                  </p>
                </div>

                {best && (
                  <div className="mt-4 flex items-center gap-1.5 border-t border-stone-100 pt-3 text-xs font-semibold text-amber-700 dark:border-slate-800 dark:text-amber-400">
                    <Trophy className="h-3.5 w-3.5" />
                    Best: {best.score.toLocaleString()} pts ({best.correct} correct)
                  </div>
                )}
              </button>
            )
          })}
        </div>

        {/* Mode-specific configuration strip */}
        <div className="rounded-2xl border border-stone-200/90 bg-white/90 p-4 sm:p-5 dark:border-slate-800 dark:bg-slate-900/80">
          {config.mode === 'timed' && (
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
              <div className="flex flex-wrap items-center gap-2">
                <span className="mr-1 text-xs font-bold uppercase tracking-wider text-stone-500 dark:text-slate-400">
                  Duration:
                </span>
                {TIMED_OPTIONS.map((opt) => (
                  <button
                    key={opt.sec}
                    type="button"
                    onClick={() => onConfigChange({ ...config, durationSec: opt.sec })}
                    className={`rounded-xl px-3.5 py-1.5 text-sm font-semibold transition ${
                      config.durationSec === opt.sec
                        ? 'bg-amber-600 text-white shadow-xs dark:bg-amber-500 dark:text-slate-950'
                        : 'bg-stone-100 text-stone-700 hover:bg-stone-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
              <label className="flex cursor-pointer items-center gap-2.5 text-sm font-medium text-stone-700 dark:text-slate-300">
                <input
                  type="checkbox"
                  checked={config.autoAdvanceTimed}
                  onChange={(e) =>
                    onConfigChange({ ...config, autoAdvanceTimed: e.target.checked })
                  }
                  className="h-4 w-4 rounded border-stone-300 accent-amber-600"
                />
                Auto-advance after 1.3s (faster pace)
              </label>
            </div>
          )}

          {config.mode === 'survival' && (
            <div className="flex flex-wrap items-center gap-2">
              <span className="mr-1 text-xs font-bold uppercase tracking-wider text-stone-500 dark:text-slate-400">
                Allowed Mistakes:
              </span>
              {SURVIVAL_OPTIONS.map((opt) => (
                <button
                  key={opt.lives}
                  type="button"
                  onClick={() => onConfigChange({ ...config, maxMistakes: opt.lives })}
                  className={`flex items-center gap-1.5 rounded-xl px-3.5 py-1.5 text-sm font-semibold transition ${
                    config.maxMistakes === opt.lives
                      ? 'bg-rose-600 text-white shadow-xs dark:bg-rose-500'
                      : 'bg-stone-100 text-stone-700 hover:bg-stone-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700'
                  }`}
                >
                  <Heart className="h-3.5 w-3.5 fill-current" />
                  {opt.label}
                </button>
              ))}
            </div>
          )}

          {config.mode === 'practice' && (
            <div className="flex flex-wrap items-center gap-2">
              <span className="mr-1 text-xs font-bold uppercase tracking-wider text-stone-500 dark:text-slate-400">
                Session Length:
              </span>
              {PRACTICE_OPTIONS.map((opt) => (
                <button
                  key={opt.count}
                  type="button"
                  onClick={() => onConfigChange({ ...config, practiceCount: opt.count })}
                  className={`rounded-xl px-3.5 py-1.5 text-sm font-semibold transition ${
                    config.practiceCount === opt.count
                      ? 'bg-emerald-600 text-white shadow-xs dark:bg-emerald-500 dark:text-slate-950'
                      : 'bg-stone-100 text-stone-700 hover:bg-stone-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700'
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Step 2: Scripture Scope & Question Type Filters */}
      <section className="rounded-2xl border border-stone-200/90 bg-white/90 p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900/80">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Filter className="h-4 w-4 text-amber-600 dark:text-amber-400" />
            <h3 className="font-display text-lg font-semibold text-stone-900 dark:text-stone-100">
              Scripture Scope & Formats
            </h3>
          </div>
          <span className="text-xs font-semibold text-stone-500 dark:text-slate-400">
            Active scope:{' '}
            <span className="text-stone-900 dark:text-amber-300">
              {getScopeLabel(config.filter, bookMap)}
            </span>
          </span>
        </div>

        {/* Scope pills */}
        <div className="flex flex-wrap gap-2">
          {scopeTabs.map((tab) => {
            const active = config.filter.scope === tab.id
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => updateFilter({ scope: tab.id })}
                className={`rounded-xl px-3.5 py-2 text-sm font-semibold transition ${
                  active
                    ? 'bg-stone-900 text-amber-50 dark:bg-amber-500 dark:text-slate-950'
                    : 'bg-stone-100 text-stone-700 hover:bg-stone-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700'
                }`}
              >
                {tab.label}
              </button>
            )
          })}
        </div>

        {/* Category Picker */}
        {config.filter.scope === 'category' && (
          <div className="mt-4 border-t border-stone-100 pt-4 dark:border-slate-800">
            <div className="mb-2.5 flex items-center justify-between">
              <span className="text-xs font-semibold text-stone-500 dark:text-slate-400">
                Select one or more Bible sections (leave empty for all):
              </span>
              {config.filter.categories.length > 0 && (
                <button
                  type="button"
                  onClick={() => updateFilter({ categories: [] })}
                  className="text-xs font-semibold text-amber-700 hover:underline dark:text-amber-400"
                >
                  Clear selection
                </button>
              )}
            </div>
            <div className="flex flex-wrap gap-2">
              {meta.categories.map((cat) => {
                const selected = config.filter.categories.includes(cat.name)
                return (
                  <button
                    key={cat.name}
                    type="button"
                    onClick={() => toggleCategory(cat.name)}
                    className={`flex items-center gap-2 rounded-xl border px-3 py-1.5 text-sm font-medium transition ${
                      selected
                        ? 'border-amber-500 bg-amber-50 text-amber-900 dark:border-amber-400 dark:bg-amber-500/15 dark:text-amber-200'
                        : 'border-stone-200 bg-white text-stone-700 hover:border-stone-300 dark:border-slate-700 dark:bg-slate-800/70 dark:text-slate-300'
                    }`}
                  >
                    <span>{cat.name}</span>
                    <span className="rounded-md bg-stone-100 px-1.5 py-0.5 text-[11px] font-bold text-stone-500 dark:bg-slate-900 dark:text-slate-400">
                      {cat.count.toLocaleString()}
                    </span>
                  </button>
                )
              })}
            </div>
          </div>
        )}

        {/* 66-Book Picker */}
        {config.filter.scope === 'books' && (
          <div className="mt-4 space-y-4 border-t border-stone-100 pt-4 dark:border-slate-800">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="relative flex-1 min-w-[200px] max-w-xs">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-stone-400" />
                <input
                  type="text"
                  value={bookSearch}
                  onChange={(e) => setBookSearch(e.target.value)}
                  placeholder="Filter books (e.g. Genesis, Acts)..."
                  className="w-full rounded-xl border border-stone-200 bg-stone-50 py-1.5 pl-9 pr-8 text-sm outline-none focus:border-amber-500 focus:bg-white dark:border-slate-700 dark:bg-slate-800 dark:text-white"
                />
                {bookSearch && (
                  <button
                    type="button"
                    onClick={() => setBookSearch('')}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 text-stone-400 hover:text-stone-600"
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
              {config.filter.bookIds.length > 0 && (
                <button
                  type="button"
                  onClick={() => updateFilter({ bookIds: [] })}
                  className="text-xs font-semibold text-amber-700 hover:underline dark:text-amber-400"
                >
                  Clear {config.filter.bookIds.length} selected
                </button>
              )}
            </div>

            {[
              { label: 'Old Testament (39)', list: filterBooks(otBooks) },
              { label: 'New Testament (27)', list: filterBooks(ntBooks) },
            ].map(
              (group) =>
                group.list.length > 0 && (
                  <div key={group.label}>
                    <div className="mb-2 text-[11px] font-bold uppercase tracking-wider text-stone-400 dark:text-slate-500">
                      {group.label}
                    </div>
                    <div className="grid grid-cols-3 gap-1.5 sm:grid-cols-5 md:grid-cols-7">
                      {group.list.map((b) => {
                        const selected = config.filter.bookIds.includes(b.id)
                        return (
                          <button
                            key={b.id}
                            type="button"
                            onClick={() => toggleBook(b.id)}
                            title={`${b.name} (${b.count} questions)`}
                            className={`flex items-center justify-between rounded-lg border px-2 py-1.5 text-xs font-semibold transition ${
                              selected
                                ? 'border-amber-500 bg-amber-500 text-white shadow-xs dark:text-slate-950'
                                : 'border-stone-200/80 bg-stone-50/70 text-stone-700 hover:border-amber-400 hover:bg-amber-50/60 dark:border-slate-800 dark:bg-slate-800/50 dark:text-slate-300 dark:hover:border-amber-500/50'
                            }`}
                          >
                            <span className="truncate">{b.short}</span>
                            <span
                              className={`ml-1 text-[10px] ${
                                selected
                                  ? 'text-amber-100 dark:text-slate-900'
                                  : 'text-stone-400 dark:text-slate-500'
                              }`}
                            >
                              {b.count}
                            </span>
                          </button>
                        )
                      })}
                    </div>
                  </div>
                )
            )}
          </div>
        )}

        {/* Question Type & Unseen Toggles */}
        <div className="mt-5 flex flex-wrap items-center justify-between gap-4 border-t border-stone-100 pt-4 dark:border-slate-800">
          <div className="flex flex-wrap items-center gap-4">
            <span className="text-xs font-bold uppercase tracking-wider text-stone-400 dark:text-slate-500">
              Formats:
            </span>
            <label className="flex cursor-pointer items-center gap-2 text-sm font-medium text-stone-700 dark:text-slate-300">
              <input
                type="checkbox"
                checked={config.filter.includeSingle}
                onChange={(e) => updateFilter({ includeSingle: e.target.checked })}
                className="h-4 w-4 rounded accent-amber-600"
              />
              Single Choice
            </label>
            <label className="flex cursor-pointer items-center gap-2 text-sm font-medium text-stone-700 dark:text-slate-300">
              <input
                type="checkbox"
                checked={config.filter.includeMulti}
                onChange={(e) => updateFilter({ includeMulti: e.target.checked })}
                className="h-4 w-4 rounded accent-amber-600"
              />
              Multi-Select
            </label>
            <label className="flex cursor-pointer items-center gap-2 text-sm font-medium text-stone-700 dark:text-slate-300">
              <input
                type="checkbox"
                checked={config.filter.includeTrueFalse}
                onChange={(e) => updateFilter({ includeTrueFalse: e.target.checked })}
                className="h-4 w-4 rounded accent-amber-600"
              />
              True / False
            </label>
          </div>

          <label className="flex cursor-pointer items-center gap-2 text-sm font-medium text-stone-700 dark:text-slate-300">
            <input
              type="checkbox"
              checked={config.filter.preferUnseen}
              onChange={(e) => updateFilter({ preferUnseen: e.target.checked })}
              className="h-4 w-4 rounded accent-amber-600"
            />
            Prioritize unseen questions
          </label>
        </div>
      </section>

      {/* Launch Bar */}
      <section className="flex flex-col items-stretch justify-between gap-4 rounded-2xl border border-amber-300/70 bg-gradient-to-r from-amber-50 via-white to-orange-50/70 p-5 shadow-sm sm:flex-row sm:items-center dark:border-amber-500/25 dark:from-amber-950/30 dark:via-slate-900 dark:to-slate-900">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-display text-xl font-semibold text-stone-900 dark:text-white">
              {getModeLabel(config)}
            </span>
            <span className="text-stone-400">·</span>
            <span className="text-sm font-semibold text-amber-800 dark:text-amber-300">
              {getScopeLabel(config.filter, bookMap)}
            </span>
          </div>
          <div className="mt-1 text-sm text-stone-600 dark:text-slate-400">
            {!questionsReady ? (
              <span>Loading 10,416 verified questions...</span>
            ) : matchingCount === 0 ? (
              <span className="font-semibold text-rose-600 dark:text-rose-400">
                No questions match the selected filters — enable at least one format.
              </span>
            ) : (
              <span>
                <strong className="text-stone-900 dark:text-stone-100">
                  {matchingCount.toLocaleString()}
                </strong>{' '}
                questions ready ·{' '}
                <strong className="text-emerald-700 dark:text-emerald-400">
                  {unseenMatchingCount.toLocaleString()}
                </strong>{' '}
                unseen
                {currentBest && (
                  <span className="ml-2 text-amber-700 dark:text-amber-400">
                    · Best: {currentBest.score.toLocaleString()} pts
                  </span>
                )}
              </span>
            )}
          </div>
        </div>

        <button
          type="button"
          disabled={!canStart}
          onClick={onStart}
          className="inline-flex items-center justify-center gap-2.5 rounded-xl bg-gradient-to-r from-amber-600 to-amber-500 px-7 py-3.5 text-base font-bold text-white shadow-md shadow-amber-900/20 transition-all hover:from-amber-500 hover:to-amber-400 hover:shadow-lg active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50 dark:text-slate-950"
        >
          <Play className="h-5 w-5 fill-current" />
          {questionsReady ? 'Start Session' : 'Loading...'}
        </button>
      </section>
    </div>
  )
}
