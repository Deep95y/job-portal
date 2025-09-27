import { apiClient } from './apiClient'

export const applicationApi = {
  // Application management
  getApplications: (params = {}) => apiClient.get('/applications/', { params }),
  getApplication: (id) => apiClient.get(`/applications/${id}/`),
  createApplication: (applicationData) => apiClient.post('/applications/', applicationData),
  updateApplication: (id, applicationData) => apiClient.put(`/applications/${id}/`, applicationData),
  deleteApplication: (id) => apiClient.delete(`/applications/${id}/`),
  
  // Application actions
  withdrawApplication: (id) => apiClient.post(`/applications/${id}/withdraw/`),
  acceptApplication: (id) => apiClient.post(`/applications/${id}/accept/`),
  rejectApplication: (id, reason) => apiClient.post(`/applications/${id}/reject/`, { reason }),
  
  // Application status
  updateApplicationStatus: (id, status) => apiClient.patch(`/applications/${id}/status/`, { status }),
  
  // Candidate applications
  getMyApplications: () => apiClient.get('/applications/my-applications/'),
  getApplicationHistory: () => apiClient.get('/applications/history/'),
  
  // Recruiter applications
  getCompanyApplications: (companyId) => apiClient.get(`/companies/${companyId}/applications/`),
  getJobApplications: (jobId) => apiClient.get(`/jobs/${jobId}/applications/`),
  
  // Application analytics
  getApplicationStats: () => apiClient.get('/applications/stats/'),
  getApplicationTimeline: (id) => apiClient.get(`/applications/${id}/timeline/`),
}
