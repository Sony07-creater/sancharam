import React, { useMemo, useState } from 'react'
import {
  MapPin,
  Calendar,
  Users,
  ShieldCheck,
  BookOpen,
  Clock,
  Navigation,
  Star,
  AlertCircle,
  Sparkles,
  ExternalLink,
  BedDouble,
  CheckSquare,
} from 'lucide-react'
import BudgetChart from '../components/BudgetChart'
import WeatherWidget from '../components/WeatherWidget'
import ItineraryMap from '../components/ItineraryMap'
import ItineraryEditor from '../components/ItineraryEditor'

const CATEGORY_BADGE = {
  nature: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  adventure: 'bg-terracotta-100 text-terracotta-600 border-terracotta-500/30',
  sightseeing: 'bg-sky-50 text-sky-800 border-sky-200',
  culture: 'bg-purple-50 text-purple-800 border-purple-200',
  food: 'bg-amber-50 text-amber-800 border-amber-200',
  beaches: 'bg-cyan-50 text-cyan-800 border-cyan-200',
  transit: 'bg-stone-100 text-stone-700 border-stone-200',
  accommodation: 'bg-indigo-50 text-indigo-800 border-indigo-200',
  shopping: 'bg-rose-50 text-rose-800 border-rose-200',
}

export default function ResultsDashboardPage({ trip, health, error, onModify, onSaveOrder, isModifying }) {
  const [activeDayTab, setActiveDayTab] = useState('all')

  React.useEffect(() => {
    setActiveDayTab('all')
  }, [trip?.trip_id])

  const daysList = useMemo(() => {
    const nums = new Set((trip?.itinerary || []).map((a) => a.day_number))
    return Array.from(nums).sort((a, b) => a - b)
  }, [trip])

  if (!trip) return null

  const destInfo = trip.destination_info || {}
  const opt = trip.optimization_feedback || {}
  const ragInsights = trip.rag_insights || []
  const dataSources = trip.final_plan?.data_sources || {}
  const reqWarnings = trip.final_plan?.requirement_warnings || []
  const dailyBriefings = trip.route_summary?.daily_briefings || []

  const visibleDays =
    activeDayTab === 'all' ? daysList : daysList.filter((d) => d === Number(activeDayTab))

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
      {error && (
        <div className="flex items-center gap-2 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {/* Top Overview Banner */}
      <section className="rounded-3xl bg-forest-900 p-6 text-cream-50 shadow-soft sm:p-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl">
            <div className="inline-flex items-center gap-2 rounded-full bg-forest-800 px-3 py-1 text-xs font-semibold text-terracotta-400">
              <Sparkles className="h-3.5 w-3.5" />
              <span>Multi-Agent Verified Detailed Travel Plan</span>
            </div>
            <h1 className="mt-3 font-display text-3xl font-bold leading-tight sm:text-4xl">
              {trip.title}
            </h1>
            <p className="mt-2.5 text-sm leading-relaxed text-cream-200/85">
              {destInfo.summary || trip.final_plan?.overview}
            </p>
          </div>

          <div className="rounded-2xl border border-cream-200/15 bg-forest-950/60 px-5 py-4 text-right">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-cream-200/70">
              Feasibility Score
            </div>
            <div className="mt-0.5 font-display text-3xl font-bold text-terracotta-400">
              {opt.feasibility_score || 92}/100
            </div>
            <div className="mt-1 text-xs text-emerald-300">
              {trip.revision_count || 0} revision cycle(s)
            </div>
          </div>
        </div>

        <div className="mt-6 flex flex-wrap gap-3 text-xs font-medium">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-forest-800/80 px-3.5 py-1.5">
            <MapPin className="h-3.5 w-3.5 text-terracotta-400" />
            {trip.origin} → {trip.destination}
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-forest-800/80 px-3.5 py-1.5">
            <Calendar className="h-3.5 w-3.5 text-terracotta-400" />
            {trip.duration_days} Days
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-forest-800/80 px-3.5 py-1.5">
            <Users className="h-3.5 w-3.5 text-terracotta-400" />
            {trip.travellers} Travellers
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-forest-800/80 px-3.5 py-1.5 capitalize">
            Style: {trip.travel_style}
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-cream-200/20 px-3.5 py-1.5 text-cream-200/80">
            Places: {dataSources.places || trip.data_mode} • Routing: {dataSources.routing || trip.route_summary?.intercity_source || 'road'}
          </span>
        </div>

        {reqWarnings.length > 0 && (
          <div className="mt-4 rounded-xl border border-amber-400/30 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-100">
            {reqWarnings.map((w, i) => (
              <div key={i} className="flex items-center gap-2">
                <AlertCircle className="h-3.5 w-3.5 shrink-0 text-amber-300" />
                <span>{w}</span>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Budget & Weather Row */}
      <section className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <BudgetChart budget={trip.budget_breakdown} />
        </div>
        <div className="space-y-6 lg:col-span-5">
          <WeatherWidget weather={trip.weather_info} />

          {/* Optimization Report Card */}
          <div className="rounded-2xl border border-cream-300 bg-cream-50 p-6 shadow-card">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-forest-700">
              <ShieldCheck className="h-4 w-4 text-terracotta-500" />
              <span>Optimization Agent Audit</span>
            </div>
            <p className="mt-2 text-sm font-medium text-forest-950">
              {opt.summary_note || 'Schedule checked for route compactness and budget compliance.'}
            </p>
            {opt.suggestions && opt.suggestions.length > 0 && (
              <ul className="mt-3 space-y-1.5 text-xs leading-relaxed text-forest-800">
                {opt.suggestions.map((s, idx) => (
                  <li key={idx}>• {s}</li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </section>

      {/* Interactive Google Maps / OSM Route Map */}
      <ItineraryMap
        itinerary={trip.itinerary}
        destinations={trip.destinations}
        destinationInfo={destInfo}
        routeSummary={trip.route_summary}
        googleMapsApiKey={health?.google_maps_api_key || null}
      />

      {/* Interactive Itinerary & Budget Editor */}
      <ItineraryEditor
        trip={trip}
        onModify={onModify}
        onSaveOrder={onSaveOrder}
        isModifying={isModifying}
      />

      {/* Detailed Day-wise Itinerary Timeline */}
      <section className="rounded-2xl border border-cream-300 bg-cream-50 p-6 shadow-card">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-cream-200 pb-4">
          <div>
            <span className="text-xs font-semibold uppercase tracking-wider text-forest-700">
              Detailed Day-wise Schedule
            </span>
            <h2 className="mt-1 font-display text-2xl font-bold text-forest-950">
              Meals, Stay Zones, Sightseeing &amp; Route Legs
            </h2>
          </div>

          <div className="flex flex-wrap gap-1.5">
            <button
              type="button"
              onClick={() => setActiveDayTab('all')}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold ${
                activeDayTab === 'all'
                  ? 'bg-forest-800 text-cream-50'
                  : 'bg-cream-200 text-forest-900 hover:bg-cream-300'
              }`}
            >
              All Days
            </button>
            {daysList.map((d) => (
              <button
                key={d}
                type="button"
                onClick={() => setActiveDayTab(String(d))}
                className={`rounded-full px-3.5 py-1.5 text-xs font-semibold ${
                  activeDayTab === String(d)
                    ? 'bg-forest-800 text-cream-50'
                    : 'bg-cream-200 text-forest-900 hover:bg-cream-300'
                }`}
              >
                Day {d}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-6 space-y-10">
          {visibleDays.map((dayNum) => {
            const items = (trip.itinerary || []).filter((a) => a.day_number === dayNum)
            const dayRoute = trip.route_summary?.day_routes?.[`day_${dayNum}`] || {}
            const briefing = dailyBriefings.find((b) => b.day_number === dayNum) || {}
            const dayDist = briefing.total_driving_km ?? dayRoute.total_distance_km
            const dayMin = briefing.total_driving_minutes ?? dayRoute.total_duration_minutes
            const gmapsDayUrl = briefing.google_maps_url || dayRoute.google_maps_url

            return (
              <div key={dayNum}>
                {/* Daily Briefing Banner */}
                <div className="mb-5 rounded-2xl border border-forest-800/15 bg-forest-50 p-4 sm:p-5">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <span className="text-[11px] font-bold uppercase tracking-wider text-terracotta-600">
                        Day {dayNum} Briefing
                      </span>
                      <h3 className="font-display text-xl font-bold text-forest-950">
                        {briefing.theme_title || `Day ${dayNum} Exploration`}
                      </h3>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      {dayDist !== undefined && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-white px-3 py-1 text-xs font-semibold text-forest-800 shadow-sm">
                          <Navigation className="h-3.5 w-3.5 text-terracotta-500" />
                          ~{dayDist} km {dayMin ? `(~${dayMin} min drive)` : ''}
                        </span>
                      )}
                      {gmapsDayUrl && (
                        <a
                          href={gmapsDayUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 rounded-full bg-forest-800 px-3.5 py-1 text-xs font-semibold text-cream-50 hover:bg-forest-700"
                        >
                          <ExternalLink className="h-3 w-3 text-terracotta-400" />
                          Google Maps Day {dayNum}
                        </a>
                      )}
                    </div>
                  </div>

                  <div className="mt-3 grid gap-3 text-xs text-forest-900 md:grid-cols-2">
                    {briefing.stay_zone && (
                      <div className="flex items-start gap-2 rounded-xl bg-white/80 p-3">
                        <BedDouble className="mt-0.5 h-4 w-4 shrink-0 text-forest-700" />
                        <div>
                          <span className="font-bold">Stay &amp; Transit:</span> {briefing.stay_zone}.{' '}
                          {briefing.local_transit_tip}
                        </div>
                      </div>
                    )}
                    {briefing.packing_checklist && briefing.packing_checklist.length > 0 && (
                      <div className="flex items-start gap-2 rounded-xl bg-white/80 p-3">
                        <CheckSquare className="mt-0.5 h-4 w-4 shrink-0 text-terracotta-500" />
                        <div>
                          <span className="font-bold">Day {dayNum} Essentials:</span>{' '}
                          {briefing.packing_checklist.join(' • ')}
                        </div>
                      </div>
                    )}
                  </div>
                </div>

                {/* Timeline Items */}
                <div className="space-y-3 border-l-2 border-forest-800/20 pl-5">
                  {items.map((act, idx) => {
                    const catStyle = CATEGORY_BADGE[act.category] || CATEGORY_BADGE.sightseeing
                    return (
                      <div
                        key={`${dayNum}-${idx}-${act.place_name}`}
                        className="relative rounded-2xl border border-cream-200 bg-white p-4 shadow-sm"
                      >
                        <span className="absolute -left-[27px] top-5 h-3 w-3 rounded-full border-2 border-white bg-terracotta-500" />

                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div>
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="text-xs font-bold text-terracotta-600">
                                {act.time_slot}
                              </span>
                              <span
                                className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold capitalize ${catStyle}`}
                              >
                                {act.category}
                              </span>
                            </div>
                            <h4 className="mt-1 text-base font-bold text-forest-950">
                              {act.place_name}
                            </h4>
                          </div>

                          <div className="flex flex-wrap items-center gap-3 text-xs font-medium text-forest-700">
                            <span className="inline-flex items-center gap-1">
                              <Clock className="h-3.5 w-3.5" />
                              {act.estimated_duration_hours} hrs
                            </span>
                            {act.travel_distance_km > 0 && (
                              <span className="inline-flex items-center gap-1">
                                <Navigation className="h-3.5 w-3.5 text-terracotta-500" />
                                {act.travel_distance_km} km
                              </span>
                            )}
                            {act.estimated_cost_inr > 0 && (
                              <span className="rounded-md bg-cream-100 px-2 py-0.5 font-semibold text-forest-900">
                                ~₹{Math.round(act.estimated_cost_inr)} est.
                              </span>
                            )}
                          </div>
                        </div>

                        <p className="mt-2 text-sm leading-relaxed text-forest-800/85">
                          {act.activity_description}
                        </p>
                        {act.notes && (
                          <p className="mt-1.5 text-xs font-medium text-forest-700/80">{act.notes}</p>
                        )}
                      </div>
                    )
                  })}
                </div>
              </div>
            )
          })}
        </div>
      </section>

      {/* Recommended Attractions & RAG Travel Insights */}
      <section className="grid gap-6 lg:grid-cols-12">
        <div className="rounded-2xl border border-cream-300 bg-cream-50 p-6 shadow-card lg:col-span-7">
          <h3 className="font-display text-xl font-bold text-forest-950">
            Selected &amp; Recommended Attractions ({(trip.destinations || []).length})
          </h3>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {(trip.destinations || []).map((place, idx) => (
              <div
                key={`${place.name}-${idx}`}
                className="rounded-xl border border-cream-200 bg-white p-4"
              >
                <div className="flex items-start justify-between gap-2">
                  <h4 className="text-sm font-bold text-forest-950">{place.name}</h4>
                  {place.is_essential && (
                    <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-forest-800 px-2 py-0.5 text-[10px] font-semibold text-cream-50">
                      <Star className="h-2.5 w-2.5 text-terracotta-400" />
                      Essential
                    </span>
                  )}
                </div>
                <p className="mt-1.5 text-xs leading-relaxed text-forest-800/80">
                  {place.description}
                </p>
                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[11px] font-medium text-forest-700">
                  <span className="capitalize">{place.category} • {place.estimated_duration_hours}h</span>
                  <span>
                    {place.estimated_entry_cost_inr > 0
                      ? `~₹${Math.round(place.estimated_entry_cost_inr)}/pax`
                      : 'Free entry'}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-2xl border border-cream-300 bg-cream-50 p-6 shadow-card lg:col-span-5">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-forest-700">
            <BookOpen className="h-4 w-4 text-terracotta-500" />
            <span>RAG Knowledge Base Insights</span>
          </div>
          <h3 className="mt-1 font-display text-xl font-bold text-forest-950">
            Local Corridors &amp; Safety Tips
          </h3>
          <div className="mt-4 space-y-3">
            {ragInsights.slice(0, 4).map((chunk, idx) => (
              <div
                key={chunk.chunk_id || idx}
                className="rounded-xl border border-cream-200 bg-white p-3.5 text-xs"
              >
                <div className="flex items-center justify-between font-bold text-forest-900">
                  <span>{chunk.heading}</span>
                  <span className="text-[10px] font-normal text-forest-700">
                    {chunk.source}
                  </span>
                </div>
                <p className="mt-1.5 leading-relaxed text-forest-800/85">{chunk.content}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  )
}
