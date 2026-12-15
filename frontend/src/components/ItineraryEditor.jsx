import React, { useEffect, useState } from 'react'
import {
  SlidersHorizontal,
  Plus,
  Trash2,
  RefreshCw,
  Sparkles,
  ArrowUp,
  ArrowDown,
  Check,
} from 'lucide-react'

export default function ItineraryEditor({ trip, onModify, onSaveOrder, isModifying }) {
  const [newBudget, setNewBudget] = useState(String(Math.round(trip.budget_inr || 10000)))
  const [modPrompt, setModPrompt] = useState('')
  const [newPlace, setNewPlace] = useState('')
  const [preserveEssential, setPreserveEssential] = useState(true)
  const [localOrder, setLocalOrder] = useState(null)

  useEffect(() => {
    setNewBudget(String(Math.round(trip.budget_inr || 10000)))
    setLocalOrder(null)
  }, [trip.trip_id, trip.budget_inr, trip.updated_at])

  const activities = localOrder || trip.itinerary || []
  const sightseeingStops = activities.filter(
    (a) => a.category !== 'transit' && a.category !== 'food' && a.category !== 'accommodation'
  )

  const handleBudgetUpdate = (e) => {
    e.preventDefault()
    onModify({
      trip_id: trip.trip_id,
      new_budget_inr: Number(newBudget) || trip.budget_inr,
      modification_prompt: modPrompt.trim() || undefined,
      preserve_essential_attractions: preserveEssential,
    })
  }

  const handleBudgetDropDemo = () => {
    setNewBudget('7000')
    setModPrompt('My budget has decreased to ₹7,000. Modify the trip without removing the most important attractions.')
    onModify({
      trip_id: trip.trip_id,
      new_budget_inr: 7000,
      modification_prompt:
        'My budget has decreased to ₹7,000. Modify the trip without removing the most important attractions.',
      preserve_essential_attractions: true,
    })
  }

  const handleAddPlace = (e) => {
    e.preventDefault()
    if (!newPlace.trim()) return
    onModify({
      trip_id: trip.trip_id,
      add_places: [newPlace.trim()],
      preserve_essential_attractions: preserveEssential,
    })
    setNewPlace('')
  }

  const handleRemovePlace = (placeName) => {
    onModify({
      trip_id: trip.trip_id,
      remove_places: [placeName],
      preserve_essential_attractions: preserveEssential,
    })
  }

  const moveItem = (index, direction) => {
    const targetIdx = index + direction
    if (targetIdx < 0 || targetIdx >= activities.length) return
    const swapped = [...activities]
    const a = swapped[index]
    const b = swapped[targetIdx]
    swapped[index] = {
      ...b,
      day_number: a.day_number,
      time_slot: a.time_slot,
      order_index: index,
    }
    swapped[targetIdx] = {
      ...a,
      day_number: b.day_number,
      time_slot: b.time_slot,
      order_index: targetIdx,
    }
    setLocalOrder(swapped)
  }

  const commitOrder = async () => {
    if (!localOrder) return
    await onSaveOrder(localOrder)
    setLocalOrder(null)
  }

  return (
    <div className="rounded-2xl border border-cream-300 bg-cream-50 p-6 shadow-card">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-forest-700">
            <SlidersHorizontal className="h-4 w-4 text-terracotta-500" />
            <span>Interactive Itinerary & Budget Editor</span>
          </div>
          <h3 className="mt-1 font-display text-xl font-bold text-forest-950">
            Adjust Constraints & Re-run Agents
          </h3>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={isModifying}
            onClick={() =>
              onModify({
                trip_id: trip.trip_id,
                request_alternatives: true,
                modification_prompt:
                  modPrompt.trim() || 'Recommend alternative offbeat attractions and cost-saving options.',
                preserve_essential_attractions: preserveEssential,
              })
            }
            className="inline-flex items-center gap-1.5 rounded-full border border-forest-800/25 bg-forest-50 px-3.5 py-1.5 text-xs font-semibold text-forest-800 transition-colors hover:bg-forest-100 disabled:opacity-50"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Request Alternatives
          </button>

          <button
            type="button"
            disabled={isModifying}
            onClick={handleBudgetDropDemo}
            className="inline-flex items-center gap-1.5 rounded-full border border-terracotta-500/40 bg-terracotta-100/70 px-3.5 py-1.5 text-xs font-semibold text-terracotta-600 transition-colors hover:bg-terracotta-100 disabled:opacity-50"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Demo: Drop Budget to ₹7,000
          </button>
        </div>
      </div>

      {/* Budget & Natural-Language Re-planning Form */}
      <form onSubmit={handleBudgetUpdate} className="mt-5 grid gap-4 md:grid-cols-12">
        <div className="md:col-span-3">
          <label className="block text-xs font-semibold text-forest-800">Total Budget (₹ INR)</label>
          <input
            type="number"
            min="1000"
            step="500"
            value={newBudget}
            onChange={(e) => setNewBudget(e.target.value)}
            className="mt-1.5 w-full rounded-xl border border-cream-300 bg-white px-3.5 py-2.5 text-sm font-semibold text-forest-950 focus:border-forest-700 focus:outline-none"
          />
        </div>

        <div className="md:col-span-6">
          <label className="block text-xs font-semibold text-forest-800">
            Natural-Language Modification (Optional)
          </label>
          <input
            type="text"
            placeholder="e.g. My budget decreased to ₹7,000. Keep essential sights."
            value={modPrompt}
            onChange={(e) => setModPrompt(e.target.value)}
            className="mt-1.5 w-full rounded-xl border border-cream-300 bg-white px-3.5 py-2.5 text-sm text-forest-950 placeholder:text-forest-700/40 focus:border-forest-700 focus:outline-none"
          />
        </div>

        <div className="flex items-end md:col-span-3">
          <button
            type="submit"
            disabled={isModifying}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-forest-800 px-4 py-2.5 text-sm font-semibold text-cream-50 transition-colors hover:bg-forest-700 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${isModifying ? 'animate-spin' : ''}`} />
            {isModifying ? 'Re-planning...' : 'Regenerate Plan'}
          </button>
        </div>
      </form>

      <label className="mt-3 inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-forest-800">
        <input
          type="checkbox"
          checked={preserveEssential}
          onChange={(e) => setPreserveEssential(e.target.checked)}
          className="h-4 w-4 rounded border-cream-300 text-forest-800 focus:ring-forest-700"
        />
        Preserve must-visit / essential attractions when optimizing budget
      </label>

      <div className="mt-6 grid gap-6 border-t border-cream-200 pt-5 lg:grid-cols-2">
        {/* Add / Remove Destinations */}
        <div>
          <h4 className="text-xs font-semibold uppercase tracking-wider text-forest-700">
            Add or Remove Attractions
          </h4>
          <form onSubmit={handleAddPlace} className="mt-2.5 flex gap-2">
            <input
              type="text"
              placeholder="Add a stop (e.g. Lock Heart Gap)"
              value={newPlace}
              onChange={(e) => setNewPlace(e.target.value)}
              className="flex-1 rounded-xl border border-cream-300 bg-white px-3.5 py-2 text-sm text-forest-950 focus:border-forest-700 focus:outline-none"
            />
            <button
              type="submit"
              disabled={isModifying || !newPlace.trim()}
              className="inline-flex items-center gap-1 rounded-xl bg-terracotta-500 px-3.5 py-2 text-xs font-semibold text-white hover:bg-terracotta-600 disabled:opacity-50"
            >
              <Plus className="h-4 w-4" />
              Add
            </button>
          </form>

          <div className="mt-3 flex flex-wrap gap-2">
            {sightseeingStops.map((stop, idx) => (
              <span
                key={`${stop.place_name}-${idx}`}
                className="inline-flex items-center gap-1.5 rounded-full border border-cream-300 bg-white px-3 py-1 text-xs font-medium text-forest-900"
              >
                {stop.place_name}
                <button
                  type="button"
                  title={`Remove ${stop.place_name}`}
                  disabled={isModifying}
                  onClick={() => handleRemovePlace(stop.place_name)}
                  className="rounded-full p-0.5 text-forest-700/60 hover:bg-red-50 hover:text-red-600"
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </span>
            ))}
          </div>
        </div>

        {/* Reorder Itinerary Activities */}
        <div>
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-forest-700">
              Reorder Schedule Stops
            </h4>
            {localOrder && (
              <button
                type="button"
                disabled={isModifying}
                onClick={commitOrder}
                className="inline-flex items-center gap-1 rounded-lg bg-emerald-700 px-2.5 py-1 text-xs font-semibold text-white hover:bg-emerald-800"
              >
                <Check className="h-3.5 w-3.5" />
                Save Order
              </button>
            )}
          </div>
          <div className="mt-2.5 max-h-48 space-y-1.5 overflow-y-auto pr-1">
            {activities.map((act, idx) => (
              <div
                key={`${act.day_number}-${act.place_name}-${idx}`}
                className="flex items-center justify-between rounded-xl border border-cream-200 bg-white px-3 py-2 text-xs"
              >
                <div className="truncate pr-2">
                  <span className="font-semibold text-terracotta-600">D{act.day_number}</span>{' '}
                  <span className="text-forest-700">{act.time_slot}</span> •{' '}
                  <span className="font-medium text-forest-950">{act.place_name}</span>
                </div>
                <div className="flex shrink-0 items-center gap-1">
                  <button
                    type="button"
                    disabled={idx === 0}
                    onClick={() => moveItem(idx, -1)}
                    className="rounded p-1 text-forest-700 hover:bg-cream-200 disabled:opacity-30"
                  >
                    <ArrowUp className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    disabled={idx === activities.length - 1}
                    onClick={() => moveItem(idx, 1)}
                    className="rounded p-1 text-forest-700 hover:bg-cream-200 disabled:opacity-30"
                  >
                    <ArrowDown className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
