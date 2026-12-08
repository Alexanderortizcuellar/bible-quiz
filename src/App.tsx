import { useCallback, useEffect, useMemo, useState } from 'react'
import { Navbar } from './components/Navbar'
import { PlaySetup } from './components/PlaySetup'
import { QuizArena } from './components/QuizArena'
import { SessionSummary } from './components/SessionSummary'
import { StatsView } from './components/StatsView'
import { ExploreView } from './components/ExploreView'
import { loadMeta, loadQuestions } from './lib/dataLoader'
import { buildQuestionQueue, filterQuestions, getModeKey } from './lib/quizEngine'
import { getModeLabelI18n, getScopeLabelI18n, STRINGS } from './lib/i18n'
import {
  loadPrefs,
  loadStats,
  recordCompletedSession,
  resetAllStats,
  resetSeenQuestions,
  savePrefs,
} from './lib/storage'
import { playFinish } from './lib/sound'
import type {
  ActiveTab,
  AnsweredItem,
  BookMeta,
  CompactQuestion,
  Language,
  PlayerStats,
  QuizMeta,
  SessionConfig,
  SessionRecord,
} from './types'

const DEFAULT_CONFIG: SessionConfig = {
  mode: 'timed',
  durationSec: 120,
  maxMistakes: 3,
  practiceCount: 20,
  autoAdvanceTimed: true,
  filter: {
    scope: 'all',
    categories: [],
    bookIds: [],
    includeSingle: true,
    includeMulti: true,
    includeTrueFalse: true,
    preferUnseen: true,
  },
}

