const API_BASE = '/api'

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  })
  if (!res.ok) {
    let detail = `Request failed (${res.status})`
    try {
      const errData = await res.json()
      detail = errData.detail || detail
    } catch {
      // ignore json parse errors
    }
    throw new Error(detail)
  }
  return res.json()
}

export const api = {
  health: () => request('/health'),
  generateTrip: (payload) =>
    request('/trips/generate', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  modifyTrip: (payload) =>
    request('/trips/modify', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getTrip: (tripId) => request(`/trips/${tripId}`),
  listTrips: () => request('/trips'),
  deleteTrip: (tripId) => request(`/trips/${tripId}`, { method: 'DELETE' }),
  getAgentStatus: (tripId) => request(`/agents/status/${tripId}`),
  searchDestinations: (q = '') => request(`/destinations/search?q=${encodeURIComponent(q)}`),
  getWeather: (location, days = 3) =>
    request(`/weather?location=${encodeURIComponent(location)}&days=${days}`),
}
