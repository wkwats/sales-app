import { NextRequest, NextResponse } from 'next/server'
import { API_BASE_URL } from '@/lib/utils/constants'

export async function GET(request: NextRequest) {
  const companyId = request.headers.get('X-Company-Id')
  
  if (!companyId) {
    return NextResponse.json(
      { detail: 'X-Company-Id header required' },
      { status: 400 }
    )
  }

  const searchParams = request.nextUrl.searchParams
  const limit = searchParams.get('limit') || '50'

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/items?limit=${limit}`,
      {
        headers: {
          'X-Company-Id': companyId,
        },
        cache: 'no-store',
      }
    )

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
      { detail: error.message || 'Failed to fetch items' },
      { status: 500 }
    )
  }
}