export default function App() {
  const [prefs, setPrefs] = useState(loadPrefs)
  const [stats, setStats] = useState<PlayerStats>(loadStats)
  const [activeTab, setActiveTab] = useState<ActiveTab>('play')
  const [config, setConfig] = useState<SessionConfig>(DEFAULT_CONFIG)

  const [meta, setMeta] = useState<QuizMeta | null>(null)
  const [questionsByLang, setQuestionsByLang] = useState<
    Partial<Record<Language, CompactQuestion[]>>
  >({})
  const [loadError, setLoadError] = useState<string | null>(null)

  const [activeQueue, setActiveQueue] = useState<CompactQuestion[] | null>(null)
  const [sessionResult, setSessionResult] = useState<{
    record: SessionRecord
    endReason: string
    answered: AnsweredItem[]
  } | null>(null)

  const lang = prefs.lang
  const s = STRINGS[lang]
  const questions = questionsByLang[lang] ?? null

  // Sync dark mode class, document language, and title
  useEffect(() => {
    const root = document.documentElement
    if (prefs.theme === 'dark') root.classList.add('dark')
    else root.classList.remove('dark')
    root.lang = prefs.lang
    document.title = STRINGS[prefs.lang].pageTitle
    savePrefs(prefs)
  }, [prefs])

  // Load metadata once
  useEffect(() => {
    let alive = true
    loadMeta()
      .then((m) => {
        if (alive) setMeta(m)
      })
      .catch((err) => {
        if (alive) setLoadError(String(err))
      })
    return () => {
      alive = false
    }
  }, [])

  // Lazy-load the active language's questions bundle (cached per language)
  useEffect(() => {
    if (questionsByLang[lang]) return
    let alive = true
    loadQuestions(lang)
      .then((qs) => {
        if (alive) {
          setQuestionsByLang((prev) => ({ ...prev, [lang]: qs }))
        }
      })
      .catch((err) => {
        if (alive) setLoadError(String(err))
      })
    return () => {
      alive = false
    }
  }, [lang, questionsByLang])

  const bookMap = useMemo(() => {
    const m = new Map<number, BookMeta>()
    if (meta) {
      for (const b of meta.books) m.set(b.id, b)
    }
    return m
  }, [meta])

  const seenSet = useMemo(() => new Set(stats.seenIds), [stats.seenIds])

  const matchingPool = useMemo(() => {
    if (!questions) return []
    return filterQuestions(questions, config.filter, bookMap)
  }, [questions, config.filter, bookMap])

  const unseenMatchingCount = useMemo(() => {
    if (!matchingPool.length) return 0
    let count = 0
    for (const q of matchingPool) {
      if (!seenSet.has(q.i)) count++
    }
    return count
  }, [matchingPool, seenSet])

  const startSession = useCallback(
    (overrideConfig?: SessionConfig) => {
      if (!questions) return
      const cfg = overrideConfig ?? config
      const pool = filterQuestions(questions, cfg.filter, bookMap)
      if (pool.length === 0) return
      const queue = buildQuestionQueue(pool, seenSet, cfg.filter.preferUnseen)
      setSessionResult(null)
      setActiveQueue(queue)
      setActiveTab('play')
      window.scrollTo({ top: 0, behavior: 'smooth' })
    },
    [bookMap, config, questions, seenSet]
  )

  const handleSessionFinish = useCallback(
    (
      answered: AnsweredItem[],
      score: number,
      bestStreak: number,
      durationSec: number,
      endReason: string
    ) => {
      const correct = answered.filter((a) => a.isCorrect).length
      const total = answered.length
      const wrong = total - correct
      const accuracy = total > 0 ? Math.round((correct / total) * 100) : 0

      const baseRecord: Omit<SessionRecord, 'isPersonalBest'> = {
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        dateIso: new Date().toISOString(),
        mode: config.mode,
        modeLabel: getModeLabelI18n(config, lang),
        scopeLabel: getScopeLabelI18n(config.filter, bookMap, meta?.categories ?? [], lang),
        score,
        correct,
        wrong,
        total,
        accuracy,
        bestStreak,
        durationSec,
      }

      const modeKey = getModeKey(config)
      const { nextStats, isPersonalBest } = recordCompletedSession(
        stats,
        modeKey,
        baseRecord,
        answered
      )

      setStats(nextStats)
      setActiveQueue(null)
      setSessionResult({
        record: { ...baseRecord, isPersonalBest },
        endReason,
        answered,
      })
      playFinish(prefs.soundEnabled, isPersonalBest)
      window.scrollTo({ top: 0, behavior: 'smooth' })
    },
    [bookMap, config, lang, meta?.categories, prefs.soundEnabled, stats]
  )

  const handlePracticeBook = useCallback(
    (bookId: number) => {
      const nextConfig: SessionConfig = {
        ...config,
        mode: 'practice',
        practiceCount: 20,
        filter: {
          ...config.filter,
          scope: 'books',
          bookIds: [bookId],
          includeSingle: true,
          includeMulti: true,
          includeTrueFalse: true,
        },
      }
      setConfig(nextConfig)
      startSession(nextConfig)
    },
    [config, startSession]
  )

  const isPlaying = activeQueue !== null

  return (
    <div className="bg-manuscript-glow flex min-h-screen flex-col text-stone-900 transition-colors dark:text-stone-100">
      <Navbar
        lang={lang}
        onLangChange={(nextLang) => {
          setSessionResult(null)
          setPrefs((p) => ({ ...p, lang: nextLang }))
        }}
        activeTab={activeTab}
        onTabChange={(tab) => {
          setSessionResult(null)
          setActiveTab(tab)
        }}
        theme={prefs.theme}
        onToggleTheme={() =>
          setPrefs((p) => ({ ...p, theme: p.theme === 'dark' ? 'light' : 'dark' }))
        }
        soundEnabled={prefs.soundEnabled}
        onToggleSound={() => setPrefs((p) => ({ ...p, soundEnabled: !p.soundEnabled }))}
        totalQuestions={meta?.totalQuestions ?? 10416}
        isPlaying={isPlaying}
      />

      <main className="flex-1">
        {loadError ? (
          <div className="mx-auto max-w-lg px-4 py-16 text-center">
            <div className="rounded-2xl border border-rose-200 bg-rose-50 p-6 text-rose-800 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-200">
              <div className="font-display text-lg font-semibold">{s.loadErrorTitle}</div>
              <p className="mt-2 text-sm opacity-80">{loadError}</p>
            </div>
          </div>
        ) : !meta ? (
          <div className="flex flex-col items-center justify-center gap-3 py-24 text-stone-500 dark:text-slate-400">
            <div className="h-8 w-8 animate-spin rounded-full border-2 border-amber-500 border-t-transparent" />
            <span className="text-sm font-medium">{s.openingApp}</span>
          </div>
        ) : isPlaying ? (
          <QuizArena
            lang={lang}
            config={config}
            queue={activeQueue}
            bookMap={bookMap}
            soundEnabled={prefs.soundEnabled}
            onFinish={handleSessionFinish}
            onQuit={() => setActiveQueue(null)}
          />
        ) : sessionResult ? (
          <SessionSummary
            lang={lang}
            record={sessionResult.record}
            endReason={sessionResult.endReason}
            answered={sessionResult.answered}
            onPlayAgain={() => startSession()}
            onBackHome={() => setSessionResult(null)}
          />
        ) : activeTab === 'play' ? (
          <PlaySetup
            lang={lang}
            meta={meta}
            bookMap={bookMap}
            config={config}
            onConfigChange={setConfig}
            matchingCount={matchingPool.length}
            unseenMatchingCount={unseenMatchingCount}
            questionsReady={questions !== null}
            stats={stats}
            onStart={() => startSession()}
          />
        ) : activeTab === 'stats' ? (
          <StatsView
            lang={lang}
            meta={meta}
            stats={stats}
            onPracticeBook={handlePracticeBook}
            onResetSeen={() => setStats((st) => resetSeenQuestions(st))}
            onResetAll={() => setStats(resetAllStats())}
          />
        ) : (
          <ExploreView lang={lang} meta={meta} questions={questions} />
        )}
      </main>

      {!isPlaying && (
        <footer className="border-t border-stone-200/70 py-5 text-center text-xs text-stone-400 dark:border-slate-800/80 dark:text-slate-500">
          {s.footerText(meta?.totalQuestions ?? 10416)}
        </footer>
      )}
    </div>
  )
}
