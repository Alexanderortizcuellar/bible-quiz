import type { AnsweredItem, Language, PlayerStats, SessionRecord } from '../types'

const STATS_KEY = 'scripture_quest_stats_v1'
const PREFS_KEY = 'scripture_quest_prefs_v1'

export interface UserPrefs {
  theme: 'light' | 'dark'
  soundEnabled: boolean
  lang: Language
}

const DEFAULT_STATS: PlayerStats = {
  totalAnswered: 0,
  totalCorrect: 0,
  longestStreak: 0,
  seenIds: [],
  personalBests: {},
  bookProgress: {},
  history: [],
}

function detectBrowserLang(): Language {
  if (typeof navigator !== 'undefined' && navigator.language?.toLowerCase().startsWith('es')) {
    return 'es'
  }
  return 'en'
}

export function loadPrefs(): UserPrefs {
  try {
    const raw = localStorage.getItem(PREFS_KEY)
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<UserPrefs>
      return {
        theme: parsed.theme === 'dark' ? 'dark' : 'light',
        soundEnabled: parsed.soundEnabled !== false,
        lang: parsed.lang === 'es' || parsed.lang === 'en' ? parsed.lang : detectBrowserLang(),
      }
    }
  } catch {
    // ignore storage errors
  }
  const prefersDark =
    typeof window !== 'undefined' &&
    window.matchMedia?.('(prefers-color-scheme: dark)').matches
  return { theme: prefersDark ? 'dark' : 'light', soundEnabled: true, lang: detectBrowserLang() }
}

export function savePrefs(prefs: UserPrefs): void {
  try {
    localStorage.setItem(PREFS_KEY, JSON.stringify(prefs))
  } catch {
    // ignore
  }
}

export function loadStats(): PlayerStats {
  try {
    const raw = localStorage.getItem(STATS_KEY)
    if (!raw) return { ...DEFAULT_STATS }
    const parsed = JSON.parse(raw) as Partial<PlayerStats>
    return {
      totalAnswered: parsed.totalAnswered ?? 0,
      totalCorrect: parsed.totalCorrect ?? 0,
      longestStreak: parsed.longestStreak ?? 0,
      seenIds: Array.isArray(parsed.seenIds) ? parsed.seenIds : [],
      personalBests: parsed.personalBests ?? {},
      bookProgress: parsed.bookProgress ?? {},
      history: Array.isArray(parsed.history) ? parsed.history : [],
    }
  } catch {
    return { ...DEFAULT_STATS }
  }
}

export function saveStats(stats: PlayerStats): void {
  try {
    localStorage.setItem(STATS_KEY, JSON.stringify(stats))
  } catch {
    // ignore quota errors
  }
}

export function recordCompletedSession(
  current: PlayerStats,
  modeKey: string,
  record: Omit<SessionRecord, 'isPersonalBest'>,
  answered: AnsweredItem[]
): { nextStats: PlayerStats; isPersonalBest: boolean } {
  const seenSet = new Set(current.seenIds)
  const bookProgress = { ...current.bookProgress }

  for (const item of answered) {
    seenSet.add(item.question.source.i)
    const bid = item.question.source.b
    if (bid > 0) {
      const prev = bookProgress[bid] ?? { answered: 0, correct: 0 }
      bookProgress[bid] = {
        answered: prev.answered + 1,
        correct: prev.correct + (item.isCorrect ? 1 : 0),
      }
    }
  }

  const prevBest = current.personalBests[modeKey]
  const isPersonalBest =
    record.total > 0 &&
    record.mode !== 'practice' &&
    (!prevBest ||
      record.score > prevBest.score ||
      (record.score === prevBest.score && record.correct > prevBest.correct))

  const personalBests = { ...current.personalBests }
  if (isPersonalBest) {
    personalBests[modeKey] = {
      score: record.score,
      correct: record.correct,
      dateIso: record.dateIso,
    }
  }

  const fullRecord: SessionRecord = { ...record, isPersonalBest }
  const nextStats: PlayerStats = {
    totalAnswered: current.totalAnswered + record.total,
    totalCorrect: current.totalCorrect + record.correct,
    longestStreak: Math.max(current.longestStreak, record.bestStreak),
    seenIds: Array.from(seenSet),
    personalBests,
    bookProgress,
    history: [fullRecord, ...current.history].slice(0, 35),
  }

  saveStats(nextStats)
  return { nextStats, isPersonalBest }
}

export function resetSeenQuestions(current: PlayerStats): PlayerStats {
  const next = { ...current, seenIds: [] }
  saveStats(next)
  return next
}

export function resetAllStats(): PlayerStats {
  const fresh = { ...DEFAULT_STATS }
  saveStats(fresh)
  return fresh
}
