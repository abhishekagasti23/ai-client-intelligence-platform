/**
 * Axios HTTP client for the AI Platform Admin Dashboard.
 *
 * Configured with:
 * - Base URL from environment (VITE_API_BASE_URL)
 * - Request interceptor: injects Authorization Bearer token
 * - Response interceptor: handles 401 with token refresh, structured error parsing
 *
 * Usage:
 *   import { apiClient } from '@/api/client'
 *   const businesses = await apiClient.get<Business[]>('/businesses')
 */
import axios, { AxiosError, type AxiosInstance, type AxiosResponse } from 'axios'
import { authActions, authStoreInstance } from '@/store/auth'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'

export interface PlatformApiError {
  error: true
  error_code: string
  message: string
  detail: Record<string, unknown>
  path?: string
}

export class ApiError extends Error {
  constructor(
    public readonly statusCode: number,
    public readonly errorCode: string,
    message: string,
    public readonly detail: Record<string, unknown> = {},
  ) {
    super(message)
    this.name = 'ApiError'
  }

  get isUnauthorized(): boolean { return this.statusCode === 401 }
  get isForbidden(): boolean { return this.statusCode === 403 }
  get isNotFound(): boolean { return this.statusCode === 404 }
  get isRateLimited(): boolean { return this.statusCode === 429 }
  get isServerError(): boolean { return this.statusCode >= 500 }
}

function createApiClient(): AxiosInstance {
  const client = axios.create({
    baseURL: API_BASE_URL,
    timeout: 30_000,
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    },
  })

  // Request interceptor — inject access token
  client.interceptors.request.use((config) => {
    const { accessToken } = authStoreInstance.getState()
    if (accessToken) {
      config.headers.Authorization = `Bearer ${accessToken}`
    }
    return config
  })

  // Response interceptor — handle errors and token refresh
  client.interceptors.response.use(
    (response: AxiosResponse) => response,
    async (error: AxiosError<PlatformApiError>) => {
      const status = error.response?.status
      const errorData = error.response?.data

      // 401 — attempt token refresh
      if (status === 401) {
        const refreshToken = authStoreInstance.getRefreshToken()
        if (refreshToken) {
          try {
            const refreshResponse = await axios.post<{ access_token: string; refresh_token: string }>(
              `${API_BASE_URL}/auth/refresh`,
              { refresh_token: refreshToken },
            )
            const { access_token, refresh_token } = refreshResponse.data
            authActions.login(access_token, refresh_token)

            // Retry original request with new token
            if (error.config) {
              error.config.headers.Authorization = `Bearer ${access_token}`
              return client.request(error.config)
            }
          } catch {
            // Refresh failed — log out
            authActions.logout()
          }
        } else {
          authActions.logout()
        }
      }

      // Convert to structured ApiError
      throw new ApiError(
        status ?? 0,
        errorData?.error_code ?? 'UNKNOWN_ERROR',
        errorData?.message ?? error.message ?? 'Unknown error occurred',
        errorData?.detail ?? {},
      )
    },
  )

  return client
}

export const apiClient = createApiClient()
