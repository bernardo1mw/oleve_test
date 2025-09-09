import axios, { AxiosInstance, AxiosResponse } from 'axios'
import { toast } from 'react-hot-toast'
import {
  Prompt,
  PromptCreate,
  Session,
  Pin,
  PinStats,
  FilterOptions,
  PaginationOptions,
} from '@/types'

// Create axios instance
const api: AxiosInstance = axios.create({
  baseURL: (import.meta as any).env?.VITE_API_URL || 'http://localhost:8000',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor
api.interceptors.request.use(
  (config) => {
    // Add any auth headers here if needed
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response interceptor
api.interceptors.response.use(
  (response: AxiosResponse) => {
    return response
  },
  (error) => {
    const message = error.response?.data?.message || error.message || 'Erro desconhecido'
    
    // Show error toast for non-401 errors
    if (error.response?.status !== 401) {
      toast.error(message)
    }
    
    return Promise.reject(error)
  }
)

// Prompt API
export const promptApi = {
  // Create new prompt
  create: async (data: PromptCreate): Promise<Prompt> => {
    const response = await api.post('/api/v1/prompts/', data)
    // Handle both direct object response and object with data property
    return response.data.data || response.data
  },

  // Get prompt by ID
  get: async (id: string): Promise<Prompt> => {
    const response = await api.get(`/api/v1/prompts/${id}`)
    // Handle both direct object response and object with data property
    return response.data.data || response.data
  },

  // List prompts
  list: async (params?: { skip?: number; limit?: number; status?: string }): Promise<Prompt[]> => {
    const response = await api.get('/api/v1/prompts/', { params })
    return response.data
  },

  // Delete prompt
  delete: async (id: string): Promise<void> => {
    await api.delete(`/api/v1/prompts/${id}`)
  },
}

// Session API
export const sessionApi = {
  // Get session by ID
  get: async (id: string): Promise<Session> => {
    const response = await api.get(`/api/v1/sessions/${id}`)
    return response.data
  },

  // Get sessions by prompt
  getByPrompt: async (promptId: string): Promise<Session[]> => {
    const response = await api.get(`/api/v1/sessions/prompt/${promptId}`)
    console.log('API Response:', response.data)
    console.log('API Response type:', typeof response.data)
    console.log('Is array:', Array.isArray(response.data))
    
    // Handle both direct array response and object with sessions property
    const result = Array.isArray(response.data) ? response.data : response.data.sessions || []
    console.log('Processed result:', result)
    console.log('Result type:', typeof result)
    console.log('Result is array:', Array.isArray(result))
    
    return result
  },

  // Get session logs
  getLogs: async (id: string, limit?: number): Promise<{ logs: string[]; total_logs: number }> => {
    const response = await api.get(`/api/v1/sessions/${id}/logs`, { params: { limit } })
    return response.data
  },
}

// Pin API
export const pinApi = {
  // Get pin by ID
  get: async (id: string): Promise<Pin> => {
    const response = await api.get(`/api/v1/pins/${id}`)
    return response.data
  },

  // Get pins by prompt with filters
  getByPrompt: async (
    promptId: string,
    filters?: FilterOptions,
    pagination?: PaginationOptions
  ): Promise<Pin[]> => {
    const params = {
      ...filters,
      skip: pagination ? (pagination.page - 1) * pagination.limit : 0,
      limit: pagination?.limit || 20,
    }
    
    const response = await api.get(`/api/v1/pins/prompt/${promptId}`, { params })
    return response.data
  },

  // Get approved pins
  getApproved: async (promptId: string, pagination?: PaginationOptions): Promise<Pin[]> => {
    const params = {
      skip: pagination ? (pagination.page - 1) * pagination.limit : 0,
      limit: pagination?.limit || 20,
    }
    
    const response = await api.get(`/api/v1/pins/prompt/${promptId}/approved`, { params })
    return response.data
  },

  // Get disqualified pins
  getDisqualified: async (promptId: string, pagination?: PaginationOptions): Promise<Pin[]> => {
    const params = {
      skip: pagination ? (pagination.page - 1) * pagination.limit : 0,
      limit: pagination?.limit || 20,
    }
    
    const response = await api.get(`/api/v1/pins/prompt/${promptId}/disqualified`, { params })
    return response.data
  },

  // Get pin statistics
  getStats: async (promptId: string): Promise<PinStats> => {
    const response = await api.get(`/api/v1/pins/prompt/${promptId}/stats`)
    return response.data
  },
}

// Health check
export const healthApi = {
  check: async (): Promise<{ status: string; timestamp: number; version: string }> => {
    const response = await api.get('/health')
    return response.data
  },
}

export default api
