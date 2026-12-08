import type { BookMeta, CategoryMeta, Language, QuestionFilter, SessionConfig } from '../types'

export const STRINGS = {
  en: {
    brandTitle: 'Scripture Quest',
    pageTitle: 'Scripture Quest — Bible Quiz Studio',
    verifiedSubtitle: (n: number) => `${n.toLocaleString()} ESV-Verified Questions`,
    bibleVersion: 'ESV',
    navPlay: 'Play',
    navStats: 'Progress',
    navExplore: 'Explore',
    soundOn: 'Sound On',
    soundOff: 'Sound Off',
    lightMode: 'Light Mode',
    darkMode: 'Dark Mode',

    heroBadge: 'All 66 Books · Scripture-Verified Bank',
    heroTitle: 'Test your knowledge of Scripture',
    heroDesc:
      'Choose a timed sprint, test your endurance in survival mode, or study specific books with instant ESV verse references.',
    accuracy: 'Accuracy',
    bestStreak: 'Best Streak',
    selected: 'Selected',
    bestScore: (score: number, correct: number) =>
      `Best: ${score.toLocaleString()} pts (${correct} correct)`,

    timedTitle: 'Timed Blitz',
    timedSub: 'Race the clock for 2 or 4 minutes. Chain streaks for bonus points.',
    survivalTitle: 'Survival Mode',
    survivalSub: 'Answer as many as you can. Make 2 or 3 mistakes and the run ends.',
    practiceTitle: 'Practice & Study',
    practiceSub: 'Untimed Scripture exploration with full ESV verse context after every question.',

    durationLabel: 'Duration:',
    autoAdvanceLabel: 'Auto-advance after 1.3s (faster pace)',
    allowedMistakesLabel: 'Allowed Mistakes:',
    sessionLengthLabel: 'Session Length:',
    endless: 'Endless',
    livesLabel: (n: number) => (n === 1 ? '1 Life (Sudden Death)' : `${n} Lives`),
    qsShort: (n: number) => `${n} Qs`,
    minShort: (n: number) => `${n} min`,

    scopeTitle: 'Scripture Scope & Formats',
    activeScope: 'Active scope:',
    scopeAll: 'Whole Bible',
    scopeOld: 'Old Testament',
    scopeNew: 'New Testament',
    scopeCategory: 'By Category',
    scopeBooks: 'By Book (66)',
    selectCategoriesHint: 'Select one or more Bible sections (leave empty for all):',
    clearSelection: 'Clear selection',
    clearSelectedCount: (n: number) => `Clear ${n} selected`,
    filterBooksPlaceholder: 'Filter books (e.g. Genesis, Acts)...',
    otLabel: 'Old Testament (39)',
    ntLabel: 'New Testament (27)',
    formatsLabel: 'Formats:',
    singleChoice: 'Single Choice',
    multiSelect: 'Multi-Select',
    trueFalse: 'True / False',
    preferUnseen: 'Prioritize unseen questions',

    loadingQuestions: (n: number) => `Loading ${n.toLocaleString()} verified questions...`,
    noMatchingQuestions: 'No questions match the selected filters — enable at least one format.',
    questionsReady: 'questions ready',
    unseen: 'unseen',
    bestInline: (pts: number) => `Best: ${pts.toLocaleString()} pts`,
    startSession: 'Start Session',
    loading: 'Loading...',

    // Quiz Arena
    score: 'Score',
    finish: 'Finish',
    exitSession: 'Exit session',
    generalBible: 'General Bible',
    selectAllApply: (n: number) => `Select all that apply (${n})`,
    skip: 'Skip',
    correctBadge: 'Correct',
    selectedCountHint: (n: number) => `${n} selected · press Enter to submit`,
    submitAnswer: 'Submit Answer',
    correctFeedback: 'Correct!',
    wrongFeedback: 'Not quite',
    pts: 'pts',
    pauseAutoAdvance: 'Pause auto-advance to read verse',
    pressEnterHint: 'Press Enter or Space to continue',
    viewResults: 'View Results',
    nextQuestion: 'Next Question',
    qShort: 'Q',
    timesUp: "Time's up!",
    outOfLives: 'Out of lives!',
    practiceComplete: 'Practice complete!',
    practiceEnded: 'Practice session ended',

    // Summary
    newPersonalBest: 'New Personal Best!',
    summaryAnswered: (correct: number, total: number, mins: number, secs: number) =>
      `You answered ${correct} of ${total} questions correctly in ${mins}m ${secs}s.`,
    playAgain: 'Play Again',
    changeSetup: 'Change Setup',
    pace: 'Pace',
    qPerMin: 'q/min',
    sessionReviewTitle: 'Session Scripture Review',
    missedFilter: (n: number) => `Missed (${n})`,
    allFilter: (n: number) => `All (${n})`,
    flawlessRun: 'Flawless run — zero mistakes!',
    yourAnswer: 'Your answer:',
    correctAnswer: 'Correct answer:',

    // Stats
    progressTitle: 'Your Scripture Progress',
    progressSub: 'Personal records, 66-book mastery, and recent sessions saved locally in your browser.',
    resetSeenPool: 'Reset Seen Pool',
    resetStats: 'Reset Stats',
    sure: 'Sure?',
    yesWipe: 'Yes, wipe',
    cancel: 'Cancel',
    totalAnswered: 'Total Answered',
    correctLower: 'correct',
    overallAccuracy: 'Overall Accuracy',
    acrossSessions: (n: number) => `Across ${n} recorded sessions`,
    longestStreak: 'Longest Streak',
    consecutiveRight: 'Consecutive right answers',
    bankCoverage: 'Bank Coverage',
    seenOf: (seen: number, total: number) => `${seen.toLocaleString()} / ${total.toLocaleString()} seen`,
    personalBestsTitle: 'Personal Bests',
    notPlayed: 'Not played',
    masteryTitle: '66-Book Mastery Map',
    masterySub: 'Click any book to start a targeted practice session for it.',
    legendUnplayed: 'Unplayed',
    legendLearning: 'Learning',
    legendMastered: '80%+ Accuracy',
    recentSessionsTitle: 'Recent Sessions',
    noSessionsYet: 'No completed sessions yet. Play a Timed Blitz or Survival run to record your history!',
    colMode: 'Mode',
    colScope: 'Scope',
    colScore: 'Score',
    colAccuracy: 'Accuracy',
    colStreak: 'Streak',
    colDate: 'Date',
    presetTimed2: 'Timed 2m',
    presetTimed4: 'Timed 4m',
    presetTimed5: 'Timed 5m',
    presetSurv3: 'Survival (3 Lives)',
    presetSurv2: 'Survival (2 Lives)',
    presetSurv1: 'Sudden Death',

    // Explore
    exploreTitle: 'Explore the Question Bank',
    exploreSub: (n: number) =>
      `Search across all ${n.toLocaleString()} Scripture-verified questions by keyword, book, or verse reference.`,
    explorePlaceholder: 'Search questions, answers, or references (e.g. Joshua 8, Naaman, parable)...',
    allBooksGeneral: 'All 66 Books + General',
    generalTrivia: 'General Bible Trivia',
    allFormats: 'All Formats',
    hideAnswers: 'Hide Answers (Study)',
    showAllAnswers: 'Show All Answers',
    loadingBank: 'Loading question bank...',
    showingRange: (start: number, end: number, total: number) =>
      `Showing ${start}–${end} of ${total.toLocaleString()} matches`,
    prev: 'Prev',
    next: 'Next',
    pageOf: (p: number, total: number) => `Page ${p} / ${total}`,
    multiBadge: 'Multi',
    hideAnswerVerse: 'Hide Answer & Verse',
    revealAnswerVerse: 'Reveal Answer & ESV Verse',

    openingApp: 'Opening Scripture Quest...',
    loadErrorTitle: 'Unable to load Bible question bank',
    footerText: (n: number) =>
      `Scripture Quest · ${n.toLocaleString()} ESV-verified questions across all 66 books · Static GitHub Pages ready`,
  },

  es: {
    brandTitle: 'Scripture Quest',
    pageTitle: 'Scripture Quest — Trivia Bíblica',
    verifiedSubtitle: (n: number) => `${n.toLocaleString()} Preguntas Verificadas (RVR1960)`,
    bibleVersion: 'RVR1960',
    navPlay: 'Jugar',
    navStats: 'Progreso',
    navExplore: 'Explorar',
    soundOn: 'Sonido activado',
    soundOff: 'Sonido silenciado',
    lightMode: 'Modo claro',
    darkMode: 'Modo oscuro',

    heroBadge: 'Los 66 Libros · Banco Bíblico Verificado',
    heroTitle: 'Pon a prueba tu conocimiento bíblico',
    heroDesc:
      'Elige una sesión contrarreloj, prueba tu resistencia en modo supervivencia o estudia libros específicos con citas de la Reina-Valera 1960.',
    accuracy: 'Precisión',
    bestStreak: 'Mejor Racha',
    selected: 'Seleccionado',
    bestScore: (score: number, correct: number) =>
      `Récord: ${score.toLocaleString()} pts (${correct} correctas)`,

    timedTitle: 'Contrarreloj',
    timedSub: 'Compite contra el reloj por 2 o 4 minutos. Encadena rachas para ganar puntos extra.',
    survivalTitle: 'Supervivencia',
    survivalSub: 'Responde tantas como puedas. Si cometes 2 o 3 errores, termina la partida.',
    practiceTitle: 'Práctica y Estudio',
    practiceSub: 'Estudio sin límite de tiempo con el versículo completo de la RVR1960 tras cada pregunta.',

    durationLabel: 'Duración:',
    autoAdvanceLabel: 'Avanzar automáticamente tras 1.3s (ritmo rápido)',
    allowedMistakesLabel: 'Vidas / Errores permitidos:',
    sessionLengthLabel: 'Cantidad de preguntas:',
    endless: 'Sin límite',
    livesLabel: (n: number) => (n === 1 ? '1 Vida (Muerte Súbita)' : `${n} Vidas`),
    qsShort: (n: number) => `${n} Preg.`,
    minShort: (n: number) => `${n} min`,

    scopeTitle: 'Alcance Bíblico y Formatos',
    activeScope: 'Alcance activo:',
    scopeAll: 'Toda la Biblia',
    scopeOld: 'Antiguo Testamento',
    scopeNew: 'Nuevo Testamento',
    scopeCategory: 'Por Sección',
    scopeBooks: 'Por Libro (66)',
    selectCategoriesHint: 'Selecciona una o más secciones de la Biblia (vacío = todas):',
    clearSelection: 'Limpiar selección',
    clearSelectedCount: (n: number) => `Limpiar (${n})`,
    filterBooksPlaceholder: 'Buscar libro (ej. Génesis, Hechos)...',
    otLabel: 'Antiguo Testamento (39)',
    ntLabel: 'Nuevo Testamento (27)',
    formatsLabel: 'Formatos:',
    singleChoice: 'Opción Única',
    multiSelect: 'Selección Múltiple',
    trueFalse: 'Verdadero / Falso',
    preferUnseen: 'Priorizar preguntas no vistas',

    loadingQuestions: (n: number) => `Cargando ${n.toLocaleString()} preguntas verificadas...`,
    noMatchingQuestions: 'Ninguna pregunta coincide con los filtros — activa al menos un formato.',
    questionsReady: 'preguntas listas',
    unseen: 'sin ver',
    bestInline: (pts: number) => `Récord: ${pts.toLocaleString()} pts`,
    startSession: 'Iniciar Sesión',
    loading: 'Cargando...',

    // Quiz Arena
    score: 'Puntos',
    finish: 'Terminar',
    exitSession: 'Salir de la sesión',
    generalBible: 'Biblia General',
    selectAllApply: (n: number) => `Selecciona todas las correctas (${n})`,
    skip: 'Saltar',
    correctBadge: 'Correcta',
    selectedCountHint: (n: number) => `${n} seleccionadas · pulsa Enter para enviar`,
    submitAnswer: 'Enviar Respuesta',
    correctFeedback: '¡Correcto!',
    wrongFeedback: 'Incorrecto',
    pts: 'pts',
    pauseAutoAdvance: 'Pausar avance automático para leer el versículo',
    pressEnterHint: 'Pulsa Enter o Espacio para continuar',
    viewResults: 'Ver Resultados',
    nextQuestion: 'Siguiente Pregunta',
    qShort: 'P',
    timesUp: '¡Se acabó el tiempo!',
    outOfLives: '¡Sin vidas!',
    practiceComplete: '¡Práctica completada!',
    practiceEnded: 'Sesión de práctica finalizada',

    // Summary
    newPersonalBest: '¡Nuevo Récord Personal!',
    summaryAnswered: (correct: number, total: number, mins: number, secs: number) =>
      `Respondiste correctamente ${correct} de ${total} preguntas en ${mins}m ${secs}s.`,
    playAgain: 'Jugar de Nuevo',
    changeSetup: 'Cambiar Ajustes',
    pace: 'Ritmo',
    qPerMin: 'p/min',
    sessionReviewTitle: 'Repaso Bíblico de la Sesión',
    missedFilter: (n: number) => `Falladas (${n})`,
    allFilter: (n: number) => `Todas (${n})`,
    flawlessRun: '¡Partida perfecta — cero errores!',
    yourAnswer: 'Tu respuesta:',
    correctAnswer: 'Respuesta correcta:',

    // Stats
    progressTitle: 'Tu Progreso Bíblico',
    progressSub: 'Récords personales, dominio de los 66 libros e historial guardado en tu navegador.',
    resetSeenPool: 'Reiniciar vistas',
    resetStats: 'Borrar estadísticas',
    sure: '¿Seguro?',
    yesWipe: 'Sí, borrar',
    cancel: 'Cancelar',
    totalAnswered: 'Total Respondidas',
    correctLower: 'correctas',
    overallAccuracy: 'Precisión General',
    acrossSessions: (n: number) => `En ${n} sesiones registradas`,
    longestStreak: 'Racha Más Larga',
    consecutiveRight: 'Respuestas seguidas correctas',
    bankCoverage: 'Cobertura del Banco',
    seenOf: (seen: number, total: number) => `${seen.toLocaleString()} / ${total.toLocaleString()} vistas`,
    personalBestsTitle: 'Récords Personales',
    notPlayed: 'Sin jugar',
    masteryTitle: 'Mapa de Dominio (66 Libros)',
    masterySub: 'Haz clic en cualquier libro para practicar preguntas de ese libro.',
    legendUnplayed: 'Sin jugar',
    legendLearning: 'Aprendiendo',
    legendMastered: '80%+ Precisión',
    recentSessionsTitle: 'Sesiones Recientes',
    noSessionsYet: 'Aún no hay sesiones completadas. ¡Juega una partida Contrarreloj o Supervivencia!',
    colMode: 'Modo',
    colScope: 'Alcance',
    colScore: 'Puntos',
    colAccuracy: 'Precisión',
    colStreak: 'Racha',
    colDate: 'Fecha',
    presetTimed2: 'Contrarreloj 2m',
    presetTimed4: 'Contrarreloj 4m',
    presetTimed5: 'Contrarreloj 5m',
    presetSurv3: 'Supervivencia (3 vidas)',
    presetSurv2: 'Supervivencia (2 vidas)',
    presetSurv1: 'Muerte Súbita',

    // Explore
    exploreTitle: 'Explorar el Banco de Preguntas',
    exploreSub: (n: number) =>
      `Busca entre las ${n.toLocaleString()} preguntas verificadas por palabra clave, libro o cita bíblica.`,
    explorePlaceholder: 'Buscar preguntas, respuestas o citas (ej. Josué 8, Naamán, parábola)...',
    allBooksGeneral: 'Los 66 Libros + General',
    generalTrivia: 'Trivia Bíblica General',
    allFormats: 'Todos los formatos',
    hideAnswers: 'Ocultar respuestas (Estudio)',
    showAllAnswers: 'Mostrar respuestas',
    loadingBank: 'Cargando banco de preguntas...',
    showingRange: (start: number, end: number, total: number) =>
      `Mostrando ${start}–${end} de ${total.toLocaleString()} resultados`,
    prev: 'Anterior',
    next: 'Siguiente',
    pageOf: (p: number, total: number) => `Página ${p} / ${total}`,
    multiBadge: 'Múltiple',
    hideAnswerVerse: 'Ocultar respuesta y versículo',
    revealAnswerVerse: 'Revelar respuesta y versículo RVR1960',

    openingApp: 'Abriendo Scripture Quest...',
    loadErrorTitle: 'No se pudo cargar el banco de preguntas',
    footerText: (n: number) =>
      `Scripture Quest · ${n.toLocaleString()} preguntas verificadas (RVR1960) en los 66 libros · Listo para GitHub Pages`,
  },
} as const

