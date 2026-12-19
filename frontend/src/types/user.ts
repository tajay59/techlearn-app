export type Role = 'admin' | 'author' | 'editor' | 'viewer' | 'student'

export interface User {
  id: string
  username: string
  email: string
  full_name: string
  role: Role
  is_active: boolean
  created_at: string
  last_login: string | null
}

export interface AuthState {
  user: User | null
  accessToken: string | null
}
