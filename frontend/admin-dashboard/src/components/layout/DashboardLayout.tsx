/**
 * DashboardLayout — main shell for authenticated pages.
 *
 * Structure:
 *   ┌──────────┬────────────────────────────────────┐
 *   │ Sidebar  │ TopBar                             │
 *   │          ├────────────────────────────────────┤
 *   │ Nav      │ <Outlet /> (page content)          │
 *   │          │                                    │
 *   └──────────┴────────────────────────────────────┘
 *
 * Navigation items expand per milestone as features are implemented.
 */
import { Outlet, NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  Search,
  Building2,
  Zap,
  Target,
  Mail,
  Users,
  BarChart3,
  LogOut,
} from 'lucide-react'
import { authActions } from '@/store/auth'
import { useAuthStore } from '@/store/auth'

interface NavItem {
  label: string
  href: string
  icon: React.ReactNode
  milestone: string
  enabled: boolean
}

const NAV_ITEMS: NavItem[] = [
  {
    label: 'Dashboard',
    href: '/',
    icon: <LayoutDashboard size={18} />,
    milestone: 'Stage 0',
    enabled: true,
  },
  {
    label: 'Discovery',
    href: '/discovery',
    icon: <Search size={18} />,
    milestone: 'M2/M3',
    enabled: false,
  },
  {
    label: 'Businesses',
    href: '/businesses',
    icon: <Building2 size={18} />,
    milestone: 'M4',
    enabled: false,
  },
  {
    label: 'AI Audits',
    href: '/audits',
    icon: <Zap size={18} />,
    milestone: 'M8',
    enabled: false,
  },
  {
    label: 'Lead Scoring',
    href: '/leads',
    icon: <Target size={18} />,
    milestone: 'M9',
    enabled: false,
  },
  {
    label: 'Outreach',
    href: '/outreach',
    icon: <Mail size={18} />,
    milestone: 'M10',
    enabled: false,
  },
  {
    label: 'CRM',
    href: '/crm',
    icon: <Users size={18} />,
    milestone: 'M11',
    enabled: false,
  },
  {
    label: 'Analytics',
    href: '/analytics',
    icon: <BarChart3 size={18} />,
    milestone: 'M12',
    enabled: false,
  },
]

export function DashboardLayout() {
  const user = useAuthStore((s) => s.user)

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Sidebar */}
      <aside className="w-64 bg-white border-r border-gray-200 flex flex-col">
        {/* Logo */}
        <div className="h-16 flex items-center px-6 border-b border-gray-200">
          <span className="text-lg font-bold text-gray-900">AI Platform</span>
        </div>

        {/* Navigation */}
        <nav className="flex-1 px-4 py-4 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) =>
            item.enabled ? (
              <NavLink
                key={item.href}
                to={item.href}
                end={item.href === '/'}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-blue-50 text-blue-700'
                      : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
                  }`
                }
              >
                {item.icon}
                {item.label}
              </NavLink>
            ) : (
              <div
                key={item.href}
                className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-gray-400 cursor-not-allowed"
                title={`Available in ${item.milestone}`}
              >
                {item.icon}
                <span>{item.label}</span>
                <span className="ml-auto text-xs bg-gray-100 text-gray-400 px-1.5 py-0.5 rounded">
                  {item.milestone}
                </span>
              </div>
            ),
          )}
        </nav>

        {/* User section */}
        <div className="border-t border-gray-200 p-4">
          <div className="flex items-center gap-3">
            <div className="h-8 w-8 rounded-full bg-blue-600 flex items-center justify-center text-white text-sm font-medium">
              {user?.email?.[0]?.toUpperCase() ?? 'U'}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-gray-900 truncate">
                {user?.email ?? 'User'}
              </p>
              <p className="text-xs text-gray-500 truncate">
                {user?.roles?.[0] ?? 'viewer'}
              </p>
            </div>
            <button
              onClick={authActions.logout}
              className="p-1.5 text-gray-400 hover:text-gray-600 rounded-lg hover:bg-gray-100"
              title="Sign out"
            >
              <LogOut size={16} />
            </button>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Top bar */}
        <header className="h-16 bg-white border-b border-gray-200 flex items-center px-6">
          <h1 className="text-sm font-medium text-gray-500">
            AI Client Intelligence & Automation Platform
          </h1>
          <span className="ml-auto text-xs text-gray-400 bg-gray-100 px-2 py-1 rounded">
            Stage 1 — v0.1.0
          </span>
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-y-auto p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
