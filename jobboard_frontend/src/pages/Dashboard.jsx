import React from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { 
  Briefcase, 
  Building, 
  FileText, 
  TrendingUp, 
  Users, 
  Calendar,
  MapPin,
  DollarSign
} from 'lucide-react'

const Dashboard = () => {
  const { user, userType } = useAuth()

  const candidateStats = [
    { label: 'Applications', value: '12', icon: FileText, color: 'text-blue-600' },
    { label: 'Interviews', value: '3', icon: Calendar, color: 'text-green-600' },
    { label: 'Profile Views', value: '45', icon: Users, color: 'text-purple-600' },
    { label: 'Match Score', value: '87%', icon: TrendingUp, color: 'text-orange-600' }
  ]

  const recruiterStats = [
    { label: 'Posted Jobs', value: '8', icon: Briefcase, color: 'text-blue-600' },
    { label: 'Applications', value: '156', icon: FileText, color: 'text-green-600' },
    { label: 'Active Candidates', value: '89', icon: Users, color: 'text-purple-600' },
    { label: 'Hired', value: '12', icon: TrendingUp, color: 'text-orange-600' }
  ]

  const recentJobs = [
    {
      id: 1,
      title: 'Senior Software Engineer',
      company: 'TechCorp',
      location: 'San Francisco, CA',
      salary: '$120k - $180k',
      posted: '2 days ago',
      applications: 45
    },
    {
      id: 2,
      title: 'Product Manager',
      company: 'InnovateLab',
      location: 'New York, NY',
      salary: '$100k - $150k',
      posted: '1 week ago',
      applications: 32
    },
    {
      id: 3,
      title: 'UX Designer',
      company: 'DesignStudio',
      location: 'Remote',
      salary: '$80k - $120k',
      posted: '2 weeks ago',
      applications: 28
    }
  ]

  const recentApplications = [
    {
      id: 1,
      jobTitle: 'Frontend Developer',
      company: 'WebTech',
      status: 'Under Review',
      applied: '3 days ago',
      matchScore: 92
    },
    {
      id: 2,
      jobTitle: 'Data Scientist',
      company: 'DataCorp',
      status: 'Interview Scheduled',
      applied: '1 week ago',
      matchScore: 88
    },
    {
      id: 3,
      jobTitle: 'DevOps Engineer',
      company: 'CloudTech',
      status: 'Application Submitted',
      applied: '2 weeks ago',
      matchScore: 85
    }
  ]

  return (
    <div className="space-y-6">
      {/* Welcome Header */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
              Welcome back, {user?.full_name || user?.email}!
            </h1>
            <p className="text-gray-600 dark:text-gray-400 mt-1">
              Here's what's happening with your {userType === 'candidate' ? 'job search' : 'recruitment'} today.
            </p>
          </div>
          <div className="flex space-x-3">
            {userType === 'candidate' ? (
              <Link
                to="/jobs"
                className="btn-primary inline-flex items-center"
              >
                <Briefcase className="h-4 w-4 mr-2" />
                Find Jobs
              </Link>
            ) : (
              <Link
                to="/post-job"
                className="btn-primary inline-flex items-center"
              >
                <Building className="h-4 w-4 mr-2" />
                Post Job
              </Link>
            )}
          </div>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {(userType === 'candidate' ? candidateStats : recruiterStats).map((stat, index) => (
          <div key={index} className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
            <div className="flex items-center">
              <div className={`p-2 rounded-lg bg-gray-100 dark:bg-gray-700 ${stat.color}`}>
                <stat.icon className="h-6 w-6" />
              </div>
              <div className="ml-4">
                <p className="text-2xl font-bold text-gray-900 dark:text-white">{stat.value}</p>
                <p className="text-sm text-gray-600 dark:text-gray-400">{stat.label}</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Jobs (for candidates) or Posted Jobs (for recruiters) */}
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700">
          <div className="p-6 border-b border-gray-200 dark:border-gray-700">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
              {userType === 'candidate' ? 'Recent Job Matches' : 'Recently Posted Jobs'}
            </h2>
          </div>
          <div className="p-6">
            <div className="space-y-4">
              {recentJobs.map((job) => (
                <div key={job.id} className="flex items-center justify-between p-4 border border-gray-200 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors">
                  <div className="flex-1">
                    <h3 className="font-medium text-gray-900 dark:text-white">{job.title}</h3>
                    <div className="flex items-center text-sm text-gray-600 dark:text-gray-400 mt-1">
                      <Building className="h-4 w-4 mr-1" />
                      {job.company}
                    </div>
                    <div className="flex items-center text-sm text-gray-600 dark:text-gray-400 mt-1">
                      <MapPin className="h-4 w-4 mr-1" />
                      {job.location}
                    </div>
                    <div className="flex items-center text-sm text-gray-600 dark:text-gray-400 mt-1">
                      <DollarSign className="h-4 w-4 mr-1" />
                      {job.salary}
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-sm text-gray-500 dark:text-gray-400">{job.posted}</p>
                    {userType === 'recruiter' && (
                      <p className="text-sm text-blue-600 dark:text-blue-400 font-medium">
                        {job.applications} applications
                      </p>
                    )}
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-6">
              <Link
                to={userType === 'candidate' ? '/jobs' : '/my-jobs'}
                className="text-blue-600 hover:text-blue-700 dark:text-blue-400 dark:hover:text-blue-300 font-medium"
              >
                View all {userType === 'candidate' ? 'jobs' : 'posted jobs'} →
              </Link>
            </div>
          </div>
        </div>

        {/* Recent Applications (for candidates) or Recent Applications (for recruiters) */}
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700">
          <div className="p-6 border-b border-gray-200 dark:border-gray-700">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
              {userType === 'candidate' ? 'Recent Applications' : 'Recent Applications'}
            </h2>
          </div>
          <div className="p-6">
            <div className="space-y-4">
              {recentApplications.map((app) => (
                <div key={app.id} className="flex items-center justify-between p-4 border border-gray-200 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors">
                  <div className="flex-1">
                    <h3 className="font-medium text-gray-900 dark:text-white">{app.jobTitle}</h3>
                    <div className="flex items-center text-sm text-gray-600 dark:text-gray-400 mt-1">
                      <Building className="h-4 w-4 mr-1" />
                      {app.company}
                    </div>
                    <div className="flex items-center text-sm text-gray-600 dark:text-gray-400 mt-1">
                      <Calendar className="h-4 w-4 mr-1" />
                      Applied {app.applied}
                    </div>
                  </div>
                  <div className="text-right">
                    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                      app.status === 'Interview Scheduled' ? 'bg-green-100 text-green-800 dark:bg-green-900/20 dark:text-green-400' :
                      app.status === 'Under Review' ? 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/20 dark:text-yellow-400' :
                      'bg-blue-100 text-blue-800 dark:bg-blue-900/20 dark:text-blue-400'
                    }`}>
                      {app.status}
                    </span>
                    {userType === 'candidate' && (
                      <div className="mt-2 text-sm text-green-600 dark:text-green-400 font-medium">
                        {app.matchScore}% match
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-6">
              <Link
                to="/applications"
                className="text-blue-600 hover:text-blue-700 dark:text-blue-400 dark:hover:text-blue-300 font-medium"
              >
                View all applications →
              </Link>
            </div>
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Quick Actions</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {userType === 'candidate' ? (
            <>
              <Link
                to="/profile"
                className="flex items-center p-4 border border-gray-200 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
              >
                <Users className="h-5 w-5 text-blue-600 dark:text-blue-400 mr-3" />
                <span className="text-gray-900 dark:text-white">Update Profile</span>
              </Link>
              <Link
                to="/jobs"
                className="flex items-center p-4 border border-gray-200 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
              >
                <Briefcase className="h-5 w-5 text-green-600 dark:text-green-400 mr-3" />
                <span className="text-gray-900 dark:text-white">Browse Jobs</span>
              </Link>
              <Link
                to="/applications"
                className="flex items-center p-4 border border-gray-200 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
              >
                <FileText className="h-5 w-5 text-purple-600 dark:text-purple-400 mr-3" />
                <span className="text-gray-900 dark:text-white">Track Applications</span>
              </Link>
            </>
          ) : (
            <>
              <Link
                to="/post-job"
                className="flex items-center p-4 border border-gray-200 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
              >
                <Building className="h-5 w-5 text-blue-600 dark:text-blue-400 mr-3" />
                <span className="text-gray-900 dark:text-white">Post New Job</span>
              </Link>
              <Link
                to="/applications"
                className="flex items-center p-4 border border-gray-200 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
              >
                <FileText className="h-5 w-5 text-green-600 dark:text-green-400 mr-3" />
                <span className="text-gray-900 dark:text-white">Review Applications</span>
              </Link>
              <Link
                to="/company-profile"
                className="flex items-center p-4 border border-gray-200 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
              >
                <Users className="h-5 w-5 text-purple-600 dark:text-purple-400 mr-3" />
                <span className="text-gray-900 dark:text-white">Company Profile</span>
              </Link>
            </>
          )}
        </div>
      </div>
    </div>
  )
}

export default Dashboard
