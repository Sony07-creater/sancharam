import React from 'react'
import { Wallet, CheckCircle2, AlertTriangle, Lightbulb } from 'lucide-react'

const CATEGORY_META = [
  { key: 'accommodation_inr', label: 'Accommodation', color: 'bg-forest-800' },
  { key: 'transportation_inr', label: 'Transportation', color: 'bg-terracotta-500' },
  { key: 'food_inr', label: 'Food & Dining', color: 'bg-forest-600' },
  { key: 'activities_inr', label: 'Activities & Entry', color: 'bg-amber-600' },
  { key: 'miscellaneous_inr', label: 'Miscellaneous Buffer', color: 'bg-stone-500' },
]

export default function BudgetChart({ budget }) {
  if (!budget) return null

  const userBudget = Number(budget.user_budget_inr || 1)
  const totalEst = Number(budget.total_estimated_inr || 0)
  const remaining = Number(budget.remaining_inr || 0)
  const utilization = Math.min(100, Math.round((totalEst / userBudget) * 100))

  return (
    <div className="rounded-2xl border border-cream-300 bg-cream-50 p-6 shadow-card">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-forest-700">
            <Wallet className="h-4 w-4 text-terracotta-500" />
            <span>Deterministic Budget Breakdown</span>
          </div>
          <h3 className="mt-1 font-display text-2xl font-bold text-forest-950">
            ₹{Math.round(totalEst).toLocaleString('en-IN')}{' '}
            <span className="text-base font-normal text-forest-700">
              / ₹{Math.round(userBudget).toLocaleString('en-IN')} budget
            </span>
          </h3>
        </div>

        <span
          className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
            budget.within_budget
              ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
              : 'bg-amber-50 text-amber-900 border border-amber-200'
          }`}
        >
          {budget.within_budget ? (
            <>
              <CheckCircle2 className="h-3.5 w-3.5" />
              Within Budget (₹{Math.round(remaining).toLocaleString('en-IN')} left)
            </>
          ) : (
            <>
              <AlertTriangle className="h-3.5 w-3.5" />
              Over by ₹{Math.round(Math.abs(remaining)).toLocaleString('en-IN')}
            </>
          )}
        </span>
      </div>

      {/* Budget utilization bar */}
      <div className="mt-5">
        <div className="mb-1.5 flex items-center justify-between text-xs font-medium text-forest-800">
          <span>Budget Utilization ({utilization}%)</span>
          <span className="capitalize">
            Tier: <strong>{budget.tier_used?.replace('_', ' ')}</strong>
          </span>
        </div>
        <div className="h-3 w-full overflow-hidden rounded-full bg-cream-200">
          <div
            className={`h-full rounded-full transition-all duration-500 ${
              budget.within_budget ? 'bg-forest-700' : 'bg-terracotta-500'
            }`}
            style={{ width: `${utilization}%` }}
          />
        </div>
      </div>

      {/* Category breakdown */}
      <div className="mt-6 space-y-3">
        {CATEGORY_META.map((cat) => {
          const val = Number(budget[cat.key] || 0)
          const pct = totalEst > 0 ? Math.round((val / totalEst) * 100) : 0
          return (
            <div key={cat.key}>
              <div className="mb-1 flex items-center justify-between text-sm">
                <span className="font-medium text-forest-900">{cat.label}</span>
                <span className="font-semibold text-forest-950">
                  ₹{Math.round(val).toLocaleString('en-IN')}{' '}
                  <span className="text-xs font-normal text-forest-700">({pct}%)</span>
                </span>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-cream-200/80">
                <div className={`h-full rounded-full ${cat.color}`} style={{ width: `${pct}%` }} />
              </div>
            </div>
          )
        })}
      </div>

      {/* Optimization alternatives */}
      {budget.alternatives && budget.alternatives.length > 0 && (
        <div className="mt-6 rounded-xl border border-terracotta-500/20 bg-terracotta-100/50 p-4">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-terracotta-600">
            <Lightbulb className="h-4 w-4" />
            <span>Cost-Saving Adjustments Applied</span>
          </div>
          <ul className="mt-2.5 space-y-2 text-xs leading-relaxed text-forest-900">
            {budget.alternatives.map((alt, idx) => (
              <li key={idx} className="flex items-start justify-between gap-3">
                <span>• {alt.suggestion}</span>
                {alt.estimated_savings_inr > 0 && (
                  <span className="shrink-0 rounded-md bg-white px-2 py-0.5 font-semibold text-forest-800 shadow-sm">
                    -₹{Math.round(alt.estimated_savings_inr).toLocaleString('en-IN')}
                  </span>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}

      <p className="mt-4 text-[11px] italic text-forest-700/80">
        * {budget.disclaimer || 'All prices are planning estimates, not confirmed bookings.'}
      </p>
    </div>
  )
}
