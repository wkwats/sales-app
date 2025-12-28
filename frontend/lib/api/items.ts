import { apiClient } from './client'

export interface Item {
  qbo_item_id: string
  sku: string | null
  name: string
  type: string | null
  unit_price: number | null
  qty_on_hand: number | null
  active: boolean
}

export async function getItems(limit: number = 50): Promise<Item[]> {
  const response = await apiClient.get<Item[]>('/api/items', {
    params: { limit },
  })
  return response.data
}

export async function syncCatalog(): Promise<{ upserted: number }> {
  const response = await apiClient.post<{ upserted: number }>(
    '/api/catalog/sync'
  )
  return response.data
}

