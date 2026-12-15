import React, { useEffect, useState } from 'react'
import {
  ArrowRight,
  Compass,
  Cpu,
  MapPin,
  Route,
  ShieldCheck,
  Sparkles,
  Wallet,
  CalendarRange,
} from 'lucide-react'
import { api } from '../services/api'
import SancharamLogo from '../components/SancharamLogo'

const DESTINATION_GRADIENTS = [
  'from-forest-900 via-forest-800 to-forest-700',
  'from-stone-800 via-forest-900 to-forest-800',
  'from-amber-900/90 via-forest-900 to-forest-800',
  'from-teal-900 via-forest-900 to-forest-950',
]

const AGENTS_SHOWCASE = [
  {
    num: '01',
    name: 'Requirement Analysis Agent',
    role: 'Extracts structured dates, budget, group size & detects preference conflicts.',
    icon: Sparkles,
  },
  {
    num: '02',
    name: 'Destination Research Agent',
    role: 'Combines FAISS RAG travel guides, Geoapify/OSM places & live Open-Meteo weather.',
    icon: MapPin,
  },
  {
    num: '03',
    name: 'Budget Planning Agent',
    role: 'Deterministic INR cost engine identifying expensive tiers & affordable swaps.',
    icon: Wallet,
  },
  {
    num: '04',
    name: 'Itinerary Planning Agent',
    role: 'Clusters attractions by geographic corridor with realistic timings & meal breaks.',
    icon: CalendarRange,
  },
  {
    num: '05',
    name: 'Travel Optimization Agent',
    role: 'Audits feasibility & triggers conditional LangGraph revisions (max 2 cycles).',
    icon: ShieldCheck,
  },
]

