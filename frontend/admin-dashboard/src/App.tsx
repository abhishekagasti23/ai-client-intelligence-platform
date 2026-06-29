import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { useAuthStore } from '@/store/auth'
import { DashboardLayout } from '@/components/layout/DashboardLayout'
import { LoginPage } from '@/pages/LoginPage'
import { DashboardPage } from '@/pages/DashboardPage'
import { NotFoundPage } from '@/pages/NotFoundPage'

/**
 * Protected route wrapper — redirects to /login if user is not authenticated.
 */
function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated)
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }
  return <>{children}</>
}

/**
 * Root application component.
 *
 * Route structure:
 *   /login           → Login page (public)
 *   /                → Dashboard home (protected)
 *   /discovery       → Business discovery (M2/M3)
 *   /businesses      → Business list and detail (M4)
 *   /audits          → AI audit reports (M8)
 *   /leads           → Lead scoring (M9)
 *   /outreach        → Outreach campaigns (M10)
 *   /crm             → CRM pipeline (M11)
 *   /analytics       → KPI dashboards (M12)
 *   *                → 404 Not Found
 */
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public routes */}
        <Route path="/login" element={<LoginPage />} />

        {/* Protected routes — all under DashboardLayout */}
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <DashboardLayout />
            </ProtectedRoute>
          }
        >
          <Route index element={<DashboardPage />} />
          {/* Feature routes added per milestone */}
          {/* M2: <Route path="discovery" element={<DiscoveryPage />} /> */}
          {/* M4: <Route path="businesses" element={<BusinessesPage />} /> */}
          {/* M8: <Route path="audits" element={<AuditsPage />} /> */}
          {/* M9: <Route path="leads" element={<LeadsPage />} /> */}
          {/* M10: <Route path="outreach" element={<OutreachPage />} /> */}
          {/* M11: <Route path="crm" element={<CRMPage />} /> */}
          {/* M12: <Route path="analytics" element={<AnalyticsPage />} /> */}
        </Route>

        {/* 404 */}
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </BrowserRouter>
  )
}
