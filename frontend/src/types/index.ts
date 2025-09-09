// API Types
export interface Prompt {
  id: string
  text: string
  status: 'pending' | 'completed' | 'error'
  created_at: string
  updated_at?: string
}

export interface PromptCreate {
  text: string
  warmup_mode?: 'off' | 'light' | 'full'
}

export interface Session {
  id: string
  prompt_id: string
  stage: 'warmup' | 'scraping' | 'validation'
  status: 'pending' | 'completed' | 'failed'
  timestamp: string
  log: string[]
}

export interface Pin {
  id: string
  prompt_id: string
  image_url: string
  pin_url: string
  title: string
  description: string
  match_score: number
  status: 'approved' | 'disqualified'
  ai_explanation: string
  metadata: Record<string, any>
}

export interface PinStats {
  total_pins: number
  approved_pins: number
  disqualified_pins: number
  average_score: number
  min_score: number
  max_score: number
  score_distribution: Record<string, number>
}

// WebSocket Types
export interface WebSocketMessage {
  type: 'progress_update' | 'session_data' | 'error' | 'completion' | 'ping' | 'pong'
  session_id?: string
  stage?: string
  status?: string
  message?: string
  data?: any
  error?: string
  error_code?: string
  timestamp: number
}

// UI Types
export interface ProgressStage {
  stage: 'warmup' | 'scraping' | 'validation'
  status: 'pending' | 'completed' | 'failed'
  progress: number
  message: string
  logs: string[]
}

export interface FilterOptions {
  status?: 'approved' | 'disqualified'
  min_score?: number
  max_score?: number
  sort_by?: 'match_score' | 'created_at'
  sort_order?: 'asc' | 'desc'
}

export interface PaginationOptions {
  page: number
  limit: number
  total: number
}

// API Response Types
export interface ApiResponse<T> {
  data: T
  message?: string
  error?: string
}

export interface PaginatedResponse<T> {
  items: T[]
  pagination: {
    page: number
    limit: number
    total: number
    pages: number
  }
}
