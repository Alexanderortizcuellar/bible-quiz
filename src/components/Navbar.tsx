import {
  BookOpen,
  BarChart3,
  Compass,
  Moon,
  Sun,
  Volume2,
  VolumeX,
  Sparkles,
} from 'lucide-react'
import type { ActiveTab } from '../types'

interface NavbarProps {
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
  activeTab,
  onTabChange,
  theme,
  onToggleTheme,
  soundEnabled,
  onToggleSound,
  totalQuestions,
  isPlaying,
}: NavbarProps) {
  const navItems: { id: ActiveTab; label: string; icon: typeof BookOpen }[] = [
    { id: 'play', label: 'Play', icon: Sparkles },
    { id: 'stats', label: 'Progress', icon: BarChart3 },
    { id: 'explore', label: 'Explore', icon: Compass },
  ]

  return (
    <header className="sticky top-0 z-30 border-b border-stone-200/80 bg-[#faf7f2]/85 backdrop-blur-md dark:border-slate-800/80 dark:bg-[#0b0f19]/85">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
        <button
          type="button"
          onClick={() => !isPlaying && onTabChange('play')}
          className="flex items-center gap-3 text-left group"
          title={isPlaying ? 'Finish or exit current quiz first' : 'Back to Home'}
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-amber-500 to-amber-700 text-white shadow-sm shadow-amber-900/20 transition-transform group-hover:scale-105">
            <BookOpen className="h-5 w-5" />
          </div>
          <div>
            <div className="font-display text-lg font-semibold leading-tight tracking-tight text-stone-900 dark:text-stone-100">
              Scripture Quest
            </div>
            <div className="text-[11px] font-medium tracking-wide text-stone-500 dark:text-slate-400">
              {totalQuestions.toLocaleString()} ESV-Verified Questions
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
          <button
            type="button"
            onClick={onToggleSound}
            aria-label={soundEnabled ? 'Mute sound effects' : 'Enable sound effects'}
            title={soundEnabled ? 'Sound On' : 'Sound Off'}
            className="flex h-9 w-9 items-center justify-center rounded-xl border border-stone-200/90 bg-white text-stone-600 transition hover:border-amber-400 hover:text-amber-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-amber-500/60 dark:hover:text-amber-300"
          >
            {soundEnabled ? <Volume2 className="h-4 w-4" /> : <VolumeX className="h-4 w-4" />}
          </button>
          <button
            type="button"
            onClick={onToggleTheme}
            aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            title={theme === 'dark' ? 'Light Mode' : 'Dark Mode'}
            className="flex h-9 w-9 items-center justify-center rounded-xl border border-stone-200/90 bg-white text-stone-600 transition hover:border-amber-400 hover:text-amber-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-amber-500/60 dark:hover:text-amber-300"
          >
            {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {/* Mobile bottom-of-header nav */}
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
