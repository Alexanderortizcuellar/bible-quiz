import {
  BookOpen,
  BarChart3,
  Compass,
  Globe,
  Moon,
  Sun,
  Volume2,
  VolumeX,
  Sparkles,
} from 'lucide-react'
import type { ActiveTab, Language } from '../types'
import { STRINGS } from '../lib/i18n'

interface NavbarProps {
  lang: Language
  onLangChange: (lang: Language) => void
  activeTab: ActiveTab
  onTabChange: (tab: ActiveTab) => void
  theme: 'light' | 'dark'
  onToggleTheme: () => void
  soundEnabled: boolean
  onToggleSound: () => void
  totalQuestions: number
  isPlaying: boolean
}

export function Navbar({
  lang,
  onLangChange,
  activeTab,
  onTabChange,
  theme,
  onToggleTheme,
  soundEnabled,
  onToggleSound,
  totalQuestions,
  isPlaying,
}: NavbarProps) {
  const s = STRINGS[lang]
  const navItems: { id: ActiveTab; label: string; icon: typeof BookOpen }[] = [
    { id: 'play', label: s.navPlay, icon: Sparkles },
    { id: 'stats', label: s.navStats, icon: BarChart3 },
    { id: 'explore', label: s.navExplore, icon: Compass },
  ]

  return (
    <header className="sticky top-0 z-30 border-b border-stone-200/80 bg-[#faf7f2]/85 backdrop-blur-md dark:border-slate-800/80 dark:bg-[#0b0f19]/85">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
        <button
          type="button"
          onClick={() => !isPlaying && onTabChange('play')}
          className="group flex items-center gap-3 text-left"
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-amber-500 to-amber-700 text-white shadow-sm shadow-amber-900/20 transition-transform group-hover:scale-105">
            <BookOpen className="h-5 w-5" />
          </div>
          <div>
            <div className="font-display text-lg font-semibold leading-tight tracking-tight text-stone-900 dark:text-stone-100">
              {s.brandTitle}
            </div>
            <div className="text-[11px] font-medium tracking-wide text-stone-500 dark:text-slate-400">
              {s.verifiedSubtitle(totalQuestions)}
            </div>
          </div>
        </button>

        {!isPlaying && (
          <nav className="hidden items-center gap-1 rounded-full border border-stone-200/90 bg-white/80 p-1 shadow-xs sm:flex dark:border-slate-800 dark:bg-slate-900/80">
            {navItems.map((item) => {
              const Icon = item.icon
              const active = activeTab === item.id
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onTabChange(item.id)}
                  className={`flex items-center gap-1.5 rounded-full px-4 py-1.5 text-sm font-semibold transition-all ${
                    active
                      ? 'bg-stone-900 text-amber-50 shadow-xs dark:bg-amber-500 dark:text-slate-950'
                      : 'text-stone-600 hover:text-stone-900 dark:text-slate-300 dark:hover:text-white'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {item.label}
                </button>
              )
            })}
          </nav>
        )}

        <div className="flex items-center gap-2">
          {/* Language switcher (EN | ES) */}
          <div
            className="flex items-center rounded-xl border border-stone-200/90 bg-white p-0.5 text-xs font-bold dark:border-slate-800 dark:bg-slate-900"
            title={lang === 'en' ? 'Switch language' : 'Cambiar idioma'}
          >
            <Globe className="ml-1.5 mr-1 hidden h-3.5 w-3.5 text-stone-400 sm:block" />
            {(['en', 'es'] as const).map((code) => {
              const active = lang === code
              return (
                <button
                  key={code}
                  type="button"
                  disabled={isPlaying && !active}
                  onClick={() => !isPlaying && onLangChange(code)}
                  className={`rounded-lg px-2 py-1 uppercase transition ${
                    active
                      ? 'bg-amber-600 text-white dark:bg-amber-500 dark:text-slate-950'
                      : 'text-stone-500 hover:text-stone-900 disabled:opacity-40 dark:text-slate-400 dark:hover:text-white'
                  }`}
                >
                  {code}
                </button>
              )
            })}
          </div>

          <button
            type="button"
            onClick={onToggleSound}
            aria-label={soundEnabled ? s.soundOn : s.soundOff}
            title={soundEnabled ? s.soundOn : s.soundOff}
            className="flex h-9 w-9 items-center justify-center rounded-xl border border-stone-200/90 bg-white text-stone-600 transition hover:border-amber-400 hover:text-amber-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-amber-500/60 dark:hover:text-amber-300"
          >
            {soundEnabled ? <Volume2 className="h-4 w-4" /> : <VolumeX className="h-4 w-4" />}
          </button>
          <button
            type="button"
            onClick={onToggleTheme}
            aria-label={theme === 'dark' ? s.lightMode : s.darkMode}
            title={theme === 'dark' ? s.lightMode : s.darkMode}
            className="flex h-9 w-9 items-center justify-center rounded-xl border border-stone-200/90 bg-white text-stone-600 transition hover:border-amber-400 hover:text-amber-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-amber-500/60 dark:hover:text-amber-300"
          >
            {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {!isPlaying && (
        <div className="flex border-t border-stone-200/70 px-3 py-1.5 sm:hidden dark:border-slate-800/80">
          {navItems.map((item) => {
            const Icon = item.icon
            const active = activeTab === item.id
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onTabChange(item.id)}
                className={`flex flex-1 items-center justify-center gap-1.5 rounded-lg py-1.5 text-xs font-semibold transition ${
                  active
                    ? 'bg-stone-900 text-amber-50 dark:bg-amber-500 dark:text-slate-950'
                    : 'text-stone-600 dark:text-slate-400'
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {item.label}
              </button>
            )
          })}
        </div>
      )}
    </header>
  )
}
