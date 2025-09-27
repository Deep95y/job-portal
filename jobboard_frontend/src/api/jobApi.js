import { apiClient } from './apiClient'

export const jobApi = {
  // Job listings
  getJobs: (params = {}) => apiClient.get('/jobs/', { params }),
  getJob: (id) => apiClient.get(`/jobs/${id}/`),
  createJob: (jobData) => apiClient.post('/jobs/', jobData),
  updateJob: (id, jobData) => apiClient.put(`/jobs/${id}/`, jobData),
  deleteJob: (id) => apiClient.delete(`/jobs/${id}/`),
  
  // Job search and filtering
  searchJobs: (query, filters = {}) => apiClient.get('/jobs/search/', { 
    params: { q: query, ...filters } 
  }),
  getRecommendedJobs: () => apiClient.get('/jobs/recommended/'),
  
  // Job applications
  applyToJob: (jobId, applicationData) => apiClient.post(`/jobs/${jobId}/apply/`, applicationData),
  getApplications: (params = {}) => apiClient.get('/applications/', { params }),
  getApplication: (id) => apiClient.get(`/applications/${id}/`),
  updateApplication: (id, applicationData) => apiClient.put(`/applications/${id}/`, applicationData),
  withdrawApplication: (id) => apiClient.post(`/applications/${id}/withdraw/`),
  
  // Company jobs (for recruiters)
  getCompanyJobs: (companyId) => apiClient.get(`/companies/${companyId}/jobs/`),
  getMyPostedJobs: () => apiClient.get('/jobs/my-posted/'),
  
  // Job statistics
  getJobStats: (jobId) => apiClient.get(`/jobs/${jobId}/stats/`),
  getApplicationStats: () => apiClient.get('/applications/stats/'),
}
