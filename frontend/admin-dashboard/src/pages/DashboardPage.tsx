/**
 * Dashboard home page — Stage 0 placeholder.
 * Full KPI dashboard with live metrics is implemented in M12.
 */
export function DashboardPage() {
  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-2">Dashboard</h1>
      <p className="text-gray-500 mb-8">
        AI Client Intelligence &amp; Automation Platform — Stage 1
      </p>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {[
          { label: 'Businesses Scraped', value: '—', milestone: 'M2/M3' },
          { label: 'Leads Scored', value: '—', milestone: 'M9' },
          { label: 'Outreach Sent', value: '—', milestone: 'M10' },
          { label: 'Clients Won', value: '—', milestone: 'M11' },
        ].map((kpi) => (
          <div
            key={kpi.label}
            className="bg-white rounded-xl border border-gray-200 p-6"
          >
            <p className="text-sm text-gray-500">{kpi.label}</p>
            <p className="text-3xl font-bold text-gray-900 mt-1">{kpi.value}</p>
            <p className="text-xs text-gray-400 mt-2">Available in {kpi.milestone}</p>
          </div>
        ))}
      </div>

      <div className="bg-blue-50 border border-blue-200 rounded-xl p-6">
        <h2 className="font-semibold text-blue-900 mb-2">
          Stage 0 — Repository Bootstrap Complete
        </h2>
        <p className="text-sm text-blue-700">
          The platform foundation is ready. All shared libraries, database migrations,
          infrastructure, and CI/CD pipelines are in place. Feature development begins
          with Milestone 2 (Platform Core).
        </p>
      </div>
    </div>
  )
}
