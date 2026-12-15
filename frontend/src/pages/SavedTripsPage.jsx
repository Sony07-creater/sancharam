import React from 'react'
import { BookmarkCheck, Trash2, ArrowRight, Calendar, Users } from 'lucide-react'

export default function SavedTripsPage({ trips = [], onOpenTrip, onDeleteTrip, onPlanNew }) {
  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-widest text-terracotta-600">
            SQLite Persistence
          </span>
          <h1 className="mt-1 font-display text-3xl font-bold text-forest-950">
            Saved Travel Plans
          </h1>
        </div>
        <button
          type="button"
          onClick={onPlanNew}
          className="rounded-full bg-forest-800 px-5 py-2.5 text-xs font-semibold text-cream-50 hover:bg-forest-700"
        >
          + Plan New Journey
        </button>
      </div>

      {trips.length === 0 ? (
        <div className="mt-10 rounded-2xl border border-cream-300 bg-cream-50 p-10 text-center">
          <BookmarkCheck className="mx-auto h-10 w-10 text-forest-700/40" />
          <h3 className="mt-3 font-display text-xl font-bold text-forest-950">
            No saved trips yet
          </h3>
          <p className="mt-1 text-sm text-forest-700">
            Generate your first multi-agent itinerary to see it stored here.
          </p>
        </div>
      ) : (
        <div className="mt-8 grid gap-4">
          {trips.map((t) => (
            <div
              key={t.trip_id}
              className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-cream-300 bg-cream-50 p-5 shadow-sm"
            >
              <div>
                <h3 className="font-display text-xl font-bold text-forest-950">{t.title}</h3>
                <div className="mt-1.5 flex flex-wrap items-center gap-4 text-xs text-forest-700">
                  <span>{t.origin} → {t.destination}</span>
                  <span className="inline-flex items-center gap-1">
                    <Calendar className="h-3.5 w-3.5" /> {t.duration_days} Days
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <Users className="h-3.5 w-3.5" /> {t.travellers} Pax
                  </span>
                  <span className="font-semibold text-forest-900">
                    Budget: ₹{Math.round(t.budget_inr).toLocaleString('en-IN')}
                    {t.total_estimated_inr ? ` (Est: ₹${Math.round(t.total_estimated_inr).toLocaleString('en-IN')})` : ''}
                  </span>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => onOpenTrip(t.trip_id)}
                  className="inline-flex items-center gap-1.5 rounded-full bg-forest-800 px-4 py-2 text-xs font-semibold text-cream-50 hover:bg-forest-700"
                >
                  <span>Open</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </button>
                <button
                  type="button"
                  onClick={() => onDeleteTrip(t.trip_id)}
                  className="rounded-full border border-cream-300 p-2 text-forest-700 hover:bg-red-50 hover:text-red-600"
                  title="Delete saved trip"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
