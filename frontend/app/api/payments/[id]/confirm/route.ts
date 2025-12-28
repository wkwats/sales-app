import { NextRequest, NextResponse } from 'next/server'
import { API_BASE_URL } from '@/lib/utils/constants'

export async function POST(
  request: NextRequest,
  { params }: { params: { id: string } }
) {
  const companyId = request.headers.get('X-Company-Id')
  
  if (!companyId) {
    return NextResponse.json(
      { detail: 'X-Company-Id header required' },
      { status: 400 }
    )
  }

  try {
    const body = await request.json()

    const response = await fetch(`${API_BASE_URL}/api/payments/${params.id}/confirm`, {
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
      { detail: error.message || 'Failed to confirm payment' },
      { status: 500 }
    )
  }
}

