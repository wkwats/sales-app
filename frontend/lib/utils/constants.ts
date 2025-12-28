export const API_BASE_URL =
  process.env.NEXT_PUBLIC_BFF_URL || 'http://localhost:8000'

export const DEFAULT_COMPANY_ID =
  process.env.NEXT_PUBLIC_DEFAULT_COMPANY_ID || 'demo-company-1'

export const STORAGE_KEYS = {
  COMPANY_ID: 'qbo_pos_company_id',
} as const

