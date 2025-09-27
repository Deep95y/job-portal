import React from 'react'
import { Link } from 'react-router-dom'
import { MapPin, Building, Clock, DollarSign, Star, Briefcase } from 'lucide-react'

const JobCard = ({ job }) => {
  const {
    id,
    title,
    company_name,
    location,
    job_type,
    salary_min,
    salary_max,
    experience_level,
    skills,
    match_score,
    posted_date,
    is_featured
  } = job

  const formatSalary = (min, max) => {
    if (!min && !max) return 'Salary not specified'
    if (min && max) return `$${min.toLocaleString()} - $${max.toLocaleString()}`
    if (min) return `From $${min.toLocaleString()}`
    if (max) return `Up to $${max.toLocaleString()}`
  }

  const formatDate = (dateString) => {
    const date = new Date(dateString)
    const now = new Date()
    const diffTime = Math.abs(now - date)
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24))
    
    if (diffDays === 1) return 'Today'
    if (diffDays === 2) return 'Yesterday'
    if (diffDays < 7) return `${diffDays - 1} days ago`
    if (diffDays < 30) return `${Math.floor((diffDays - 1) / 7)} weeks ago`
    return date.toLocaleDateString()
  }

  const getExperienceColor = (level) => {
    const colors = {
      'entry': 'bg-green-100 text-green-800 dark:bg-green-900/20 dark:text-green-400',
      'mid': 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/20 dark:text-yellow-400',
      'senior': 'bg-orange-100 text-orange-800 dark:bg-orange-900/20 dark:text-orange-400',
      'lead': 'bg-red-100 text-red-800 dark:bg-red-900/20 dark:text-red-400'
    }
    return colors[level] || colors['mid']
  }

  const getJobTypeColor = (type) => {
    const colors = {
      'full-time': 'bg-blue-100 text-blue-800 dark:bg-blue-900/20 dark:text-blue-400',
      'part-time': 'bg-purple-100 text-purple-800 dark:bg-purple-900/20 dark:text-purple-400',
      'contract': 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900/20 dark:text-indigo-400',
      'internship': 'bg-pink-100 text-pink-800 dark:bg-pink-900/20 dark:text-pink-400'
    }
    return colors[type] || colors['full-time']
  }

  return (
    <div className={`bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 hover:shadow-md transition-all duration-200 ${
      is_featured ? 'ring-2 ring-blue-500' : ''
    }`}>
      {/* Header */}
      <div className="p-6">
        <div className="flex items-start justify-between mb-4">
          <div className="flex-1">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white hover:text-blue-600 dark:hover:text-blue-400 transition-colors">
              <Link to={`/jobs/${id}`}>{title}</Link>
            </h3>
            <div className="flex items-center mt-1 text-sm text-gray-600 dark:text-gray-400">
              <Building className="h-4 w-4 mr-1" />
              {company_name}
            </div>
          </div>
          
          {/* Match Score */}
          {match_score && (
            <div className="flex items-center bg-green-100 dark:bg-green-900/20 text-green-800 dark:text-green-400 px-2 py-1 rounded-full text-sm font-medium">
              <Star className="h-3 w-3 mr-1" />
              {match_score}%
            </div>
          )}
        </div>

        {/* Job Details */}
        <div className="space-y-3">
          <div className="flex items-center text-sm text-gray-600 dark:text-gray-400">
            <MapPin className="h-4 w-4 mr-2" />
            {location}
          </div>
          
          <div className="flex items-center justify-between">
            <div className="flex items-center text-sm text-gray-600 dark:text-gray-400">
              <Clock className="h-4 w-4 mr-2" />
              {formatDate(posted_date)}
            </div>
            
            <div className="flex space-x-2">
              <span className={`px-2 py-1 rounded-full text-xs font-medium ${getJobTypeColor(job_type)}`}>
                {job_type.replace('-', ' ')}
              </span>
              <span className={`px-2 py-1 rounded-full text-xs font-medium ${getExperienceColor(experience_level)}`}>
                {experience_level}
              </span>
            </div>
          </div>

          {/* Salary */}
          <div className="flex items-center text-sm text-gray-600 dark:text-gray-400">
            <DollarSign className="h-4 w-4 mr-2" />
            {formatSalary(salary_min, salary_max)}
          </div>
        </div>

        {/* Skills */}
        {skills && skills.length > 0 && (
          <div className="mt-4">
            <div className="flex flex-wrap gap-2">
              {skills.slice(0, 3).map((skill, index) => (
                <span
                  key={index}
                  className="px-2 py-1 bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 text-xs rounded-md"
                >
                  {skill}
                </span>
              ))}
              {skills.length > 3 && (
                <span className="px-2 py-1 bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 text-xs rounded-md">
                  +{skills.length - 3} more
                </span>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="px-6 py-4 bg-gray-50 dark:bg-gray-700/50 border-t border-gray-200 dark:border-gray-600 rounded-b-lg">
        <div className="flex items-center justify-between">
          <Link
            to={`/jobs/${id}`}
            className="text-blue-600 hover:text-blue-700 dark:text-blue-400 dark:hover:text-blue-300 text-sm font-medium transition-colors"
          >
            View Details →
          </Link>
          
          <Link
            to={`/jobs/${id}/apply`}
            className="inline-flex items-center px-3 py-1.5 border border-transparent text-xs font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors"
          >
            <Briefcase className="h-3 w-3 mr-1" />
            Apply Now
          </Link>
        </div>
      </div>
    </div>
  )
}

export default JobCard
