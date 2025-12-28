import { NextRequest, NextResponse } from 'next/server'
import { API_BASE_URL } from '@/lib/utils/constants'

export async function GET(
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
    const response = await fetch(
      `${API_BASE_URL}/api/customers/${params.id}`,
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
      { detail: error.message || 'Failed to fetch customer' },
      { status: 500 }
    )
  }
}

