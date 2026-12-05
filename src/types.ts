export type QuestionTypeCode = 0 | 1 | 2 // 0=single_choice, 1=multi_select, 2=true_false

export interface BookMeta {
  id: number
  short: string
  name: string
  testament: 'Old Testament' | 'New Testament'
  category: string
  color: string
  chapters: number
  count: number
}

export interface CategoryMeta {
  name: string
  count: number
}

export interface QuizMeta {
  version: number
  totalQuestions: number
  books: BookMeta[]
  categories: CategoryMeta[]
  typeCounts: Record<string, number>
  testamentCounts: Record<string, number>
}

export interface CompactQuestion {
  i: number // id
  q: string // question text
  o: string[] // options
  a: number[] // correct 0-based indices
  t: QuestionTypeCode // 0=single, 1=multi, 2=true_false
  r: string // canonical quote ref (e.g. "Joshua 8:2" or "General")
  b: number // book_id (0 = General)
  c: number // chapter (0 = General)
  v: string // ESV verse text
}

export interface ShuffledQuestion {
  source: CompactQuestion
  options: string[]
  correctIndices: number[] // sorted 0-based indices into `options`
}

export type GameMode = 'timed' | 'survival' | 'practice'

export type ScopeKind = 'all' | 'old' | 'new' | 'category' | 'books'

export interface QuestionFilter {
  scope: ScopeKind
  categories: string[]
  bookIds: number[]
  includeSingle: boolean
  includeMulti: boolean
  includeTrueFalse: boolean
  preferUnseen: boolean
}

export interface SessionConfig {
  mode: GameMode
  durationSec: number // for timed (e.g., 120, 240, 300)
  maxMistakes: number // for survival (e.g., 1, 2, 3)
  practiceCount: number // for practice (10, 20, 50, 0=endless)
  autoAdvanceTimed: boolean // brief feedback then auto-advance in timed mode
  filter: QuestionFilter
}

export interface AnsweredItem {
  question: ShuffledQuestion
  selectedIndices: number[]
  isCorrect: boolean
  timeMs: number
  pointsEarned: number
}

export interface SessionRecord {
  id: string
  dateIso: string
  mode: GameMode
  modeLabel: string
  scopeLabel: string
  score: number
  correct: number
  wrong: number
  total: number
  accuracy: number
  bestStreak: number
  durationSec: number
  isPersonalBest: boolean
}

export interface BookProgress {
  answered: number
  correct: number
}

export interface PlayerStats {
  totalAnswered: number
  totalCorrect: number
  longestStreak: number
  seenIds: number[]
  personalBests: Record<string, { score: number; correct: number; dateIso: string }>
  bookProgress: Record<number, BookProgress>
  history: SessionRecord[]
}

export type ActiveTab = 'play' | 'stats' | 'explore'
