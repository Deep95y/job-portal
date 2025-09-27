import toast from 'react-hot-toast'

class NotificationService {
  success(message, options = {}) {
    return toast.success(message, {
      duration: 4000,
      position: 'top-right',
      style: {
        background: '#10b981',
        color: '#fff',
        border: '1px solid #059669',
      },
      ...options
    })
  }

  error(message, options = {}) {
    return toast.error(message, {
      duration: 5000,
      position: 'top-right',
      style: {
        background: '#ef4444',
        color: '#fff',
        border: '1px solid #dc2626',
      },
      ...options
    })
  }

  warning(message, options = {}) {
    return toast(message, {
      duration: 4000,
      position: 'top-right',
      icon: '⚠️',
      style: {
        background: '#f59e0b',
        color: '#fff',
        border: '1px solid #d97706',
      },
      ...options
    })
  }

  info(message, options = {}) {
    return toast(message, {
      duration: 4000,
      position: 'top-right',
      icon: 'ℹ️',
      style: {
        background: '#3b82f6',
        color: '#fff',
        border: '1px solid #2563eb',
      },
      ...options
    })
  }

  loading(message, options = {}) {
    return toast.loading(message, {
      position: 'top-right',
      style: {
        background: '#6b7280',
        color: '#fff',
        border: '1px solid #4b5563',
      },
      ...options
    })
  }

  dismiss(toastId) {
    toast.dismiss(toastId)
  }

  // Custom notification for job applications
  applicationSubmitted() {
    return this.success('Job application submitted successfully!')
  }

  applicationError() {
    return this.error('Failed to submit application. Please try again.')
  }

  profileUpdated() {
    return this.success('Profile updated successfully!')
  }

  profileError() {
    return this.error('Failed to update profile. Please try again.')
  }

  jobPosted() {
    return this.success('Job posted successfully!')
  }

  jobError() {
    return this.error('Failed to post job. Please try again.')
  }

  loginSuccess() {
    return this.success('Welcome back!')
  }

  loginError() {
    return this.error('Invalid credentials. Please try again.')
  }

  registerSuccess() {
    return this.success('Account created successfully! Welcome aboard!')
  }

  registerError() {
    return this.error('Registration failed. Please try again.')
  }
}

export const notificationService = new NotificationService()
