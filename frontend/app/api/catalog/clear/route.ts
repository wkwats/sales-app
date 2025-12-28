import { NextRequest, NextResponse } from 'next/server'
import { API_BASE_URL } from '@/lib/utils/constants'

export async function DELETE(request: NextRequest) {
  const companyId = request.headers.get('X-Company-Id')
  
  if (!companyId) {
    return NextResponse.json(
      { detail: 'X-Company-Id header required' },
      { status: 400 }
    )
  }

  const searchParams = request.nextUrl.searchParams
  const allCompanies = searchParams.get('all_companies') === 'true'

  try {
    const url = new URL(`${API_BASE_URL}/api/catalog/clear`)
    if (allCompanies) {
      url.searchParams.set('all_companies', 'true')
    }

    const response = await fetch(url.toString(), {
      method: 'DELETE',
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
      { detail: error.message || 'Failed to clear items' },
      { status: 500 }
    )
  }
}

