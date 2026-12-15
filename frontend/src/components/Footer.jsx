import React from 'react'
import { Compass } from 'lucide-react'

export default function Footer({ onNavigate }) {
  return (
    <footer className="border-t border-cream-300 bg-forest-950 text-cream-100">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-8 md:grid-cols-3">
          <div>
            <div className="flex items-center gap-2.5">
              <Compass className="h-6 w-6 text-terracotta-400" />
              <span className="font-display text-xl font-bold tracking-wide text-cream-50">
                SANCHARAM
              </span>
            </div>
            <p className="mt-3 max-w-sm text-sm leading-relaxed text-cream-200/80">
              Your Journey, Intelligently Planned. An Intelligent Multi-Agent AI Travel Planning System powered by LangGraph, FAISS RAG, Open-Meteo, and OpenStreetMap.
            </p>
          </div>

          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-terracotta-400">
              Multi-Agent Pipeline
            </h4>
            <ul className="mt-3 space-y-2 text-sm text-cream-200/80">
              <li>1. Travel Requirement Analysis Agent</li>
              <li>2. Destination Research Agent (RAG + Places)</li>
              <li>3. Budget Planning Agent (Deterministic Engine)</li>
              <li>4. Itinerary Planning Agent (Clustered Routes)</li>
              <li>5. Travel Optimization Agent (Max 2 Revisions)</li>
            </ul>
          </div>

          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-terracotta-400">
              Quick Actions & Transparency
            </h4>
            <div className="mt-3 flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => onNavigate('planner')}
                className="rounded-lg bg-forest-800 px-3 py-1.5 text-xs font-medium text-cream-50 hover:bg-forest-700"
              >
                Plan New Trip
              </button>
              <button
                type="button"
                onClick={() => onNavigate('saved')}
                className="rounded-lg border border-forest-700 px-3 py-1.5 text-xs font-medium text-cream-100 hover:bg-forest-900"
              >
                Saved Trips
              </button>
            </div>
            <p className="mt-4 text-xs leading-relaxed text-cream-200/60">
              Note: Cost breakdowns are planning estimates based on regional benchmarks, not live hotel or transport bookings. Live weather via Open-Meteo; maps via OpenStreetMap.
            </p>
          </div>
        </div>

        <div className="mt-10 border-t border-forest-800 pt-6 text-xs text-cream-200/50">
          SANCHARAM • Intelligent Multi-Agent AI Travel Planning System
        </div>
      </div>
    </footer>
  )
}