export default function LandingPage({ onStartPlanning, onQuickDemo }) {
  const [featured, setFeatured] = useState([])

  useEffect(() => {
    api
      .searchDestinations('')
      .then((res) => setFeatured((res.results || []).slice(0, 6)))
      .catch(() => {})
  }, [])

  return (
    <div>
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-forest-900 text-cream-50">
        <div
          className="absolute inset-0 opacity-20"
          style={{
            backgroundImage:
              'radial-gradient(circle at 20% 20%, #D97736 0%, transparent 45%), radial-gradient(circle at 80% 70%, #2D6A4F 0%, transparent 50%)',
          }}
        />
        <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-4 py-16 sm:px-6 md:py-24 lg:grid-cols-12 lg:px-8">
          <div className="lg:col-span-7">
            <div className="mb-5">
              <SancharamLogo variant="context" />
            </div>

            <div className="inline-flex items-center gap-2 rounded-full border border-cream-200/20 bg-forest-800/80 px-3.5 py-1.5 text-xs font-semibold tracking-wide text-terracotta-400">
              <Cpu className="h-3.5 w-3.5" />
              <span>An Intelligent Multi-Agent AI Travel Planning System</span>
            </div>

            <h1 className="mt-5 font-display text-4xl font-bold leading-tight tracking-tight text-cream-50 sm:text-5xl lg:text-6xl">
              Your Journey, <span className="italic text-terracotta-400">Intelligently</span> Planned.
            </h1>

            <p className="mt-5 max-w-2xl text-base leading-relaxed text-cream-200/90 sm:text-lg">
              SANCHARAM orchestrates five specialized LangGraph AI agents, semantic RAG destination knowledge, deterministic budget optimization, and live weather &amp; OpenStreetMap routing into one cohesive travel plan.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-4">
              <button
                type="button"
                onClick={onStartPlanning}
                className="inline-flex items-center gap-2 rounded-full bg-terracotta-500 px-7 py-3.5 text-sm font-semibold text-white shadow-lg transition-all hover:bg-terracotta-600"
              >
                <span>Start Planning</span>
                <ArrowRight className="h-4 w-4" />
              </button>

              <button
                type="button"
                onClick={onQuickDemo}
                className="inline-flex items-center gap-2 rounded-full border border-cream-200/30 bg-forest-800/70 px-6 py-3.5 text-sm font-semibold text-cream-50 transition-colors hover:bg-forest-800"
              >
                <Compass className="h-4 w-4 text-terracotta-400" />
                <span>Try Munnar ₹10,000 Demo</span>
              </button>
            </div>
          </div>

          {/* Editorial Journey Preview Card */}
          <div className="lg:col-span-5">
            <div className="rounded-3xl border border-cream-200/15 bg-forest-950/70 p-6 shadow-2xl backdrop-blur-md">
              <div className="flex items-center justify-between border-b border-cream-200/10 pb-4">
                <div>
                  <span className="text-[11px] font-semibold uppercase tracking-widest text-terracotta-400">
                    Live Multi-Agent Workflow
                  </span>
                  <h3 className="mt-0.5 font-display text-xl font-semibold text-cream-50">
                    Kochi → Munnar (3 Days)
                  </h3>
                </div>
                <span className="rounded-full bg-emerald-500/20 px-3 py-1 text-xs font-semibold text-emerald-300">
                  ₹9,010 Est.
                </span>
              </div>

              <div className="mt-4 space-y-3 text-xs">
                <div className="flex items-center justify-between rounded-xl bg-forest-800/60 px-3.5 py-2.5">
                  <span className="font-medium text-cream-100">Day 1 • Central &amp; South Hills</span>
                  <span className="text-cream-200/70">Tea Museum, Pothamedu</span>
                </div>
                <div className="flex items-center justify-between rounded-xl bg-forest-800/60 px-3.5 py-2.5">
                  <span className="font-medium text-cream-100">Day 2 • East Valley Corridor</span>
                  <span className="text-cream-200/70">Mattupetty → Top Station</span>
                </div>
                <div className="flex items-center justify-between rounded-xl bg-forest-800/60 px-3.5 py-2.5">
                  <span className="font-medium text-cream-100">Day 3 • North Wildlife Sanctuary</span>
                  <span className="text-cream-200/70">Eravikulam National Park</span>
                </div>
              </div>

              <div className="mt-5 flex items-center justify-between rounded-xl border border-terracotta-400/25 bg-terracotta-500/10 px-4 py-3 text-xs text-cream-100">
                <span>Dynamic Budget Drop (₹10k → ₹7k)</span>
                <span className="font-semibold text-terracotta-400">Essentials Preserved ✓</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="max-w-2xl">
          <span className="text-xs font-bold uppercase tracking-widest text-terracotta-600">
            How It Works
          </span>
          <h2 className="mt-2 font-display text-3xl font-bold text-forest-950">
            From natural request to verified route in seconds
          </h2>
        </div>

        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {[
            {
              step: '1',
              title: 'Describe Your Journey',
              desc: 'Enter dates, origin, budget, and interests—or simply type a sentence like "3-day trip to Munnar from Kochi for 2 under ₹10,000".',
              icon: Sparkles,
            },
            {
              step: '2',
              title: 'Agents Collaborate via LangGraph',
              desc: 'Five specialized agents share state: researching attractions with RAG, calculating deterministic costs, clustering daily routes, and auditing feasibility.',
              icon: Route,
            },
            {
              step: '3',
              title: 'Explore Map & Refine Live',
              desc: 'Inspect day-colored OpenStreetMap routes, Open-Meteo weather, and drop your budget or swap stops anytime to trigger smart re-optimization.',
              icon: Compass,
            },
          ].map((item) => {
            const Icon = item.icon
            return (
              <div
                key={item.step}
                className="rounded-2xl border border-cream-300 bg-cream-50 p-6 shadow-card transition-transform hover:-translate-y-0.5"
              >
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-forest-800 text-cream-50">
                  <Icon className="h-5 w-5 text-terracotta-400" />
                </div>
                <h3 className="mt-4 font-display text-xl font-bold text-forest-950">
                  {item.step}. {item.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-forest-800/80">{item.desc}</p>
              </div>
            )
          })}
        </div>
      </section>

      {/* Multi-Agent Architecture */}
      <section className="border-y border-cream-300 bg-cream-200/40 py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="max-w-2xl">
            <span className="text-xs font-bold uppercase tracking-widest text-terracotta-600">
              LangGraph Orchestration
            </span>
            <h2 className="mt-2 font-display text-3xl font-bold text-forest-950">
              Five specialized agents sharing one structured workflow
            </h2>
            <p className="mt-2 text-sm text-forest-800/80">
              Unlike single-prompt wrappers, Sancharam passes structured state across dedicated Python agents with conditional revision loops capped at 2 cycles.
            </p>
          </div>

          <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {AGENTS_SHOWCASE.map((agent) => {
              const Icon = agent.icon
              return (
                <div
                  key={agent.num}
                  className="flex flex-col justify-between rounded-2xl border border-cream-300 bg-cream-50 p-5 shadow-sm"
                >
                  <div>
                    <div className="flex items-center justify-between">
                      <span className="font-display text-lg font-bold text-terracotta-600">
                        {agent.num}
                      </span>
                      <Icon className="h-4 w-4 text-forest-700" />
                    </div>
                    <h3 className="mt-3 text-sm font-bold text-forest-950">{agent.name}</h3>
                    <p className="mt-2 text-xs leading-relaxed text-forest-800/80">{agent.role}</p>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </section>

      {/* Featured Destinations */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <span className="text-xs font-bold uppercase tracking-widest text-terracotta-600">
              Curated &amp; RAG-Indexed Destinations
            </span>
            <h2 className="mt-2 font-display text-3xl font-bold text-forest-950">
              Popular journeys across India
            </h2>
          </div>
          <button
            type="button"
            onClick={onStartPlanning}
            className="text-sm font-semibold text-forest-800 underline decoration-terracotta-500 underline-offset-4 hover:text-terracotta-600"
          >
            Plan any custom destination →
          </button>
        </div>

        <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {featured.map((dest, idx) => (
            <div
              key={dest.name}
              className="group overflow-hidden rounded-2xl border border-cream-300 bg-cream-50 shadow-card transition-all hover:-translate-y-0.5"
            >
              <div
                className={`bg-gradient-to-br ${
                  DESTINATION_GRADIENTS[idx % DESTINATION_GRADIENTS.length]
                } p-6 text-cream-50`}
              >
                <span className="text-[11px] font-semibold uppercase tracking-wider text-terracotta-400">
                  {dest.region}
                </span>
                <h3 className="mt-1 font-display text-2xl font-bold">{dest.name}</h3>
                {dest.best_season && (
                  <p className="mt-1 text-xs text-cream-200/80">Best: {dest.best_season}</p>
                )}
              </div>
              <div className="p-5">
                <p className="text-sm leading-relaxed text-forest-800/85">{dest.summary}</p>
                <div className="mt-4 flex flex-wrap gap-1.5">
                  {(dest.categories || []).slice(0, 4).map((c) => (
                    <span
                      key={c}
                      className="rounded-full bg-cream-200/80 px-2.5 py-0.5 text-[11px] font-semibold capitalize text-forest-900"
                    >
                      {c}
                    </span>
                  ))}
                </div>
                <button
                  type="button"
                  onClick={() => onStartPlanning(dest.name)}
                  className="mt-5 inline-flex items-center gap-1.5 text-xs font-bold text-forest-800 hover:text-terracotta-600"
                >
                  <span>Plan trip to {dest.name}</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
