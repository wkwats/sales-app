import { apiClient } from './client'

export interface Sale {
  sale_id: string
  status: string
  total: number
  qbo_salesreceipt_id: string | null
  doc_number: string | null
  location_id: string
  created_at: string | null
  error: string | null
}

export interface CreateSaleRequest {
  location_id?: string
  doc_number?: string | null
  customer_name?: string | null
  lines: Array<{
    qbo_item_id: string
    qty: number
    unit_price?: number | null
  }>
}

export interface CreateSaleResponse {
  sale_id: string
  status: string
  total: number
  qbo_salesreceipt_id: string | null
}

export async function getSales(
  limit: number = 50,
  locationId?: string
): Promise<Sale[]> {
  const response = await apiClient.get<Sale[]>('/api/sales', {
    params: { limit, location_id: locationId },
  })
  return response.data
}

export async function createSale(
  data: CreateSaleRequest
): Promise<CreateSaleResponse> {
  const response = await apiClient.post<CreateSaleResponse>('/api/sales', data)
  return response.data
}

