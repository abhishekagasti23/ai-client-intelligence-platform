/**
 * Shared TypeScript type definitions for the AI Platform Admin Dashboard.
 *
 * These types mirror the Pydantic schemas in backend/app/ and shared/schemas/.
 * Keep in sync with API response shapes.
 *
 * Naming convention:
 * - API response types: match backend JSON keys (snake_case)
 * - Component prop types: PascalCase suffixed with Props
 */

// ── Common ───────────────────────────────────────────────────────────────────

export interface ApiResponse<T> {
  data: T
  total?: number
  page?: number
  page_size?: number
  has_more?: boolean
}

export interface PaginationParams {
  page: number
  page_size: number
}

// ── Authentication ────────────────────────────────────────────────────────────

export interface LoginRequest {
  email: string
  password: string
}

export interface LoginResponse {
  access_token: string
  refresh_token: string
  token_type: 'bearer'
}

// ── Enumerations ──────────────────────────────────────────────────────────────

export type JobStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled' | 'partial'

export type BusinessStatus =
  | 'raw'
  | 'validated'
  | 'enriched'
  | 'analyzed'
  | 'audited'
  | 'scored'
  | 'outreach'
  | 'client'
  | 'rejected'

export type LeadTier = 'platinum' | 'gold' | 'silver' | 'bronze' | 'disqualified'

export type DigitalMaturityTier =
  | 'no_presence'
  | 'basic'
  | 'developing'
  | 'established'
  | 'advanced'
  | 'leader'

// ── Discovery Jobs ────────────────────────────────────────────────────────────

export interface DiscoveryJob {
  id: string
  status: JobStatus
  source: string
  query: string
  city: string
  niche: string
  total_found: number
  processed: number
  failed: number
  started_at: string | null
  completed_at: string | null
  created_at: string
}

// ── Business ──────────────────────────────────────────────────────────────────

export interface Business {
  id: string
  name: string
  status: BusinessStatus
  city: string
  state: string
  niche: string
  phone: string | null
  email: string | null
  website: string | null
  address: string | null
  google_rating: number | null
  google_review_count: number | null
  lead_tier: LeadTier | null
  priority_score: number | null
  digital_maturity: DigitalMaturityTier | null
  created_at: string
  updated_at: string
}

// ── AI Audit ──────────────────────────────────────────────────────────────────

export interface AuditReport {
  id: string
  business_id: string
  website_score: number
  seo_score: number
  digital_presence_score: number
  automation_readiness: 'low' | 'medium' | 'high'
  lost_revenue_estimate_inr: number
  recommendations: string[]
  growth_opportunities: string[]
  summary: string
  generated_at: string
}

// ── Dashboard KPIs ────────────────────────────────────────────────────────────

export interface DashboardKPIs {
  businesses_scraped: number
  businesses_enriched: number
  leads_scored: number
  leads_in_pipeline: number
  outreach_sent: number
  meetings_scheduled: number
  clients_won: number
  mrr_inr: number
  cities_covered: number
  niches_covered: number
}
