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

  try {
    const response = await fetch(`${API_BASE_URL}/api/debug/qbo-tokens`, {
      headers: {
        'X-Company-Id': companyId,
      },
      cache: 'no-store',
    })

    if (!response.ok) {
      return NextResponse.json(
        { connected: false },
        { status: 200 } // Return success but indicate not connected
      )
    }

    const data = await response.json()
    return NextResponse.json(data)
  } catch (error: any) {
    return NextResponse.json(
      { connected: false },
      { status: 200 }
    )
  }
}

