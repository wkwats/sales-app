import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'
import { STORAGE_KEYS } from '@/lib/utils/constants'

interface CompanyStore {
  companyId: string | null
  setCompanyId: (id: string) => void
  clearCompanyId: () => void
}

export const useCompanyStore = create<CompanyStore>()(
  persist(
    (set) => ({
      companyId: null,
      setCompanyId: (id: string) => set({ companyId: id }),
      clearCompanyId: () => set({ companyId: null }),
    }),
    {
      name: STORAGE_KEYS.COMPANY_ID,
      storage: createJSONStorage(() =>
        typeof window !== 'undefined' ? localStorage : {
          getItem: () => null,
          setItem: () => {},
          removeItem: () => {},
        }
      ),
    }
  )
)

