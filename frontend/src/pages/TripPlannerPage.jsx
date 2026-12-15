import React, { useEffect, useState } from 'react'
import { Sparkles, MapPin, Calendar, Users, Wallet, Compass, Send } from 'lucide-react'

const INTEREST_OPTIONS = [
  'nature',
  'sightseeing',
  'adventure',
  'culture',
  'food',
  'beaches',
  'shopping',
]

const STYLE_OPTIONS = [
  { value: 'budget', label: 'Budget', desc: 'Hostels, homestays & public buses' },
  { value: 'moderate', label: 'Moderate', desc: 'Boutique stays & shared transfers' },
  { value: 'luxury', label: 'Luxury', desc: 'Resorts & private cab comfort' },
]

export default function TripPlannerPage({ initialDestination = '', onSubmitTrip, isSubmitting, error }) {
  const [inputMode, setInputMode] = useState('structured') // 'structured' | 'natural'
  const [nlPrompt, setNlPrompt] = useState('')
  const [origin, setOrigin] = useState('Kochi')
  const [destination, setDestination] = useState(initialDestination || 'Munnar')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [durationDays, setDurationDays] = useState(3)
  const [travellers, setTravellers] = useState(2)
  const [budgetInr, setBudgetInr] = useState(10000)
  const [travelStyle, setTravelStyle] = useState('budget')
  const [interests, setInterests] = useState(['nature', 'sightseeing', 'adventure'])
  const [transportPreference, setTransportPreference] = useState('flexible')
  const [accommodationPreference, setAccommodationPreference] = useState('budget homestay')
  const [localError, setLocalError] = useState(null)

  useEffect(() => {
    if (initialDestination) {
      setDestination(initialDestination)
    }
  }, [initialDestination])

  // Auto-sync durationDays when both valid startDate & endDate are selected
  useEffect(() => {
    if (startDate && endDate) {
      const d1 = new Date(startDate)
      const d2 = new Date(endDate)
      if (!Number.isNaN(d1.getTime()) && !Number.isNaN(d2.getTime()) && d2 >= d1) {
        const diffDays = Math.round((d2 - d1) / (1000 * 60 * 60 * 24)) + 1
        setDurationDays(Math.max(1, Math.min(21, diffDays)))
      }
    }
  }, [startDate, endDate])

  const toggleInterest = (tag) => {
    setInterests((prev) =>
      prev.includes(tag) ? prev.filter((item) => item !== tag) : [...prev, tag]
    )
  }

  const applyMunnarDemo = () => {
    setNlPrompt(
      'Plan a 3-day trip to Munnar from Kochi for 2 people with a total budget of ₹10,000. We prefer nature, sightseeing and adventure.'
    )
    setOrigin('Kochi')
    setDestination('Munnar')
    setStartDate('')
    setEndDate('')
    setDurationDays(3)
    setTravellers(2)
    setBudgetInr(10000)
    setTravelStyle('budget')
    setInterests(['nature', 'sightseeing', 'adventure'])
    setTransportPreference('flexible')
    setAccommodationPreference('budget homestay')
    setLocalError(null)
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    setLocalError(null)

    if (startDate && endDate && new Date(endDate) < new Date(startDate)) {
      setLocalError('End Date cannot be earlier than Start Date.')
      return
    }

    if (inputMode === 'natural') {
      if (!nlPrompt.trim()) {
        setLocalError('Please enter a travel request sentence or switch to Structured Form.')
        return
      }
      onSubmitTrip({
        natural_language_prompt: nlPrompt.trim(),
        sync: false,
      })
      return
    }

    if (!destination.trim()) {
      setLocalError('Please enter a destination.')
      return
    }

    onSubmitTrip({
      natural_language_prompt: null,
      origin: origin.trim() || 'Kochi',
      destination: destination.trim(),
      start_date: startDate || null,
      end_date: endDate || null,
      duration_days: Number(durationDays) || 3,
      travellers: Number(travellers) || 2,
      budget_inr: Number(budgetInr) || 10000,
      travel_style: travelStyle,
      interests: interests.length ? interests : ['sightseeing', 'nature'],
      transport_preference: transportPreference,
      accommodation_preference: accommodationPreference,
      sync: false,
    })
  }

  const shownError = localError || error

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-widest text-terracotta-600">
            Trip Studio
          </span>
          <h1 className="mt-1 font-display text-3xl font-bold text-forest-950 sm:text-4xl">
            Design your intelligent itinerary
          </h1>
          <p className="mt-2 text-sm text-forest-800/80">
            Choose Structured Form or Natural Language Prompt—our five LangGraph agents handle research, costing, clustering, and optimization.
          </p>
        </div>

        <button
          type="button"
          onClick={applyMunnarDemo}
          className="inline-flex items-center gap-2 rounded-full border border-terracotta-500/40 bg-terracotta-100/70 px-4 py-2 text-xs font-semibold text-terracotta-600 hover:bg-terracotta-100"
        >
          <Sparkles className="h-3.5 w-3.5" />
          Load Munnar ₹10,000 Demo
        </button>
      </div>

      {/* Mode Switcher */}
      <div className="mb-6 inline-flex rounded-full border border-cream-300 bg-cream-50 p-1 shadow-sm">
        <button
          type="button"
          onClick={() => setInputMode('structured')}
          className={`rounded-full px-5 py-2 text-xs font-semibold transition-colors ${
            inputMode === 'structured'
              ? 'bg-forest-800 text-cream-50'
              : 'text-forest-900 hover:bg-cream-200/70'
          }`}
        >
          Structured Trip Form
        </button>
        <button
          type="button"
          onClick={() => setInputMode('natural')}
          className={`rounded-full px-5 py-2 text-xs font-semibold transition-colors ${
            inputMode === 'natural'
              ? 'bg-forest-800 text-cream-50'
              : 'text-forest-900 hover:bg-cream-200/70'
          }`}
        >
          Natural Language AI Prompt
        </button>
      </div>

      {shownError && (
        <div className="mb-6 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {shownError}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        {inputMode === 'natural' ? (
          <div className="rounded-2xl border border-cream-300 bg-cream-50 p-6 shadow-card">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-forest-700">
              <Sparkles className="h-4 w-4 text-terracotta-500" />
              <span>Natural Language Travel Request</span>
            </div>
            <textarea
              rows={4}
              value={nlPrompt}
              onChange={(e) => setNlPrompt(e.target.value)}
              placeholder='e.g. "Plan a 3-day trip to Munnar from Kochi for 2 people with a total budget of ₹10,000. We prefer nature, sightseeing and adventure."'
              className="mt-3 w-full rounded-xl border border-cream-300 bg-white px-4 py-3 text-sm text-forest-950 placeholder:text-forest-700/40 focus:border-forest-700 focus:outline-none"
            />
            <p className="mt-2 text-xs text-forest-700/75">
              Our Requirement Analysis Agent automatically extracts origin, destination, duration, travellers, budget, and interests from your sentence.
            </p>
          </div>
        ) : (
          <>
            {/* Core Structured Inputs */}
            <div className="rounded-2xl border border-cream-300 bg-cream-50 p-6 shadow-card">
              <h2 className="font-display text-xl font-bold text-forest-950">Route, Dates &amp; Budget</h2>

              <div className="mt-5 grid gap-5 sm:grid-cols-2">
                <div>
                  <label className="flex items-center gap-1.5 text-xs font-semibold text-forest-800">
                    <MapPin className="h-3.5 w-3.5 text-terracotta-500" />
                    Starting Location
                  </label>
                  <input
                    type="text"
                    required
                    value={origin}
                    onChange={(e) => setOrigin(e.target.value)}
                    placeholder="e.g. Kochi, Bengaluru, Delhi"
                    className="mt-1.5 w-full rounded-xl border border-cream-300 bg-white px-3.5 py-2.5 text-sm text-forest-950 focus:border-forest-700 focus:outline-none"
                  />
                </div>

                <div>
                  <label className="flex items-center gap-1.5 text-xs font-semibold text-forest-800">
                    <Compass className="h-3.5 w-3.5 text-terracotta-500" />
                    Destination / Region
                  </label>
                  <input
                    type="text"
                    required
                    value={destination}
                    onChange={(e) => setDestination(e.target.value)}
                    placeholder="e.g. Munnar, Wayanad, Alleppey, Jaipur"
                    className="mt-1.5 w-full rounded-xl border border-cream-300 bg-white px-3.5 py-2.5 text-sm text-forest-950 focus:border-forest-700 focus:outline-none"
                  />
                </div>

                <div>
                  <label className="flex items-center gap-1.5 text-xs font-semibold text-forest-800">
                    <Calendar className="h-3.5 w-3.5 text-terracotta-500" />
                    Start Date (Optional)
                  </label>
                  <input
                    type="date"
                    value={startDate}
                    onChange={(e) => setStartDate(e.target.value)}
                    className="mt-1.5 w-full rounded-xl border border-cream-300 bg-white px-3.5 py-2.5 text-sm text-forest-950 focus:border-forest-700 focus:outline-none"
                  />
                </div>

                <div>
                  <label className="flex items-center gap-1.5 text-xs font-semibold text-forest-800">
                    <Calendar className="h-3.5 w-3.5 text-terracotta-500" />
                    End Date (Optional)
                  </label>
                  <input
                    type="date"
                    value={endDate}
                    min={startDate || undefined}
                    onChange={(e) => setEndDate(e.target.value)}
                    className="mt-1.5 w-full rounded-xl border border-cream-300 bg-white px-3.5 py-2.5 text-sm text-forest-950 focus:border-forest-700 focus:outline-none"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-forest-800">
                    Duration (Days) {startDate && endDate ? '• Auto-calculated from dates' : ''}
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="21"
                    value={durationDays}
                    disabled={Boolean(startDate && endDate)}
                    onChange={(e) => setDurationDays(e.target.value)}
                    className="mt-1.5 w-full rounded-xl border border-cream-300 bg-white px-3.5 py-2.5 text-sm text-forest-950 focus:border-forest-700 focus:outline-none disabled:bg-cream-200/50"
                  />
                </div>

                <div>
                  <label className="flex items-center gap-1.5 text-xs font-semibold text-forest-800">
                    <Users className="h-3.5 w-3.5 text-terracotta-500" />
                    Number of Travellers
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="30"
                    value={travellers}
                    onChange={(e) => setTravellers(e.target.value)}
                    className="mt-1.5 w-full rounded-xl border border-cream-300 bg-white px-3.5 py-2.5 text-sm text-forest-950 focus:border-forest-700 focus:outline-none"
                  />
                </div>

                <div className="sm:col-span-2">
                  <label className="flex items-center gap-1.5 text-xs font-semibold text-forest-800">
                    <Wallet className="h-3.5 w-3.5 text-terracotta-500" />
                    Total Trip Budget (₹ INR)
                  </label>
                  <input
                    type="number"
                    min="1000"
                    step="500"
                    value={budgetInr}
                    onChange={(e) => setBudgetInr(e.target.value)}
                    className="mt-1.5 w-full rounded-xl border border-cream-300 bg-white px-3.5 py-2.5 text-base font-semibold text-forest-950 focus:border-forest-700 focus:outline-none"
                  />
                </div>
              </div>
            </div>

            {/* Style, Interests & Logistics */}
            <div className="rounded-2xl border border-cream-300 bg-cream-50 p-6 shadow-card">
              <h2 className="font-display text-xl font-bold text-forest-950">Preferences &amp; Style</h2>

              <div className="mt-4">
                <label className="block text-xs font-semibold text-forest-800">Travel Style</label>
                <div className="mt-2 grid gap-3 sm:grid-cols-3">
                  {STYLE_OPTIONS.map((opt) => {
                    const selected = travelStyle === opt.value
                    return (
                      <button
                        key={opt.value}
                        type="button"
                        onClick={() => setTravelStyle(opt.value)}
                        className={`rounded-xl border p-3.5 text-left transition-all ${
                          selected
                            ? 'border-forest-800 bg-forest-800 text-cream-50 shadow-sm'
                            : 'border-cream-300 bg-white text-forest-950 hover:border-forest-700/40'
                        }`}
                      >
                        <div className="text-sm font-bold">{opt.label}</div>
                        <div className={`mt-0.5 text-xs ${selected ? 'text-cream-200' : 'text-forest-700'}`}>
                          {opt.desc}
                        </div>
                      </button>
                    )
                  })}
                </div>
              </div>

              <div className="mt-5">
                <label className="block text-xs font-semibold text-forest-800">Interests</label>
                <div className="mt-2 flex flex-wrap gap-2">
                  {INTEREST_OPTIONS.map((tag) => {
                    const active = interests.includes(tag)
                    return (
                      <button
                        key={tag}
                        type="button"
                        onClick={() => toggleInterest(tag)}
                        className={`rounded-full px-4 py-1.5 text-xs font-semibold capitalize transition-colors ${
                          active
                            ? 'bg-terracotta-500 text-white'
                            : 'border border-cream-300 bg-white text-forest-900 hover:bg-cream-200/70'
                        }`}
                      >
                        {tag}
                      </button>
                    )
                  })}
                </div>
              </div>

              <div className="mt-5 grid gap-5 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-semibold text-forest-800">
                    Transportation Preference
                  </label>
                  <select
                    value={transportPreference}
                    onChange={(e) => setTransportPreference(e.target.value)}
                    className="mt-1.5 w-full rounded-xl border border-cream-300 bg-white px-3.5 py-2.5 text-sm text-forest-950 focus:border-forest-700 focus:outline-none"
                  >
                    <option value="flexible">Flexible (Agent Recommended)</option>
                    <option value="bus">Public Bus (KSRTC / State Express)</option>
                    <option value="train">Train + Local Transit</option>
                    <option value="shared_cab">Shared Jeep / Cab</option>
                    <option value="private_cab">Private Cab</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-forest-800">
                    Accommodation Preference
                  </label>
                  <select
                    value={accommodationPreference}
                    onChange={(e) => setAccommodationPreference(e.target.value)}
                    className="mt-1.5 w-full rounded-xl border border-cream-300 bg-white px-3.5 py-2.5 text-sm text-forest-950 focus:border-forest-700 focus:outline-none"
                  >
                    <option value="budget homestay">Budget Homestay / Guesthouse</option>
                    <option value="hostel">Backpacker Hostel</option>
                    <option value="mid-range">Mid-range Boutique Hotel</option>
                    <option value="resort">Nature Resort</option>
                  </select>
                </div>
              </div>
            </div>
          </>
        )}

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-2.5 rounded-full bg-terracotta-500 px-8 py-4 text-base font-bold text-white shadow-lg transition-all hover:bg-terracotta-600 disabled:opacity-60"
          >
            <Send className="h-4 w-4" />
            <span>{isSubmitting ? 'Launching LangGraph Agents...' : 'Generate My Trip'}</span>
          </button>
        </div>
      </form>
    </div>
  )
}
