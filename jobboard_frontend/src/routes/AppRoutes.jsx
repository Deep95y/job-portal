import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import ProtectedRoute from '../components/ProtectedRoute'

// Public Pages
import Home from '../pages/Home'

// Auth Pages
import Login from '../pages/auth/Login'
import Register from '../pages/auth/Register'

// Protected Pages
import Dashboard from '../pages/Dashboard'
import JobList from '../pages/jobs/JobList'
import JobDetail from '../pages/jobs/JobDetail'
import ApplyJob from '../pages/jobs/ApplyJob'
import Profile from '../pages/candidates/Profile'
import Applications from '../pages/candidates/Applications'
import RecruiterDashboard from '../pages/recruiters/Dashboard'
import PostJob from '../pages/recruiters/PostJob'

// Layouts
import DashboardLayout from '../layouts/DashboardLayout'

const AppRoutes = () => {
  const { isAuthenticated, isLoading } = useAuth()

  // Show loading spinner while checking authentication
  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-900">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600 dark:text-gray-400">Loading...</p>
        </div>
      </div>
    )
  }

  return (
    <Routes>
      {/* Public Routes */}
      <Route path="/" element={<Home />} />
      <Route path="/login" element={
        isAuthenticated ? <Navigate to="/dashboard" replace /> : <Login />
      } />
      <Route path="/register" element={
        isAuthenticated ? <Navigate to="/dashboard" replace /> : <Register />
      } />

      {/* Protected Routes - Wrapped in DashboardLayout */}
      <Route path="/dashboard" element={
        <ProtectedRoute>
          <DashboardLayout>
            <Dashboard />
          </DashboardLayout>
        </ProtectedRoute>
      } />

      {/* Job Routes */}
      <Route path="/jobs" element={
        <ProtectedRoute>
          <DashboardLayout>
            <JobList />
          </DashboardLayout>
        </ProtectedRoute>
      } />
      <Route path="/jobs/:id" element={
        <ProtectedRoute>
          <DashboardLayout>
            <JobDetail />
          </DashboardLayout>
        </ProtectedRoute>
      } />
      <Route path="/jobs/:id/apply" element={
        <ProtectedRoute allowedUserTypes={['candidate']}>
          <DashboardLayout>
            <ApplyJob />
          </DashboardLayout>
        </ProtectedRoute>
      } />

      {/* Candidate Routes */}
      <Route path="/profile" element={
        <ProtectedRoute allowedUserTypes={['candidate']}>
          <DashboardLayout>
            <Profile />
          </DashboardLayout>
        </ProtectedRoute>
      } />
      <Route path="/applications" element={
        <ProtectedRoute allowedUserTypes={['candidate']}>
          <DashboardLayout>
            <Applications />
          </DashboardLayout>
        </ProtectedRoute>
      } />

      {/* Recruiter Routes */}
      <Route path="/recruiter/dashboard" element={
        <ProtectedRoute allowedUserTypes={['recruiter']}>
          <DashboardLayout>
            <RecruiterDashboard />
          </DashboardLayout>
        </ProtectedRoute>
      } />
      <Route path="/post-job" element={
        <ProtectedRoute allowedUserTypes={['recruiter']}>
          <DashboardLayout>
            <PostJob />
          </DashboardLayout>
        </ProtectedRoute>
      } />

      {/* Catch all route - redirect to home */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default AppRoutes
