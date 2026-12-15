import React from 'react'
import { CloudSun, Droplets, Thermometer, Radio } from 'lucide-react'

export default function WeatherWidget({ weather }) {
  if (!weather || !weather.daily_forecast) return null

  const isLive = weather.source === 'live_api'

  return (
    <div className="rounded-2xl border border-cream-300 bg-cream-50 p-6 shadow-card">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-forest-700">
            <CloudSun className="h-4 w-4 text-terracotta-500" />
            <span>Weather Forecast</span>
          </div>
          <h3 className="mt-1 font-display text-xl font-bold text-forest-950">
            {weather.location}
            {weather.current_temp_c !== null && weather.current_temp_c !== undefined && (
              <span className="ml-2 text-lg font-semibold text-terracotta-600">
                {Math.round(weather.current_temp_c)}°C
              </span>
            )}
          </h3>
          {weather.current_condition && (
            <p className="text-xs text-forest-700">{weather.current_condition}</p>
          )}
        </div>

        <span
          className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-semibold ${
            isLive
              ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
              : 'bg-cream-200 text-forest-800'
          }`}
        >
          <Radio className="h-3 w-3" />
          {isLive ? 'Live Open-Meteo' : 'Seasonal Fallback'}
        </span>
      </div>

      {weather.advisory && (
        <p className="mt-3 rounded-xl bg-forest-50 px-3.5 py-2.5 text-xs leading-relaxed text-forest-900">
          {weather.advisory}
        </p>
      )}

      <div className="mt-4 grid grid-cols-1 gap-2.5 sm:grid-cols-3">
        {weather.daily_forecast.slice(0, 4).map((day, idx) => (
          <div
            key={day.date || idx}
            className="rounded-xl border border-cream-200 bg-white p-3 text-xs"
          >
            <div className="font-semibold text-forest-900">Day {idx + 1} • {day.date}</div>
            <div className="mt-1 text-forest-700">{day.condition}</div>
            <div className="mt-2 flex items-center justify-between text-[11px] font-medium text-forest-800">
              <span className="inline-flex items-center gap-1">
                <Thermometer className="h-3.5 w-3.5 text-terracotta-500" />
                {Math.round(day.temp_min_c)}°–{Math.round(day.temp_max_c)}°C
              </span>
              {day.precipitation_prob !== null && day.precipitation_prob !== undefined && (
                <span className="inline-flex items-center gap-1 text-sky-700">
                  <Droplets className="h-3 w-3" />
                  {Math.round(day.precipitation_prob)}%
                </span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
