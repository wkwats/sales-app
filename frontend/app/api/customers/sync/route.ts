import { NextRequest, NextResponse } from 'next/server'
import { API_BASE_URL } from '@/lib/utils/constants'

export async function POST(request: NextRequest) {
  const companyId = request.headers.get('X-Company-Id')
  
  if (!companyId) {
    return NextResponse.json(
      { detail: 'X-Company-Id header required' },
      { status: 400 }
    )
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/customers/sync`, {
      method: 'POST',
      headers: {
        'X-Company-Id': companyId,
      },
    })

    if (!response.ok) {
      const text = await response.text()
      return NextResponse.json(
        { detail: text },
        { status: response.status }
      )
    }

    const data = await response.json()
    return NextResponse.json(data)
  } catch (error: any) {
    return NextResponse.json(
      { detail: error.message || 'Failed to sync customers' },
      { status: 500 }
    )
  }
}

