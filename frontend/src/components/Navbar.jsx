import React from 'react'
import { BookmarkCheck, Sparkles } from 'lucide-react'
import SancharamLogo from './SancharamLogo'

export default function Navbar({ currentPage, onNavigate, savedCount = 0, health }) {
  const navItems = [
    { id: 'landing', label: 'Explore' },
    { id: 'planner', label: 'Plan a Trip' },
    { id: 'saved', label: `Saved Journeys${savedCount ? ` (${savedCount})` : ''}` },
  ]

  return (
    <header className="sticky top-0 z-40 border-b border-cream-300/80 bg-cream-50/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        <button
          type="button"
          onClick={() => onNavigate('landing')}
          className="group text-left"
        >
          <SancharamLogo variant="navbar" />
        </button>

        <nav className="hidden items-center gap-1 md:flex">
          {navItems.map((item) => {
            const active = currentPage === item.id
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onNavigate(item.id)}
                className={`rounded-full px-4 py-2 text-sm font-medium transition-colors ${
                  active
                    ? 'bg-forest-800 text-cream-50'
                    : 'text-forest-900/80 hover:bg-cream-200/70 hover:text-forest-950'
                }`}
              >
                {item.label}
              </button>
            )
          })}
        </nav>

        <div className="flex items-center gap-3">
          {health && (
            <span
              title={`LLM Mode: ${health.llm_provider}`}
              className="hidden items-center gap-1.5 rounded-full border border-forest-800/15 bg-forest-50 px-3 py-1 text-xs font-medium text-forest-800 lg:inline-flex"
            >
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              {health.llm_provider === 'demo' ? 'Hybrid AI + Deterministic' : `Live ${health.llm_provider.toUpperCase()}`}
            </span>
          )}
          <button
            type="button"
            onClick={() => onNavigate('saved')}
            className="inline-flex items-center gap-1.5 rounded-full border border-cream-300 bg-cream-100 px-3 py-2 text-xs font-semibold text-forest-900 hover:bg-cream-200 md:hidden"
          >
            <BookmarkCheck className="h-4 w-4" />
            {savedCount}
          </button>
          <button
            type="button"
            onClick={() => onNavigate('planner')}
            className="inline-flex items-center gap-2 rounded-full bg-terracotta-500 px-4 py-2 text-sm font-semibold text-white shadow-sm transition-all hover:bg-terracotta-600"
          >
            <Sparkles className="h-4 w-4" />
            <span>Start Planning</span>
          </button>
        </div>
      </div>
    </header>
  )
}
