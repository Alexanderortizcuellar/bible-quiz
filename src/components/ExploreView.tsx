import { useMemo, useState } from 'react'
import { BookOpen, Eye, EyeOff, Search, X } from 'lucide-react'
import type { CompactQuestion, QuizMeta } from '../types'

interface ExploreViewProps {
  meta: QuizMeta
  questions: CompactQuestion[] | null
}

const PAGE_SIZE = 30

export function ExploreView({ meta, questions }: ExploreViewProps) {
  const [query, setQuery] = useState('')
  const [bookFilter, setBookFilter] = useState<number>(-1) // -1=all, 0=General, 1..66=book
  const [typeFilter, setTypeFilter] = useState<number>(-1) // -1=all, 0=single, 1=multi, 2=tf
  const [showAllAnswers, setShowAllAnswers] = useState(true)
  const [revealedIds, setRevealedIds] = useState<Set<number>>(new Set())
  const [page, setPage] = useState(0)

  const filtered = useMemo(() => {
    if (!questions) return []
    const q = query.trim().toLowerCase()
    return questions.filter((item) => {
      if (bookFilter !== -1 && item.b !== bookFilter) return false
      if (typeFilter !== -1 && item.t !== typeFilter) return false
      if (!q) return true
      return (
        item.q.toLowerCase().includes(q) ||
        item.r.toLowerCase().includes(q) ||
        item.o.some((opt) => opt.toLowerCase().includes(q))
      )
    })
  }, [questions, query, bookFilter, typeFilter])

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE))
  const safePage = Math.min(page, totalPages - 1)
  const pageItems = filtered.slice(safePage * PAGE_SIZE, (safePage + 1) * PAGE_SIZE)

  const toggleReveal = (id: number) => {
    setRevealedIds((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
      <div>
        <h1 className="font-display text-3xl font-semibold text-stone-900 dark:text-white">
          Explore the Question Bank
        </h1>
        <p className="mt-1 text-sm text-stone-600 dark:text-slate-400">
          Search across all {meta.totalQuestions.toLocaleString()} Scripture-verified questions by keyword, book, or verse reference.
        </p>
      </div>

      {/* Controls */}
      <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-stone-200/90 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-stone-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value)
              setPage(0)
            }}
            placeholder="Search questions, answers, or references (e.g. Joshua 8, Naaman, parable)..."
            className="w-full rounded-xl border border-stone-200 bg-stone-50 py-2 pl-9 pr-8 text-sm outline-none focus:border-amber-500 focus:bg-white dark:border-slate-700 dark:bg-slate-800 dark:text-white"
          />
          {query && (
            <button
              type="button"
              onClick={() => {
                setQuery('')
                setPage(0)
              }}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-stone-400 hover:text-stone-600"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        <select
          value={bookFilter}
          onChange={(e) => {
            setBookFilter(Number(e.target.value))
            setPage(0)
          }}
          className="rounded-xl border border-stone-200 bg-stone-50 px-3 py-2 text-sm font-medium text-stone-700 outline-none focus:border-amber-500 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
        >
          <option value={-1}>All 66 Books + General</option>
          <option value={0}>General Bible Trivia</option>
          {meta.books.map((b) => (
            <option key={b.id} value={b.id}>
              {b.name} ({b.count})
            </option>
          ))}
        </select>

        <select
          value={typeFilter}
          onChange={(e) => {
            setTypeFilter(Number(e.target.value))
            setPage(0)
          }}
          className="rounded-xl border border-stone-200 bg-stone-50 px-3 py-2 text-sm font-medium text-stone-700 outline-none focus:border-amber-500 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
        >
          <option value={-1}>All Formats</option>
          <option value={0}>Single Choice</option>
          <option value={1}>Multi-Select</option>
          <option value={2}>True / False</option>
        </select>

        <button
          type="button"
          onClick={() => {
            setShowAllAnswers((v) => !v)
            setRevealedIds(new Set())
          }}
          className="inline-flex items-center gap-1.5 rounded-xl border border-stone-200 bg-white px-3.5 py-2 text-xs font-bold text-stone-700 hover:bg-stone-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
        >
          {showAllAnswers ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
          {showAllAnswers ? 'Hide Answers (Study)' : 'Show All Answers'}
        </button>
      </div>

      {!questions ? (
        <div className="py-12 text-center text-sm text-stone-500">Loading question bank...</div>
      ) : (
        <>
          <div className="flex items-center justify-between text-xs font-semibold text-stone-500 dark:text-slate-400">
            <span>
              Showing {filtered.length === 0 ? 0 : safePage * PAGE_SIZE + 1}–
              {Math.min((safePage + 1) * PAGE_SIZE, filtered.length)} of{' '}
              {filtered.length.toLocaleString()} matches
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={safePage === 0}
                onClick={() => setPage((p) => Math.max(0, p - 1))}
                className="rounded-lg border border-stone-200 px-3 py-1 disabled:opacity-40 dark:border-slate-700"
              >
                Prev
              </button>
              <span>
                Page {safePage + 1} / {totalPages}
              </span>
              <button
                type="button"
                disabled={safePage >= totalPages - 1}
                onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
                className="rounded-lg border border-stone-200 px-3 py-1 disabled:opacity-40 dark:border-slate-700"
              >
                Next
              </button>
            </div>
          </div>

          <div className="space-y-3">
            {pageItems.map((item) => {
              const revealed = showAllAnswers || revealedIds.has(item.i)
              return (
                <div
                  key={item.i}
                  className="rounded-2xl border border-stone-200/90 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <h3 className="font-display flex-1 text-base font-semibold text-stone-900 dark:text-stone-100">
                      {item.q}
                    </h3>
                    <div className="flex items-center gap-1.5">
                      {item.t === 1 && (
                        <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-bold text-amber-800 dark:bg-amber-500/20 dark:text-amber-300">
                          Multi
                        </span>
                      )}
                      <span className="inline-flex items-center gap-1 rounded-full bg-stone-100 px-2.5 py-0.5 text-xs font-bold text-amber-800 dark:bg-slate-800 dark:text-amber-300">
                        <BookOpen className="h-3 w-3" />
                        {item.r}
                      </span>
                    </div>
                  </div>

                  <div className="mt-3 flex flex-wrap gap-2">
                    {item.o.map((opt, idx) => {
                      const isAns = item.a.includes(idx)
                      return (
                        <span
                          key={idx}
                          className={`rounded-xl border px-3 py-1 text-xs font-medium ${
                            revealed && isAns
                              ? 'border-emerald-400 bg-emerald-50 font-bold text-emerald-900 dark:border-emerald-500/60 dark:bg-emerald-500/15 dark:text-emerald-200'
                              : 'border-stone-200/80 bg-stone-50/70 text-stone-600 dark:border-slate-800 dark:bg-slate-800/40 dark:text-slate-400'
                          }`}
                        >
                          {opt}
                        </span>
                      )
                    })}
                  </div>

                  {!showAllAnswers && (
                    <button
                      type="button"
                      onClick={() => toggleReveal(item.i)}
                      className="mt-3 text-xs font-bold text-amber-700 hover:underline dark:text-amber-400"
                    >
                      {revealed ? 'Hide Answer & Verse' : 'Reveal Answer & ESV Verse'}
                    </button>
                  )}

                  {revealed && item.v && (
                    <blockquote className="font-display mt-3 border-l-2 border-amber-400/70 pl-3 text-xs italic leading-relaxed text-stone-600 dark:text-slate-300">
                      &ldquo;{item.v}&rdquo;
                    </blockquote>
                  )}
                </div>
              )
            })}
          </div>
        </>
      )}
    </div>
  )
}
