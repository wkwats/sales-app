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
  const search = searchParams.get('search')
  const activeOnly = searchParams.get('active_only') !== 'false'
  const limit = searchParams.get('limit') || '50'

  const url = new URL(`${API_BASE_URL}/api/customers`)
  url.searchParams.set('active_only', String(activeOnly))
  url.searchParams.set('limit', limit)
  if (search) {
    url.searchParams.set('search', search)
  }

  try {
    const response = await fetch(url.toString(), {
      headers: {
        'X-Company-Id': companyId,
      },
      cache: 'no-store',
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
      { detail: error.message || 'Failed to fetch customers' },
      { status: 500 }
    )
  }
}

export async function POST(request: NextRequest) {
  const companyId = request.headers.get('X-Company-Id')
  
  if (!companyId) {
    return NextResponse.json(
      { detail: 'X-Company-Id header required' },
      { status: 400 }
    )
  }

  try {
    const body = await request.json()
    const { display_name, email, phone } = body

    if (!display_name) {
      return NextResponse.json(
        { detail: 'display_name is required' },
        { status: 400 }
      )
    }

    const response = await fetch(`${API_BASE_URL}/api/customers`, {
      method: 'POST',
      headers: {
        'X-Company-Id': companyId,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ display_name, email, phone }),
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
      { detail: error.message || 'Failed to create customer' },
      { status: 500 }
    )
  }
}

