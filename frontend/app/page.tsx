'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useCompanyStore } from '@/lib/store/companyStore'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { ShoppingCart } from 'lucide-react'

export default function HomePage() {
  const router = useRouter()
  const { companyId, setCompanyId } = useCompanyStore()
  const [inputCompanyId, setInputCompanyId] = useState('')
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  useEffect(() => {
    // If company ID is already set, redirect to POS
    if (companyId) {
      router.push('/pos')
    }
  }, [companyId, router])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')

    if (!inputCompanyId.trim()) {
      setError('Company ID is required')
      return
    }

    setIsLoading(true)
    try {
      // Set company ID in store (will persist to localStorage)
      setCompanyId(inputCompanyId.trim())
      // Redirect will happen via useEffect
      router.push('/pos')
    } catch (err) {
      setError('Failed to set company ID. Please try again.')
      setIsLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-primary-50 to-primary-100 px-4">
      <div className="w-full max-w-md">
        <div className="bg-white rounded-2xl shadow-xl p-8">
          {/* Logo/Header */}
          <div className="text-center mb-8">
            <div className="inline-flex items-center justify-center w-16 h-16 bg-primary-600 rounded-full mb-4">
              <ShoppingCart className="w-8 h-8 text-white" />
            </div>
            <h1 className="text-3xl font-bold text-gray-900 mb-2">
              QBO POS
            </h1>
            <p className="text-gray-600">
              Point of Sale System
            </p>
          </div>

          {/* Company ID Form */}
          <form onSubmit={handleSubmit} className="space-y-6">
            <Input
              label="Company ID"
              placeholder="Enter your company ID (e.g., demo-company-1)"
              value={inputCompanyId}
              onChange={(e) => {
                setInputCompanyId(e.target.value)
                setError('')
              }}
              error={error}
              disabled={isLoading}
              autoFocus
            />

            <Button
              type="submit"
              className="w-full"
              disabled={isLoading}
              size="lg"
            >
              {isLoading ? 'Loading...' : 'Continue to POS'}
            </Button>
          </form>

          {/* Info */}
          <div className="mt-6 text-center">
            <p className="text-sm text-gray-500">
              This ID identifies your company in the system
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

