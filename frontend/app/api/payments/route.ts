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
    const body = await request.json()

    const response = await fetch(`${API_BASE_URL}/api/payments`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Company-Id': companyId,
      },
      body: JSON.stringify(body),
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
      { detail: error.message || 'Failed to create payment' },
      { status: 500 }
    )
  }
}

export async function GET(request: NextRequest) {
  const companyId = request.headers.get('X-Company-Id')
  
  if (!companyId) {
    return NextResponse.json(
      { detail: 'X-Company-Id header required' },
      { status: 400 }
    )
  }

  // List payments
  const { searchParams } = new URL(request.url)
  const limit = searchParams.get('limit') || '50'
  const status = searchParams.get('status')
  const method = searchParams.get('method')

  const url = new URL(`${API_BASE_URL}/api/payments`)
  url.searchParams.set('company_id', companyId)
  url.searchParams.set('limit', limit)
  if (status) url.searchParams.set('status', status)
  if (method) url.searchParams.set('method', method)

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
      { detail: error.message || 'Failed to fetch payments' },
      { status: 500 }
    )
  }
}

