import { useEffect, useRef, useState } from 'react'
import { api } from '../services/api'

export function useTripPolling(tripId, enabled = true) {
  const [statusData, setStatusData] = useState(null)
  const [error, setError] = useState(null)
  const timerRef = useRef(null)

  useEffect(() => {
    if (!tripId || !enabled) return

    let cancelled = false

    const poll = async () => {
      try {
        const data = await api.getAgentStatus(tripId)
        if (cancelled) return
        setStatusData(data)
        setError(null)

        if (data.trip_status === 'pending' || data.trip_status === 'processing') {
          timerRef.current = setTimeout(poll, 700)
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || 'Unable to fetch agent status')
          timerRef.current = setTimeout(poll, 1500)
        }
      }
    }

    poll()

    return () => {
      cancelled = true
      if (timerRef.current) clearTimeout(timerRef.current)
    }
  }, [tripId, enabled])

  return { statusData, error }
}
