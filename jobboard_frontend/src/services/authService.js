import { authApi } from '../api/authApi'

const TOKEN_KEY = 'jobboard_token'
const USER_KEY = 'jobboard_user'

class AuthService {
  setToken(token) {
    localStorage.setItem(TOKEN_KEY, token)
  }

  getToken() {
    return localStorage.getItem(TOKEN_KEY)
  }

  removeToken() {
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
  }

  setUser(user) {
    localStorage.setItem(USER_KEY, JSON.stringify(user))
  }

  getUser() {
    const user = localStorage.getItem(USER_KEY)
    return user ? JSON.parse(user) : null
  }

  async login(credentials) {
    try {
      const response = await authApi.login(credentials)
      const { token, user } = response.data
      
      this.setToken(token)
      this.setUser(user)
      
      return { token, user }
    } catch (error) {
      throw new Error(error.response?.data?.message || 'Login failed')
    }
  }

  async register(userData) {
    try {
      const response = await authApi.register(userData)
      const { token, user } = response.data
      
      this.setToken(token)
      this.setUser(user)
      
      return { token, user }
    } catch (error) {
      throw new Error(error.response?.data?.message || 'Registration failed')
    }
  }

  async getCurrentUser() {
    try {
      const response = await authApi.getCurrentUser()
      const user = response.data
      this.setUser(user)
      return user
    } catch (error) {
      this.removeToken()
      throw new Error('Failed to get current user')
    }
  }

  async updateProfile(profileData) {
    try {
      const response = await authApi.updateProfile(profileData)
      const user = response.data
      this.setUser(user)
      return user
    } catch (error) {
      throw new Error(error.response?.data?.message || 'Profile update failed')
    }
  }

  async changePassword(passwordData) {
    try {
      await authApi.changePassword(passwordData)
      return true
    } catch (error) {
      throw new Error(error.response?.data?.message || 'Password change failed')
    }
  }

  isAuthenticated() {
    return !!this.getToken()
  }
}

export const authService = new AuthService()
