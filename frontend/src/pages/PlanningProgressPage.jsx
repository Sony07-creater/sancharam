import React, { useEffect } from 'react'
import {
  CheckCircle2,
  Loader2,
  Clock,
  RefreshCcw,
  AlertCircle,
  ArrowRight,
  Cpu,
} from 'lucide-react'
import { useTripPolling } from '../hooks/useTripPolling'

const STATUS_STYLE = {
  pending: {
    badge: 'bg-cream-200 text-forest-800',
    border: 'border-cream-300',
    label: 'Pending',
    Icon: Clock,
  },
  processing: {
    badge: 'bg-terracotta-100 text-terracotta-600 border border-terracotta-500/30',
    border: 'border-terracotta-500',
    label: 'Processing',
    Icon: Loader2,
  },
  completed: {
    badge: 'bg-emerald-50 text-emerald-800 border border-emerald-200',
    border: 'border-emerald-300',
    label: 'Completed',
    Icon: CheckCircle2,
  },
  revision_required: {
    badge: 'bg-amber-50 text-amber-800 border border-amber-300',
    border: 'border-amber-400',
    label: 'Revision Required',
    Icon: RefreshCcw,
  },
}

export default function PlanningProgressPage({ tripId, onCompleted }) {
  const { statusData, error } = useTripPolling(tripId, true)
  const completedFiredRef = React.useRef(null)

  useEffect(() => {
    completedFiredRef.current = null
  }, [tripId])

  useEffect(() => {
    if (statusData?.trip_status === 'completed' && completedFiredRef.current !== tripId) {
      const timer = setTimeout(() => {
        completedFiredRef.current = tripId
        onCompleted(tripId)
      }, 650)
      return () => clearTimeout(timer)
    }
  }, [statusData?.trip_status, tripId, onCompleted])

  const agents = statusData?.agents || []
  const logs = statusData?.logs || []

  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 rounded-full bg-forest-800 px-3.5 py-1 text-xs font-semibold text-cream-50">
            <Cpu className="h-3.5 w-3.5 text-terracotta-400" />
            <span>Live LangGraph Orchestrator</span>
          </div>
          <h1 className="mt-3 font-display text-3xl font-bold text-forest-950">
            Multi-Agent Planning in Progress
          </h1>
          <p className="mt-1 text-sm text-forest-800/80">
            Real-time status streamed directly from FastAPI &amp; SQLite agent checkpoints.
          </p>
        </div>

        <div className="rounded-2xl border border-cream-300 bg-cream-50 px-5 py-3 text-right shadow-sm">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-forest-700">
            Revision Cycles
          </div>
          <div className="font-display text-2xl font-bold text-forest-950">
            {statusData?.revision_count ?? 0} / {statusData?.max_revisions ?? 2}
          </div>
        </div>
      </div>

      {error && (
        <div className="mt-6 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          <AlertCircle className="h-4 w-4" />
          <span>{error}</span>
        </div>
      )}

      {statusData?.trip_status === 'failed' && (
        <div className="mt-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          Pipeline failed: {statusData.error_message || 'Unknown error'}
        </div>
      )}

      {/* Five Separate Agent Cards */}
      <div className="mt-8 space-y-4">
        {agents.map((agent, idx) => {
          const cfg = STATUS_STYLE[agent.status] || STATUS_STYLE.pending
          const Icon = cfg.Icon
          const isSpinning = agent.status === 'processing'

          return (
            <div
              key={agent.agent_name}
              className={`rounded-2xl border-2 bg-cream-50 p-5 shadow-card transition-all ${cfg.border}`}
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex items-start gap-3.5">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-forest-800 font-display text-sm font-bold text-cream-50">
                    0{idx + 1}
                  </div>
                  <div>
                    <h3 className="text-base font-bold text-forest-950">{agent.label}</h3>
                    <p className="mt-1 text-sm text-forest-800/85">
                      {agent.summary || 'Waiting for preceding agent handoff...'}
                    </p>
                  </div>
                </div>

                <span
                  className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${cfg.badge}`}
                >
                  <Icon className={`h-3.5 w-3.5 ${isSpinning ? 'animate-spin' : ''}`} />
                  {cfg.label}
                </span>
              </div>
            </div>
          )
        })}
      </div>

      {/* Live Execution Log Feed */}
      {logs.length > 0 && (
        <div className="mt-8 rounded-2xl border border-cream-300 bg-forest-950 p-5 text-cream-100">
          <div className="text-xs font-bold uppercase tracking-wider text-terracotta-400">
            Orchestrator Event Log
          </div>
          <div className="mt-3 max-h-48 space-y-1.5 overflow-y-auto font-mono text-xs">
            {logs.map((log) => (
              <div key={log.id} className="text-cream-200/90">
                <span className="text-terracotta-400">[{log.agent_name}]</span>{' '}
                <span className="uppercase text-emerald-300">{log.status}</span> — {log.summary}
              </div>
            ))}
          </div>
        </div>
      )}

      {statusData?.trip_status === 'completed' && (
        <div className="mt-8 flex justify-end">
          <button
            type="button"
            onClick={() => onCompleted(tripId)}
            className="inline-flex items-center gap-2 rounded-full bg-forest-800 px-6 py-3 text-sm font-semibold text-cream-50 shadow-md hover:bg-forest-700"
          >
            <span>Open Travel Results Dashboard</span>
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      )}
    </div>
  )
}
