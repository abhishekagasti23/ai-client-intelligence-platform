/**
 * Authentication store for the AI Platform Admin Dashboard.
 *
 * Manages:
 * - JWT access token (in memory — never in localStorage for XSS protection)
 * - Refresh token (in memory — rotated on every access token refresh)
 * - User profile decoded from JWT
 * - Login / logout / token refresh actions
 *
 * Token storage strategy:
 * - Access token: in-memory only (lost on page refresh — re-auth required)
 * - Refresh token: in-memory (Stage 1 simplicity; Phase 2 upgrade to httpOnly cookie)
 *
 * IMPORTANT: This store uses React state via a module-level singleton.
 * In Phase 2, replace with Zustand or Jotai for proper reactive state management.
 */
import { create } from 'zustand'

export interface UserProfile {
  userId: string
  tenantId: string
  roles: string[]
  email: string
}

interface AuthState {
  isAuthenticated: boolean
  accessToken: string | null
  user: UserProfile | null

  // Actions
  login: (accessToken: string, refreshToken: string) => void
  logout: () => void
  updateAccessToken: (newToken: string) => void
}

function decodeJwtPayload(token: string): Record<string, unknown> {
  try {
    const base64Payload = token.split('.')[1]
    const decoded = atob(base64Payload.replace(/-/g, '+').replace(/_/g, '/'))
    return JSON.parse(decoded) as Record<string, unknown>
  } catch {
    return {}
  }
}

// Zustand store — use `create` from zustand (added as a dependency later)
// For Stage 0, implementing as a simple module-level singleton with React context
// The interface is stable regardless of underlying state library.

// Simple implementation without zustand (avoids adding dependency for Stage 0 skeleton)
type Listener = () => void

class AuthStoreImpl {
  private state: Omit<AuthState, 'login' | 'logout' | 'updateAccessToken'> = {
    isAuthenticated: false,
    accessToken: null,
    user: null,
  }
  private listeners: Set<Listener> = new Set()
  private refreshToken: string | null = null

  subscribe(listener: Listener): () => void {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  getState() {
    return this.state
  }

  getRefreshToken(): string | null {
    return this.refreshToken
  }

  login(accessToken: string, refreshToken: string): void {
    const payload = decodeJwtPayload(accessToken)
    this.state = {
      isAuthenticated: true,
      accessToken,
      user: {
        userId: String(payload['sub'] ?? ''),
        tenantId: String(payload['tenant'] ?? ''),
        roles: Array.isArray(payload['roles']) ? (payload['roles'] as string[]) : [],
        email: String(payload['email'] ?? ''),
      },
    }
    this.refreshToken = refreshToken
    this.notify()
  }

  logout(): void {
    this.state = { isAuthenticated: false, accessToken: null, user: null }
    this.refreshToken = null
    this.notify()
  }

  updateAccessToken(newToken: string): void {
    const payload = decodeJwtPayload(newToken)
    this.state = {
      ...this.state,
      accessToken: newToken,
      user: {
        userId: String(payload['sub'] ?? ''),
        tenantId: String(payload['tenant'] ?? ''),
        roles: Array.isArray(payload['roles']) ? (payload['roles'] as string[]) : [],
        email: String(payload['email'] ?? ''),
      },
    }
    this.notify()
  }

  private notify(): void {
    this.listeners.forEach((l) => l())
  }
}

// Module-level singleton
export const authStoreInstance = new AuthStoreImpl()

// React hook for consuming the auth store
import { useSyncExternalStore } from 'react'

export function useAuthStore<T>(selector: (state: ReturnType<typeof authStoreInstance.getState>) => T): T {
  return useSyncExternalStore(
    (listener) => authStoreInstance.subscribe(listener),
    () => selector(authStoreInstance.getState()),
  )
}

// Action exports (stable interface — not re-exported from the store state)
export const authActions = {
  login: (accessToken: string, refreshToken: string) =>
    authStoreInstance.login(accessToken, refreshToken),
  logout: () => authStoreInstance.logout(),
  updateAccessToken: (token: string) => authStoreInstance.updateAccessToken(token),
}
