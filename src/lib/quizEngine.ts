import type {
  BookMeta,
  CompactQuestion,
  QuestionFilter,
  SessionConfig,
  ShuffledQuestion,
} from '../types'

export function filterQuestions(
  all: CompactQuestion[],
  filter: QuestionFilter,
  bookMap: Map<number, BookMeta>
): CompactQuestion[] {
  const catSet = new Set(filter.categories)
  const bookSet = new Set(filter.bookIds)

  return all.filter((q) => {
    // Question type filter
    if (q.t === 0 && !filter.includeSingle) return false
    if (q.t === 1 && !filter.includeMulti) return false
    if (q.t === 2 && !filter.includeTrueFalse) return false

    // Scope filter
    if (filter.scope === 'all') return true
    if (filter.scope === 'old') return q.b >= 1 && q.b <= 39
    if (filter.scope === 'new') return q.b >= 40 && q.b <= 66
    if (filter.scope === 'category') {
      if (catSet.size === 0) return true
      const cat = q.b === 0 ? 'General Bible' : bookMap.get(q.b)?.category ?? 'General Bible'
      return catSet.has(cat)
    }
    if (filter.scope === 'books') {
      if (bookSet.size === 0) return true
      return bookSet.has(q.b)
    }
    return true
  })
}

export function shuffleArray<T>(items: T[]): T[] {
  const arr = items.slice()
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[arr[i], arr[j]] = [arr[j], arr[i]]
  }
  return arr
}

/**
 * Build a smart question queue that prioritizes unseen questions first,
 * then appends shuffled seen questions so sessions never run dry unexpectedly.
 */
export function buildQuestionQueue(
  pool: CompactQuestion[],
  seenIds: Set<number>,
  preferUnseen: boolean
): CompactQuestion[] {
  if (!preferUnseen || seenIds.size === 0) {
    return shuffleArray(pool)
  }
  const unseen: CompactQuestion[] = []
  const seen: CompactQuestion[] = []
  for (const q of pool) {
    if (seenIds.has(q.i)) seen.push(q)
    else unseen.push(q)
  }
  return [...shuffleArray(unseen), ...shuffleArray(seen)]
}

/**
 * Shuffle options for a question (keeping True/False and Yes/No in canonical order!)
 * and remap correct answer indices accurately.
 */
export function prepareShuffledQuestion(q: CompactQuestion): ShuffledQuestion {
  // Keep True/False and Yes/No in natural order (True first, Yes first)
  if (q.t === 2 && q.o.length === 2) {
    const first = q.o[0].toLowerCase()
    if (first === 'false' || first === 'no') {
      return {
        source: q,
        options: [q.o[1], q.o[0]],
        correctIndices: q.a.map((idx) => (idx === 0 ? 1 : 0)).sort((a, b) => a - b),
      }
    }
    return {
      source: q,
      options: q.o.slice(),
      correctIndices: q.a.slice().sort((a, b) => a - b),
    }
  }

  const indexed = q.o.map((text, origIdx) => ({ text, origIdx }))
  const shuffled = shuffleArray(indexed)
  const correctSet = new Set(q.a)
  const correctIndices: number[] = []
  shuffled.forEach((item, newIdx) => {
    if (correctSet.has(item.origIdx)) {
      correctIndices.push(newIdx)
    }
  })

  return {
    source: q,
    options: shuffled.map((x) => x.text),
    correctIndices,
  }
}

export function isSelectionCorrect(selected: number[], correct: number[]): boolean {
  if (selected.length !== correct.length) return false
  const a = [...selected].sort((x, y) => x - y)
  const b = [...correct].sort((x, y) => x - y)
  return a.every((v, idx) => v === b[idx])
}

export function calculatePoints(streakAfter: number, isMulti: boolean): number {
  const base = isMulti ? 150 : 100
  const streakBonus = Math.min(streakAfter - 1, 10) * 15
  return base + Math.max(0, streakBonus)
}

export function getModeKey(config: SessionConfig): string {
  if (config.mode === 'timed') return `timed_${config.durationSec}`
  if (config.mode === 'survival') return `survival_${config.maxMistakes}`
  return `practice_${config.practiceCount}`
}

export function getModeLabel(config: SessionConfig): string {
  if (config.mode === 'timed') {
    const mins = config.durationSec / 60
    return Number.isInteger(mins) ? `Timed ${mins}m` : `Timed ${config.durationSec}s`
  }
  if (config.mode === 'survival') {
    return config.maxMistakes === 1
      ? 'Sudden Death (1 life)'
      : `Survival (${config.maxMistakes} lives)`
  }
  return config.practiceCount === 0 ? 'Practice (Endless)' : `Practice (${config.practiceCount} Qs)`
}

export function getScopeLabel(filter: QuestionFilter, bookMap: Map<number, BookMeta>): string {
  if (filter.scope === 'all') return 'Whole Bible'
  if (filter.scope === 'old') return 'Old Testament'
  if (filter.scope === 'new') return 'New Testament'
  if (filter.scope === 'category') {
    if (filter.categories.length === 0) return 'Whole Bible'
    if (filter.categories.length === 1) return filter.categories[0]
    return `${filter.categories.length} Categories`
  }
  if (filter.scope === 'books') {
    if (filter.bookIds.length === 0) return 'Whole Bible'
    if (filter.bookIds.length === 1) return bookMap.get(filter.bookIds[0])?.name ?? '1 Book'
    if (filter.bookIds.length <= 2) {
      return filter.bookIds.map((id) => bookMap.get(id)?.short ?? '').join(', ')
    }
    return `${filter.bookIds.length} Books`
  }
  return 'Whole Bible'
}
