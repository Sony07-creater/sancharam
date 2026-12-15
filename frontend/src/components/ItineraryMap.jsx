import React, { useEffect, useMemo, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import {
  Map as MapIcon,
  Navigation,
  ExternalLink,
  Route,
  Clock,
  ChevronDown,
  ChevronUp,
  MapPin,
} from 'lucide-react'

const DAY_COLORS = ['#1B4332', '#D97736', '#2563EB', '#7C3AED', '#0D9488', '#BE185D']

function loadGoogleMapsScript(apiKey) {
  return new Promise((resolve, reject) => {
    if (window.google && window.google.maps) {
      resolve(window.google.maps)
      return
    }
    const existing = document.getElementById('sancharam-gmaps-sdk')
    if (existing) {
      existing.addEventListener('load', () => resolve(window.google.maps))
      existing.addEventListener('error', reject)
      return
    }
    const script = document.createElement('script')
    script.id = 'sancharam-gmaps-sdk'
    script.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(apiKey)}`
    script.async = true
    script.defer = true
    script.onload = () => resolve(window.google.maps)
    script.onerror = reject
    document.head.appendChild(script)
  })
}

export default function ItineraryMap({
  itinerary = [],
  destinations = [],
  destinationInfo = {},
  routeSummary = {},
  googleMapsApiKey = null,
}) {
  const leafletContainerRef = useRef(null)
  const leafletMapRef = useRef(null)
  const leafletLayerRef = useRef(null)
  const leafletMarkerByKeyRef = useRef({})

  const gmapsContainerRef = useRef(null)
  const gmapsInstanceRef = useRef(null)
  const gmapsOverlaysRef = useRef([])
  const gmapsMarkerByKeyRef = useRef({})

  const [selectedDay, setSelectedDay] = useState('all')
  const [showIntercity, setShowIntercity] = useState(false)
  const [showAllAttractions, setShowAllAttractions] = useState(true)
  const [showTurnSteps, setShowTurnSteps] = useState(false)
  const [gmapsReady, setGmapsReady] = useState(false)

  const days = useMemo(() => {
    const set = new Set(itinerary.map((i) => Number(i.day_number)))
    return Array.from(set).sort((a, b) => a - b)
  }, [itinerary])

  // Scheduled itinerary stops (with coordinates)
  const scheduledStops = useMemo(() => {
    return itinerary.filter(
      (item) =>
        item.latitude != null &&
        item.longitude != null &&
        item.category !== 'transit' &&
        item.category !== 'food' &&
        item.category !== 'accommodation' &&
        (selectedDay === 'all' || Number(item.day_number) === Number(selectedDay))
    )
  }, [itinerary, selectedDay])

  // Additional discovered attractions from destinations list not already in scheduledStops
  const extraAttractions = useMemo(() => {
    if (!showAllAttractions) return []
    const scheduledNames = new Set(
      itinerary
        .filter((i) => i.category !== 'transit' && i.category !== 'food' && i.category !== 'accommodation')
        .map((i) => (i.place_name || '').trim().toLowerCase())
    )
    return (destinations || []).filter(
      (d) =>
        d.latitude != null &&
        d.longitude != null &&
        !scheduledNames.has((d.name || '').trim().toLowerCase())
    )
  }, [destinations, itinerary, showAllAttractions])

  // Origin hub point (either from origin_coords or first point of intercity_polyline)
  const originPoint = useMemo(() => {
    const oc = routeSummary?.origin_coords
    if (oc && oc.latitude != null && oc.longitude != null) {
      return {
        name: routeSummary.origin_name || oc.name || 'Origin',
        latitude: Number(oc.latitude),
        longitude: Number(oc.longitude),
      }
    }
    const poly = routeSummary?.intercity_polyline
    if (poly && poly.length >= 2) {
      return {
        name: routeSummary.origin_name || 'Origin',
        latitude: Number(poly[0][0]),
        longitude: Number(poly[0][1]),
      }
    }
    return null
  }, [routeSummary])

  // Unified clickable location chips list
  const allLocationsList = useMemo(() => {
    const list = []
    if (originPoint && showIntercity) {
      list.push({
        key: 'origin-hub',
        badge: 'START',
        color: '#0D2419',
        name: originPoint.name,
        lat: originPoint.latitude,
        lon: originPoint.longitude,
      })
    }
    if (destinationInfo?.latitude != null && destinationInfo?.longitude != null) {
      list.push({
        key: 'dest-hub',
        badge: 'HUB',
        color: '#0D2419',
        name: `${destinationInfo.name || 'Destination'} Center`,
        lat: Number(destinationInfo.latitude),
        lon: Number(destinationInfo.longitude),
      })
    }
    const dayCounters = {}
    scheduledStops.forEach((s) => {
      const d = Number(s.day_number)
      dayCounters[d] = (dayCounters[d] || 0) + 1
      list.push({
        key: `stop-${d}-${dayCounters[d]}-${s.place_name}`,
        badge: `D${d}.${dayCounters[d]}`,
        color: DAY_COLORS[(d - 1) % DAY_COLORS.length],
        name: s.place_name,
        lat: Number(s.latitude),
        lon: Number(s.longitude),
      })
    })
    extraAttractions.forEach((a, idx) => {
      list.push({
        key: `poi-${idx}-${a.name}`,
        badge: 'POI',
        color: '#57534E',
        name: a.name,
        lat: Number(a.latitude),
        lon: Number(a.longitude),
      })
    })
    return list
  }, [originPoint, showIntercity, destinationInfo, scheduledStops, extraAttractions])

  useEffect(() => {
    setSelectedDay('all')
  }, [destinationInfo?.name, days.length])

  // Load Google Maps SDK if API key is configured
  useEffect(() => {
    if (!googleMapsApiKey) {
      setGmapsReady(false)
      return
    }
    let mounted = true
    loadGoogleMapsScript(googleMapsApiKey)
      .then(() => {
        if (mounted) setGmapsReady(true)
      })
      .catch(() => {
        if (mounted) setGmapsReady(false)
      })
    return () => {
      mounted = false
    }
  }, [googleMapsApiKey])

  // Google Maps JS Renderer
  useEffect(() => {
    if (!gmapsReady || !gmapsContainerRef.current || !window.google?.maps) return

    const gmaps = window.google.maps
    if (!gmapsInstanceRef.current) {
      gmapsInstanceRef.current = new gmaps.Map(gmapsContainerRef.current, {
        center: {
          lat: destinationInfo.latitude || 10.0889,
          lng: destinationInfo.longitude || 77.0595,
        },
        zoom: 12,
        mapTypeControl: true,
        streetViewControl: false,
      })
    }

    const map = gmapsInstanceRef.current
    gmapsOverlaysRef.current.forEach((ov) => ov.setMap(null))
    gmapsOverlaysRef.current = []
    gmapsMarkerByKeyRef.current = {}

    const bounds = new gmaps.LatLngBounds()
    const infoWindow = new gmaps.InfoWindow()

    // Intercity Polyline + Origin marker
    const interPoly = routeSummary?.intercity_polyline
    if (showIntercity && interPoly && interPoly.length >= 2) {
      const path = interPoly.map((pt) => ({ lat: pt[0], lng: pt[1] }))
      path.forEach((p) => bounds.extend(p))
      const line = new gmaps.Polyline({
        path,
        geodesic: true,
        strokeColor: '#0D2419',
        strokeOpacity: 0.72,
        strokeWeight: 4,
      })
      line.setMap(map)
      gmapsOverlaysRef.current.push(line)
    }

    if (showIntercity && originPoint) {
      const pos = { lat: originPoint.latitude, lng: originPoint.longitude }
      bounds.extend(pos)
      const m = new gmaps.Marker({
        position: pos,
        map,
        label: { text: 'START', color: '#F6AD7B', fontSize: '9px', fontWeight: 'bold' },
        title: `Origin: ${originPoint.name}`,
      })
      m.addListener('click', () => {
        infoWindow.setContent(`<div><b>Start Hub: ${originPoint.name}</b></div>`)
        infoWindow.open(map, m)
      })
      gmapsMarkerByKeyRef.current['origin-hub'] = { marker: m, infoWindow, content: `<b>Start: ${originPoint.name}</b>` }
      gmapsOverlaysRef.current.push(m)
    }

    if (destinationInfo?.latitude != null && destinationInfo?.longitude != null) {
      const pos = { lat: Number(destinationInfo.latitude), lng: Number(destinationInfo.longitude) }
      bounds.extend(pos)
      const m = new gmaps.Marker({
        position: pos,
        map,
        label: { text: 'HUB', color: '#FFFFFF', fontSize: '9px', fontWeight: 'bold' },
        icon: {
          path: gmaps.SymbolPath.BACKWARD_CLOSED_ARROW,
          scale: 6,
          fillColor: '#0D2419',
          fillOpacity: 1,
          strokeColor: '#FFFFFF',
          strokeWeight: 1.5,
        },
        title: `${destinationInfo.name} Center`,
      })
      gmapsMarkerByKeyRef.current['dest-hub'] = {
        marker: m,
        infoWindow,
        content: `<b>${destinationInfo.name} Stay & Transit Hub</b>`,
      }
      gmapsOverlaysRef.current.push(m)
    }

    // Per-day route polylines
    const dayRoutes = routeSummary?.day_routes || {}
    days.forEach((d) => {
      if (selectedDay !== 'all' && Number(selectedDay) !== d) return
      const color = DAY_COLORS[(d - 1) % DAY_COLORS.length]
      const routeObj = dayRoutes[`day_${d}`]
      let lineCoords = routeObj?.polyline
      if (!lineCoords || lineCoords.length < 2) {
        lineCoords = itinerary
          .filter(
            (i) =>
              Number(i.day_number) === d &&
              i.latitude != null &&
              i.longitude != null &&
              i.category !== 'transit' &&
              i.category !== 'food' &&
              i.category !== 'accommodation'
          )
          .map((i) => [i.latitude, i.longitude])
      }
      if (lineCoords && lineCoords.length >= 2) {
        const path = lineCoords.map((pt) => ({ lat: pt[0], lng: pt[1] }))
        const line = new gmaps.Polyline({
          path,
          geodesic: true,
          strokeColor: color,
          strokeOpacity: 0.85,
          strokeWeight: 4,
        })
        line.setMap(map)
        gmapsOverlaysRef.current.push(line)
      }
    })

    // Scheduled stops markers
    const dayCounters = {}
    scheduledStops.forEach((stop) => {
      const d = Number(stop.day_number)
      dayCounters[d] = (dayCounters[d] || 0) + 1
      const color = DAY_COLORS[(d - 1) % DAY_COLORS.length]
      const pos = { lat: Number(stop.latitude), lng: Number(stop.longitude) }
      bounds.extend(pos)

      const key = `stop-${d}-${dayCounters[d]}-${stop.place_name}`
      const content = `<div style="min-width:190px;font-family:sans-serif">
        <div style="font-size:11px;font-weight:700;color:${color}">DAY ${d} • ${stop.time_slot}</div>
        <div style="font-size:14px;font-weight:700;margin-top:2px;color:#0D2419">${stop.place_name}</div>
        <div style="font-size:12px;color:#3f5247;margin-top:4px">${stop.activity_description || ''}</div>
      </div>`

      const marker = new gmaps.Marker({
        position: pos,
        map,
        label: { text: `${d}.${dayCounters[d]}`, color: '#FFFFFF', fontSize: '11px', fontWeight: 'bold' },
        icon: {
          path: gmaps.SymbolPath.CIRCLE,
          scale: 13,
          fillColor: color,
          fillOpacity: 1,
          strokeColor: '#FFFFFF',
          strokeWeight: 2,
        },
        title: stop.place_name,
      })

      marker.addListener('click', () => {
        infoWindow.setContent(content)
        infoWindow.open(map, marker)
      })
      gmapsMarkerByKeyRef.current[key] = { marker, infoWindow, content }
      gmapsOverlaysRef.current.push(marker)
    })

    // Extra recommended attractions
    extraAttractions.forEach((attr, idx) => {
      const pos = { lat: Number(attr.latitude), lng: Number(attr.longitude) }
      bounds.extend(pos)
      const key = `poi-${idx}-${attr.name}`
      const content = `<div style="min-width:180px;font-family:sans-serif">
        <div style="font-size:10px;font-weight:700;color:#57534E;text-transform:uppercase">Recommended • ${attr.category}</div>
        <div style="font-size:13px;font-weight:700;margin-top:2px;color:#0D2419">${attr.name}</div>
        <div style="font-size:12px;color:#3f5247;margin-top:4px">${attr.description || ''}</div>
      </div>`
      const marker = new gmaps.Marker({
        position: pos,
        map,
        label: { text: '+', color: '#FFFFFF', fontSize: '12px', fontWeight: 'bold' },
        icon: {
          path: gmaps.SymbolPath.CIRCLE,
          scale: 10,
          fillColor: '#57534E',
          fillOpacity: 0.9,
          strokeColor: '#FFFFFF',
          strokeWeight: 1.5,
        },
        title: attr.name,
      })
      marker.addListener('click', () => {
        infoWindow.setContent(content)
        infoWindow.open(map, marker)
      })
      gmapsMarkerByKeyRef.current[key] = { marker, infoWindow, content }
      gmapsOverlaysRef.current.push(marker)
    })

    if (!bounds.isEmpty()) {
      map.fitBounds(bounds, 48)
    }
  }, [
    gmapsReady,
    scheduledStops,
    extraAttractions,
    originPoint,
    days,
    selectedDay,
    showIntercity,
    destinationInfo,
    routeSummary,
    itinerary,
  ])

  // Leaflet Lifecycle: initialize cleanly when !gmapsReady, destroy on unmount or switch to gmaps
  useEffect(() => {
    if (gmapsReady || !leafletContainerRef.current) return

    const container = leafletContainerRef.current
    const centerLat = destinationInfo.latitude || 10.0889
    const centerLon = destinationInfo.longitude || 77.0595

    const map = L.map(container, {
      center: [centerLat, centerLon],
      zoom: 12,
      scrollWheelZoom: true,
    })

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 19,
    }).addTo(map)

    const group = L.layerGroup().addTo(map)
    leafletMapRef.current = map
    leafletLayerRef.current = group

    const resizeObserver = new ResizeObserver(() => {
      map.invalidateSize()
    })
    resizeObserver.observe(container)

    return () => {
      resizeObserver.disconnect()
      map.remove()
      leafletMapRef.current = null
      leafletLayerRef.current = null
      leafletMarkerByKeyRef.current = {}
    }
  }, [gmapsReady])

  // Leaflet Layers & Markers update
  useEffect(() => {
    if (gmapsReady) return
    const map = leafletMapRef.current
    const group = leafletLayerRef.current
    if (!map || !group) return

    group.clearLayers()
    leafletMarkerByKeyRef.current = {}
    const boundsPts = []

    // 1. Intercity road route + Origin marker
    const interPoly = routeSummary?.intercity_polyline
    if (showIntercity && interPoly && interPoly.length >= 2) {
      L.polyline(interPoly, {
        color: '#0D2419',
        weight: 4,
        opacity: 0.72,
        dashArray: '8 6',
      }).addTo(group)
      interPoly.forEach((pt) => boundsPts.push(pt))
    }

    if (showIntercity && originPoint) {
      const icon = L.divIcon({
        className: '',
        html: `<div class="sancharam-hub-marker" style="height:26px;">START</div>`,
        iconSize: [52, 26],
        iconAnchor: [26, 13],
      })
      const m = L.marker([originPoint.latitude, originPoint.longitude], { icon }).addTo(group)
      m.bindPopup(`<div><b>Origin: ${originPoint.name}</b><br/>Journey starting point</div>`)
      m.bindTooltip(`Start: ${originPoint.name}`, { direction: 'top' })
      leafletMarkerByKeyRef.current['origin-hub'] = m
      boundsPts.push([originPoint.latitude, originPoint.longitude])
    }

    // 2. Destination Hub marker
    if (destinationInfo?.latitude != null && destinationInfo?.longitude != null) {
      const hLat = Number(destinationInfo.latitude)
      const hLon = Number(destinationInfo.longitude)
      const hubIcon = L.divIcon({
        className: '',
        html: `<div class="sancharam-hub-marker" style="height:24px;">HUB</div>`,
        iconSize: [42, 24],
        iconAnchor: [21, 12],
      })
      const hubMarker = L.marker([hLat, hLon], { icon: hubIcon }).addTo(group)
      hubMarker.bindPopup(
        `<div><b>${destinationInfo.name || 'Destination'} Center</b><br/>Main stay &amp; transit hub</div>`
      )
      hubMarker.bindTooltip(`${destinationInfo.name || 'Destination'} Hub`, { direction: 'top' })
      leafletMarkerByKeyRef.current['dest-hub'] = hubMarker
      boundsPts.push([hLat, hLon])
    }

    // 3. Per-day road polylines
    const dayRoutes = routeSummary?.day_routes || {}
    days.forEach((d) => {
      if (selectedDay !== 'all' && Number(selectedDay) !== d) return
      const color = DAY_COLORS[(d - 1) % DAY_COLORS.length]
      const routeObj = dayRoutes[`day_${d}`]
      let lineCoords = routeObj?.polyline

      if (!lineCoords || lineCoords.length < 2) {
        lineCoords = itinerary
          .filter(
            (i) =>
              Number(i.day_number) === d &&
              i.latitude != null &&
              i.longitude != null &&
              i.category !== 'transit' &&
              i.category !== 'food' &&
              i.category !== 'accommodation'
          )
          .map((i) => [i.latitude, i.longitude])
      }

      if (lineCoords && lineCoords.length >= 2) {
        L.polyline(lineCoords, {
          color,
          weight: 4.5,
          opacity: 0.85,
          dashArray: routeObj?.source === 'estimated_fallback' ? '6 6' : undefined,
        }).addTo(group)
      }
    })

    // 4. All Scheduled Itinerary Stops
    const dayCounters = {}
    scheduledStops.forEach((stop) => {
      const d = Number(stop.day_number)
      dayCounters[d] = (dayCounters[d] || 0) + 1
      const color = DAY_COLORS[(d - 1) % DAY_COLORS.length]
      const lat = Number(stop.latitude)
      const lon = Number(stop.longitude)

      const icon = L.divIcon({
        className: '',
        html: `<div class="sancharam-marker" style="background:${color};width:28px;height:28px;">D${d}.${dayCounters[d]}</div>`,
        iconSize: [28, 28],
        iconAnchor: [14, 14],
      })

      const marker = L.marker([lat, lon], { icon }).addTo(group)
      marker.bindPopup(
        `<div style="min-width:190px">
          <div style="font-size:11px;font-weight:700;color:${color};text-transform:uppercase;">Day ${d} • ${stop.time_slot}</div>
          <div style="font-size:14px;font-weight:700;margin-top:2px;color:#0D2419;">${stop.place_name}</div>
          <div style="font-size:12px;color:#3f5247;margin-top:4px;">${stop.activity_description || ''}</div>
          ${stop.travel_distance_km ? `<div style="font-size:11px;margin-top:4px;color:#D97736;font-weight:600;">Leg: ~${stop.travel_distance_km} km</div>` : ''}
        </div>`
      )
      marker.bindTooltip(`D${d}.${dayCounters[d]}: ${stop.place_name}`, { direction: 'top' })
      leafletMarkerByKeyRef.current[`stop-${d}-${dayCounters[d]}-${stop.place_name}`] = marker
      boundsPts.push([lat, lon])
    })

    // 5. All Extra Recommended Destinations (POIs)
    extraAttractions.forEach((attr, idx) => {
      const lat = Number(attr.latitude)
      const lon = Number(attr.longitude)
      const icon = L.divIcon({
        className: '',
        html: `<div class="sancharam-poi-marker" style="width:22px;height:22px;">+</div>`,
        iconSize: [22, 22],
        iconAnchor: [11, 11],
      })
      const marker = L.marker([lat, lon], { icon }).addTo(group)
      marker.bindPopup(
        `<div style="min-width:180px">
          <div style="font-size:10px;font-weight:700;color:#57534E;text-transform:uppercase;">Recommended • ${attr.category}</div>
          <div style="font-size:13px;font-weight:700;margin-top:2px;color:#0D2419;">${attr.name}</div>
          <div style="font-size:12px;color:#3f5247;margin-top:4px;">${attr.description || ''}</div>
        </div>`
      )
      marker.bindTooltip(`Recommended: ${attr.name}`, { direction: 'top' })
      leafletMarkerByKeyRef.current[`poi-${idx}-${attr.name}`] = marker
      boundsPts.push([lat, lon])
    })

    if (boundsPts.length >= 2) {
      map.fitBounds(boundsPts, { padding: [36, 36], maxZoom: 13 })
    } else if (boundsPts.length === 1) {
      map.setView(boundsPts[0], 13)
    } else if (destinationInfo.latitude && destinationInfo.longitude) {
      map.setView([destinationInfo.latitude, destinationInfo.longitude], 12)
    }

    const t = setTimeout(() => {
      map.invalidateSize()
    }, 100)
    return () => clearTimeout(t)
  }, [
    gmapsReady,
    scheduledStops,
    extraAttractions,
    originPoint,
    days,
    selectedDay,
    showIntercity,
    destinationInfo,
    routeSummary,
    itinerary,
  ])

  const handleFocusLocation = (loc) => {
    if (gmapsReady && gmapsInstanceRef.current) {
      const map = gmapsInstanceRef.current
      map.panTo({ lat: loc.lat, lng: loc.lon })
      map.setZoom(14)
      const entry = gmapsMarkerByKeyRef.current[loc.key]
      if (entry) {
        entry.infoWindow.setContent(entry.content)
        entry.infoWindow.open(map, entry.marker)
      }
      return
    }
    if (leafletMapRef.current) {
      leafletMapRef.current.flyTo([loc.lat, loc.lon], 14, { duration: 0.6 })
      const m = leafletMarkerByKeyRef.current[loc.key]
      if (m) m.openPopup()
    }
  }

  const intercityGmapsUrl = routeSummary?.intercity_google_maps_url
  const dayRoutes = routeSummary?.day_routes || {}
  const activeDayRoute =
    selectedDay !== 'all' ? dayRoutes[`day_${selectedDay}`] : dayRoutes['day_1']
  const activeSteps =
    showIntercity
      ? routeSummary?.intercity_steps || []
      : activeDayRoute?.steps || []

  return (
    <div className="rounded-2xl border border-cream-300 bg-cream-50 p-6 shadow-card">
      {/* Header & Controls */}
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-forest-700">
            <MapIcon className="h-4 w-4 text-terracotta-500" />
            <span>
              {gmapsReady
                ? 'Interactive Google Maps Route View'
                : 'Interactive Route Map (OSM + Live Road Routing & Google Maps Navigation)'}
            </span>
          </div>
          <h3 className="mt-1 font-display text-xl font-bold text-forest-950">
            {destinationInfo.name || 'Destination'} — All Locations &amp; Routes ({allLocationsList.length})
          </h3>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => setShowAllAttractions((prev) => !prev)}
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold transition-colors ${
              showAllAttractions
                ? 'bg-stone-700 text-white'
                : 'border border-cream-300 bg-white text-forest-900 hover:bg-cream-200'
            }`}
          >
            <MapPin className="h-3.5 w-3.5" />
            {showAllAttractions ? 'All Locations Shown' : 'Itinerary Stops Only'}
          </button>

          <button
            type="button"
            onClick={() => setShowIntercity((prev) => !prev)}
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold transition-colors ${
              showIntercity
                ? 'bg-terracotta-500 text-white'
                : 'border border-cream-300 bg-white text-forest-900 hover:bg-cream-200'
            }`}
          >
            <Route className="h-3.5 w-3.5" />
            {showIntercity ? 'Intercity Route On' : 'Show Intercity Route'}
          </button>

          <button
            type="button"
            onClick={() => setSelectedDay('all')}
            className={`rounded-full px-3 py-1 text-xs font-semibold transition-colors ${
              selectedDay === 'all'
                ? 'bg-forest-800 text-cream-50'
                : 'bg-cream-200 text-forest-900 hover:bg-cream-300'
            }`}
          >
            All Days
          </button>

          {days.map((d) => (
            <button
              key={d}
              type="button"
              onClick={() => setSelectedDay(String(d))}
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold transition-colors ${
                selectedDay === String(d)
                  ? 'bg-forest-800 text-cream-50'
                  : 'bg-cream-200 text-forest-900 hover:bg-cream-300'
              }`}
            >
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: DAY_COLORS[(d - 1) % DAY_COLORS.length] }}
              />
              Day {d}
            </button>
          ))}
        </div>
      </div>

      {/* Map Canvas */}
      {gmapsReady ? (
        <div
          ref={gmapsContainerRef}
          className="h-[420px] w-full overflow-hidden rounded-2xl border border-cream-300"
        />
      ) : (
        <div
          ref={leafletContainerRef}
          className="h-[420px] w-full overflow-hidden rounded-2xl border border-cream-300"
        />
      )}

      {/* Interactive Locations Directory (Click any pin to focus & open popup) */}
      {allLocationsList.length > 0 && (
        <div className="mt-4 rounded-xl border border-cream-200 bg-white p-3.5">
          <div className="mb-2 flex items-center justify-between text-xs font-bold text-forest-900">
            <span>All Mapped Locations (click any to zoom &amp; inspect)</span>
            <span className="font-normal text-forest-700">
              {scheduledStops.length} scheduled • {extraAttractions.length} recommended
            </span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {allLocationsList.map((loc) => (
              <button
                key={loc.key}
                type="button"
                onClick={() => handleFocusLocation(loc)}
                className="inline-flex items-center gap-1.5 rounded-full border border-cream-300 bg-cream-50 px-2.5 py-1 text-xs font-medium text-forest-950 transition-colors hover:border-terracotta-500 hover:bg-terracotta-100/40"
              >
                <span
                  className="rounded-full px-1.5 py-0.5 text-[10px] font-bold text-white"
                  style={{ backgroundColor: loc.color }}
                >
                  {loc.badge}
                </span>
                <span>{loc.name}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* One-Click Google Maps Route Launch Bar */}
      <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-cream-200 bg-white p-3.5">
        <div className="flex flex-wrap items-center gap-3 text-xs text-forest-800">
          <span className="inline-flex items-center gap-1.5 font-semibold">
            <Navigation className="h-3.5 w-3.5 text-terracotta-500" />
            Intercity: ~{routeSummary?.intercity_distance_km || 0} km
            {routeSummary?.intercity_duration_hours ? ` (~${routeSummary.intercity_duration_hours} hrs)` : ''}
          </span>
          <span>•</span>
          <span>Local Sightseeing: ~{routeSummary?.local_sightseeing_distance_km || 0} km</span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {intercityGmapsUrl && (
            <a
              href={intercityGmapsUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded-full bg-forest-800 px-3.5 py-1.5 text-xs font-semibold text-cream-50 hover:bg-forest-700"
            >
              <ExternalLink className="h-3.5 w-3.5 text-terracotta-400" />
              Open Intercity Route in Google Maps
            </a>
          )}
          {days.map((d) => {
            const url = dayRoutes[`day_${d}`]?.google_maps_url
            if (!url) return null
            return (
              <a
                key={`gmap-d-${d}`}
                href={url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 rounded-full border border-forest-800/20 bg-forest-50 px-3 py-1.5 text-xs font-semibold text-forest-900 hover:bg-forest-100"
              >
                <ExternalLink className="h-3 w-3 text-terracotta-500" />
                Day {d} Route
              </a>
            )
          })}
        </div>
      </div>

      {/* Detailed Stop-to-Stop Legs & Turn-by-Turn Directions */}
      <div className="mt-4 space-y-3">
        {(selectedDay === 'all' ? days : [Number(selectedDay)]).map((d) => {
          const r = dayRoutes[`day_${d}`]
          const legDetails = r?.leg_details || []
          if (!legDetails.length) return null
          return (
            <div key={`legs-${d}`} className="rounded-xl border border-cream-200 bg-white p-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-bold text-forest-900">
                <span>
                  Day {d} Road Legs ({r.total_distance_km} km • ~{r.total_duration_minutes} min driving)
                </span>
                <span className="text-[11px] font-normal text-forest-700">
                  Routing: {r.source?.replace('live_api_', '').replace(/_/g, ' ')}
                </span>
              </div>
              <div className="mt-2 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {legDetails.map((leg, idx) => (
                  <a
                    key={idx}
                    href={leg.google_maps_leg_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="group flex items-center justify-between rounded-lg border border-cream-200 bg-cream-50 px-3 py-2 text-xs hover:border-terracotta-400"
                  >
                    <div className="truncate pr-2">
                      <div className="truncate font-semibold text-forest-950">
                        {leg.from_place.split('(')[0].trim()} → {leg.to_place.split('(')[0].trim()}
                      </div>
                      <div className="mt-0.5 flex items-center gap-2 text-[11px] text-forest-700">
                        <span>{leg.distance_km} km</span>
                        <span className="inline-flex items-center gap-0.5">
                          <Clock className="h-3 w-3" /> {leg.duration_minutes} min
                        </span>
                      </div>
                    </div>
                    <ExternalLink className="h-3.5 w-3.5 shrink-0 text-terracotta-500 opacity-70 group-hover:opacity-100" />
                  </a>
                ))}
              </div>
            </div>
          )
        })}

        {activeSteps.length > 0 && (
          <div className="rounded-xl border border-cream-200 bg-white p-3.5">
            <button
              type="button"
              onClick={() => setShowTurnSteps((prev) => !prev)}
              className="flex w-full items-center justify-between text-xs font-bold text-forest-900"
            >
              <span>
                Turn-by-Turn Road Directions ({showIntercity ? 'Intercity Highway' : `Day ${selectedDay === 'all' ? 1 : selectedDay}`})
              </span>
              {showTurnSteps ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
            </button>
            {showTurnSteps && (
              <ol className="mt-3 max-h-48 space-y-1.5 overflow-y-auto pl-4 text-xs text-forest-800 list-decimal">
                {activeSteps.map((st, idx) => (
                  <li key={idx}>
                    <span className="font-medium">{st.instruction}</span>{' '}
                    <span className="text-forest-600">
                      ({st.distance_km} km, ~{st.duration_min} min)
                    </span>
                  </li>
                ))}
              </ol>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
