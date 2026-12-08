import type { CompactQuestion, Language, QuizMeta } from '../types'

let metaPromise: Promise<QuizMeta> | null = null
const questionsCache: Partial<Record<Language, Promise<CompactQuestion[]>>> = {}

export function loadMeta(): Promise<QuizMeta> {
  if (!metaPromise) {
    metaPromise = fetch('./data/meta.json').then((res) => {
      if (!res.ok) throw new Error(`Failed to load meta.json (${res.status})`)
      return res.json() as Promise<QuizMeta>
    })
  }
  return metaPromise
}

export function loadQuestions(lang: Language): Promise<CompactQuestion[]> {
  if (!questionsCache[lang]) {
    const file = lang === 'es' ? './data/questions_es.json' : './data/questions_en.json'
    questionsCache[lang] = fetch(file).then((res) => {
      if (!res.ok) throw new Error(`Failed to load ${file} (${res.status})`)
      return res.json() as Promise<CompactQuestion[]>
    })
  }
  return questionsCache[lang]!
}
