import axios, { AxiosInstance, AxiosError } from 'axios'
import { API_BASE_URL } from '@/lib/utils/constants'

class ApiClient {
  private client: AxiosInstance

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
      timeout: 30000,
    })

    // Request interceptor to add company ID header
    this.client.interceptors.request.use(
      (config) => {
        const companyId = this.getCompanyId()
        if (companyId) {
          config.headers['X-Company-Id'] = companyId
        }
        return config
      },
      (error) => {
        return Promise.reject(error)
      }
    )

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        if (error.response) {
          // Server responded with error
          const message =
            (error.response.data as any)?.detail ||
            error.message ||
            'An error occurred'
          return Promise.reject(new Error(message))
        } else if (error.request) {
          // Request made but no response
          return Promise.reject(
            new Error('Network error. Please check your connection.')
          )
        } else {
          // Something else happened
          return Promise.reject(error)
        }
      }
    )
  }

  private getCompanyId(): string | null {
    if (typeof window === 'undefined') return null
    return localStorage.getItem('qbo_pos_company_id')
  }

  get instance(): AxiosInstance {
    return this.client
  }
}

export const apiClient = new ApiClient().instance