export function getBookName(book: BookMeta, lang: Language): string {
  return lang === 'es' ? book.nameEs : book.name
}

export function getBookShort(book: BookMeta, lang: Language): string {
  return lang === 'es' ? book.shortEs : book.short
}

export function getCategoryName(cat: CategoryMeta, lang: Language): string {
  return lang === 'es' ? cat.nameEs : cat.name
}

export function getModeLabelI18n(config: SessionConfig, lang: Language): string {
  if (lang === 'es') {
    if (config.mode === 'timed') {
      const mins = config.durationSec / 60
      return Number.isInteger(mins) ? `Contrarreloj ${mins}m` : `Contrarreloj ${config.durationSec}s`
    }
    if (config.mode === 'survival') {
      return config.maxMistakes === 1
        ? 'Muerte Súbita (1 vida)'
        : `Supervivencia (${config.maxMistakes} vidas)`
    }
    return config.practiceCount === 0
      ? 'Práctica (Sin límite)'
      : `Práctica (${config.practiceCount} preg.)`
  }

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

export function getScopeLabelI18n(
  filter: QuestionFilter,
  bookMap: Map<number, BookMeta>,
  categories: CategoryMeta[],
  lang: Language
): string {
  const s = STRINGS[lang]
  if (filter.scope === 'all') return s.scopeAll
  if (filter.scope === 'old') return s.scopeOld
  if (filter.scope === 'new') return s.scopeNew
  if (filter.scope === 'category') {
    if (filter.categories.length === 0) return s.scopeAll
    if (filter.categories.length === 1) {
      const found = categories.find((c) => c.name === filter.categories[0])
      return found ? getCategoryName(found, lang) : filter.categories[0]
    }
    return lang === 'es'
      ? `${filter.categories.length} Secciones`
      : `${filter.categories.length} Categories`
  }
  if (filter.scope === 'books') {
    if (filter.bookIds.length === 0) return s.scopeAll
    if (filter.bookIds.length === 1) {
      const b = bookMap.get(filter.bookIds[0])
      return b ? getBookName(b, lang) : lang === 'es' ? '1 Libro' : '1 Book'
    }
    if (filter.bookIds.length <= 2) {
      return filter.bookIds
        .map((id) => {
          const b = bookMap.get(id)
          return b ? getBookShort(b, lang) : ''
        })
        .join(', ')
    }
    return lang === 'es'
      ? `${filter.bookIds.length} Libros`
      : `${filter.bookIds.length} Books`
  }
  return s.scopeAll
}
