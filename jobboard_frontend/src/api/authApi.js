import { apiClient } from './apiClient'

export const authApi = {
  // User authentication
  login: (credentials) => apiClient.post('/users/login/', credentials),
  register: (userData) => apiClient.post('/users/register/', userData),
  logout: () => apiClient.post('/users/logout/'),
  
  // User profile
  getCurrentUser: () => apiClient.get('/users/profile/'),
  updateProfile: (profileData) => apiClient.put('/users/profile/', profileData),
  changePassword: (passwordData) => apiClient.post('/users/change-password/', passwordData),
  
  // Password reset
  forgotPassword: (email) => apiClient.post('/users/forgot-password/', { email }),
  resetPassword: (token, password) => apiClient.post('/users/reset-password/', { token, password }),
  
  // Email verification
  verifyEmail: (token) => apiClient.post('/users/verify-email/', { token }),
  resendVerification: () => apiClient.post('/users/resend-verification/'),
  
  // Refresh token
  refreshToken: () => apiClient.post('/users/refresh-token/'),
}
