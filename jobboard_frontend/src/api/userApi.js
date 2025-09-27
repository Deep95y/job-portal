import { apiClient } from './apiClient'

export const userApi = {
  // User management
  getUsers: (params = {}) => apiClient.get('/users/', { params }),
  getUser: (id) => apiClient.get(`/users/${id}/`),
  updateUser: (id, userData) => apiClient.put(`/users/${id}/`, userData),
  deleteUser: (id) => apiClient.delete(`/users/${id}/`),
  
  // User profiles
  getProfile: (id) => apiClient.get(`/users/${id}/profile/`),
  updateProfile: (id, profileData) => apiClient.put(`/users/${id}/profile/`, profileData),
  
  // Candidate profiles
  getCandidateProfile: (id) => apiClient.get(`/candidates/${id}/profile/`),
  updateCandidateProfile: (id, profileData) => apiClient.put(`/candidates/${id}/profile/`, profileData),
  uploadResume: (id, resumeFile) => {
    const formData = new FormData()
    formData.append('resume', resumeFile)
    return apiClient.post(`/candidates/${id}/upload-resume/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  
  // Company profiles
  getCompanyProfile: (id) => apiClient.get(`/companies/${id}/profile/`),
  updateCompanyProfile: (id, profileData) => apiClient.put(`/companies/${id}/profile/`, profileData),
  
  // Skills
  getUserSkills: (id) => apiClient.get(`/users/${id}/skills/`),
  addUserSkill: (id, skillData) => apiClient.post(`/users/${id}/skills/`, skillData),
  removeUserSkill: (id, skillId) => apiClient.delete(`/users/${id}/skills/${skillId}/`),
  
  // User preferences
  getUserPreferences: (id) => apiClient.get(`/users/${id}/preferences/`),
  updateUserPreferences: (id, preferences) => apiClient.put(`/users/${id}/preferences/`, preferences),
  
  // User verification
  verifyUser: (id) => apiClient.post(`/users/${id}/verify/`),
  getVerificationStatus: (id) => apiClient.get(`/users/${id}/verification-status/`),
}
