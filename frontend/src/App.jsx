import React, { useCallback, useEffect, useState } from 'react'
import Navbar from './components/Navbar'
import Footer from './components/Footer'
import CartoonIntro from './components/CartoonIntro'
import LandingPage from './pages/LandingPage'
import TripPlannerPage from './pages/TripPlannerPage'
import PlanningProgressPage from './pages/PlanningProgressPage'
import ResultsDashboardPage from './pages/ResultsDashboardPage'
import SavedTripsPage from './pages/SavedTripsPage'
import { api } from './services/api'

export default function App() {
  const [showIntro, setShowIntro] = useState(true)
  const [page, setPage] = useState('landing')
  const [prefillDest, setPrefillDest] = useState('')
  const [activeTripId, setActiveTripId] = useState(null)
  const [activeTrip, setActiveTrip] = useState(null)
  const [savedTrips, setSavedTrips] = useState([])
  const [health, setHealth] = useState(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isModifying, setIsModifying] = useState(false)
  const [error, setError] = useState(null)

  const refreshSavedTrips = useCallback(async () => {
    try {
      const list = await api.listTrips()
      setSavedTrips(list)
    } catch {
      // ignore if backend starting
    }
  }, [])

  useEffect(() => {
    api.health().then(setHealth).catch(() => {})
    refreshSavedTrips()
  }, [refreshSavedTrips])

  const handleNavigate = (target, destName = '') => {
    setError(null)
    if (typeof destName === 'string' && destName) {
      setPrefillDest(destName)
    }
    setPage(target)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const handleGenerateTrip = async (payload) => {
    setIsSubmitting(true)
    setError(null)
    try {
      const created = await api.generateTrip(payload)
      setActiveTripId(created.trip_id)
      setPage('progress')
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (err) {
      setError(err.message || 'Failed to launch travel planning workflow.')
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleQuickDemo = () => {
    handleGenerateTrip({
      natural_language_prompt:
        'Plan a 3-day trip to Munnar from Kochi for 2 people with a total budget of ₹10,000. We prefer nature, sightseeing and adventure.',
      origin: 'Kochi',
      destination: 'Munnar',
      duration_days: 3,
      travellers: 2,
      budget_inr: 10000,
      travel_style: 'budget',
      interests: ['nature', 'sightseeing', 'adventure'],
      transport_preference: 'flexible',
      accommodation_preference: 'budget homestay',
      sync: false,
    })
  }

  const handlePlanningCompleted = useCallback(
    async (tripId) => {
      try {
        const fullTrip = await api.getTrip(tripId)
        setActiveTrip(fullTrip)
        setPage('results')
        refreshSavedTrips()
        window.scrollTo({ top: 0, behavior: 'smooth' })
      } catch (err) {
        setError(err.message || 'Could not load completed trip.')
      }
    },
    [refreshSavedTrips]
  )

  const handleModifyTrip = async (modifyPayload) => {
    setIsModifying(true)
    setError(null)
    try {
      await api.modifyTrip({ ...modifyPayload, sync: false })
      setActiveTripId(modifyPayload.trip_id)
      setPage('progress')
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (err) {
      setError(err.message || 'Failed to modify trip.')
    } finally {
      setIsModifying(false)
    }
  }

  const handleSaveOrder = async (updatedActivities) => {
    if (!activeTrip) return
    setIsModifying(true)
    try {
      const updated = await api.modifyTrip({
        trip_id: activeTrip.trip_id,
        updated_itinerary: updatedActivities,
        sync: true,
      })
      setActiveTrip(updated)
    } catch (err) {
      setError(err.message || 'Failed saving custom order.')
    } finally {
      setIsModifying(false)
    }
  }

  const handleOpenSaved = async (tripId) => {
    try {
      const fullTrip = await api.getTrip(tripId)
      setActiveTripId(tripId)
      if (fullTrip.status === 'processing' || fullTrip.status === 'pending') {
        setPage('progress')
      } else {
        setActiveTrip(fullTrip)
        setPage('results')
      }
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (err) {
      setError(err.message)
    }
  }

  const handleDeleteSaved = async (tripId) => {
    try {
      await api.deleteTrip(tripId)
      refreshSavedTrips()
    } catch {
      // ignore
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-cream-100">
      {showIntro && <CartoonIntro onFinish={() => setShowIntro(false)} />}

      <Navbar
        currentPage={page}
        onNavigate={(p) => handleNavigate(p)}
        savedCount={savedTrips.length}
        health={health}
      />

      <main className="flex-1">
        {page === 'landing' && (
          <LandingPage
            onStartPlanning={(dest) => handleNavigate('planner', typeof dest === 'string' ? dest : '')}
            onQuickDemo={handleQuickDemo}
          />
        )}

        {page === 'planner' && (
          <TripPlannerPage
            initialDestination={prefillDest}
            onSubmitTrip={handleGenerateTrip}
            isSubmitting={isSubmitting}
            error={error}
          />
        )}

        {page === 'progress' && activeTripId && (
          <PlanningProgressPage
            tripId={activeTripId}
            onCompleted={handlePlanningCompleted}
          />
        )}

        {page === 'results' && activeTrip && (
          <ResultsDashboardPage
            trip={activeTrip}
            health={health}
            error={error}
            onModify={handleModifyTrip}
            onSaveOrder={handleSaveOrder}
            isModifying={isModifying}
          />
        )}

        {page === 'saved' && (
          <SavedTripsPage
            trips={savedTrips}
            onOpenTrip={handleOpenSaved}
            onDeleteTrip={handleDeleteSaved}
            onPlanNew={() => handleNavigate('planner')}
          />
        )}
      </main>

      <Footer onNavigate={(p) => handleNavigate(p)} />
    </div>
  )
}
