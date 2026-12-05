import type { CompactQuestion, QuizMeta } from '../types'

let metaPromise: Promise<QuizMeta> | null = null
let questionsPromise: Promise<CompactQuestion[]> | null = null

export function loadMeta(): Promise<QuizMeta> {
  if (!metaPromise) {
    metaPromise = fetch('./data/meta.json').then((res) => {
      if (!res.ok) throw new Error(`Failed to load meta.json (${res.status})`)
      return res.json() as Promise<QuizMeta>
    })
  }
  return metaPromise
}

export function loadQuestions(): Promise<CompactQuestion[]> {
  if (!questionsPromise) {
    questionsPromise = fetch('./data/questions.json').then((res) => {
      if (!res.ok) throw new Error(`Failed to load questions.json (${res.status})`)
      return res.json() as Promise<CompactQuestion[]>
    })
  }
  return questionsPromise
}
