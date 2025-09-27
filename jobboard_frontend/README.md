# JobBoard Frontend

A modern React-based frontend for the JobBoard application, featuring AI-powered job matching, skill-based recommendations, and an intuitive user interface.

## 🚀 Features

- **AI-Powered Job Matching**: Intelligent skill matching using NLP and machine learning
- **Responsive Design**: Mobile-first design with Tailwind CSS
- **Dark/Light Theme**: Toggle between themes with persistent preferences
- **Authentication**: Secure user authentication with JWT tokens
- **Role-Based Access**: Different interfaces for candidates and recruiters
- **Real-time Updates**: Live notifications and status updates
- **Modern UI/UX**: Clean, intuitive interface with smooth animations

## 🛠️ Tech Stack

- **React 18** - Modern React with hooks and functional components
- **Vite** - Fast build tool and development server
- **Tailwind CSS** - Utility-first CSS framework
- **React Router** - Client-side routing
- **Axios** - HTTP client for API calls
- **React Hook Form** - Form handling and validation
- **React Hot Toast** - Toast notifications
- **Lucide React** - Beautiful icons
- **Context API** - State management

## 📁 Project Structure

```
src/
├── api/                    # API layer (Axios calls)
│   ├── apiClient.js       # Main API client configuration
│   ├── authApi.js         # Authentication API endpoints
│   ├── jobApi.js          # Job-related API endpoints
│   ├── applicationApi.js  # Application API endpoints
│   └── userApi.js         # User profile API endpoints
├── assets/                 # Static assets (images, icons)
├── components/             # Reusable UI components
│   ├── Navbar.jsx         # Main navigation bar
│   ├── Footer.jsx         # Footer component
│   ├── JobCard.jsx        # Job listing card
│   └── ProtectedRoute.jsx # Route protection wrapper
├── contexts/               # Global state management
│   ├── AuthContext.jsx    # Authentication context
│   └── ThemeContext.jsx   # Theme management context
├── hooks/                  # Custom React hooks
│   ├── useAuth.js         # Authentication hook
│   └── useFetch.js        # Data fetching hook
├── layouts/                # Page layouts
│   ├── AuthLayout.jsx     # Authentication page layout
│   └── DashboardLayout.jsx # Dashboard page layout
├── pages/                  # Route-based pages
│   ├── Home.jsx           # Landing page
│   ├── Dashboard.jsx      # Main dashboard
│   ├── auth/              # Authentication pages
│   ├── jobs/              # Job-related pages
│   ├── candidates/        # Candidate-specific pages
│   └── recruiters/        # Recruiter-specific pages
├── routes/                 # Routing configuration
│   └── AppRoutes.jsx      # Main route definitions
├── services/               # Helper services
│   ├── authService.js     # Authentication service
│   └── notificationService.js # Toast notifications
├── styles/                 # Global styles
│   └── globals.css        # Tailwind CSS and custom styles
├── App.jsx                 # Main app component
└── index.jsx              # Application entry point
```

## 🚀 Getting Started

### Prerequisites

- Node.js 16+ 
- npm or yarn
- Backend API running (Django backend)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd jobboard_frontend
   ```

2. **Install dependencies**
   ```bash
   npm install
   # or
   yarn install
   ```

3. **Environment Configuration**
   Create a `.env` file in the root directory:
   ```env
   VITE_API_BASE_URL=http://localhost:8000/api
   VITE_APP_NAME=JobBoard
   ```

4. **Start development server**
   ```bash
   npm run dev
   # or
   yarn dev
   ```

5. **Open your browser**
   Navigate to `http://localhost:3000`

## 🔧 Configuration

### Vite Configuration
The project uses Vite for fast development and building. The configuration includes:
- React plugin
- API proxy to Django backend
- Port configuration (3000)

### Tailwind CSS
Custom Tailwind configuration with:
- Extended color palette
- Custom component classes
- Dark mode support

### API Configuration
- Base URL configuration
- Request/response interceptors
- Authentication token handling
- Error handling and retry logic

## 📱 Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run preview` - Preview production build
- `npm run lint` - Run ESLint

## 🎨 UI Components

### Design System
- **Colors**: Primary (blue), Secondary (gray), Success (green), Warning (yellow), Error (red)
- **Typography**: Inter font family with consistent sizing
- **Spacing**: 4px grid system using Tailwind spacing utilities
- **Shadows**: Subtle shadows with hover effects

### Component Library
- **Buttons**: Primary, secondary, outline variants
- **Forms**: Input fields, validation, error states
- **Cards**: Job cards, profile cards, dashboard widgets
- **Navigation**: Sidebar, top bar, breadcrumbs

## 🔐 Authentication

### User Types
- **Candidates**: Job seekers with profiles and applications
- **Recruiters**: Employers posting jobs and reviewing applications

### Features
- JWT token-based authentication
- Automatic token refresh
- Protected routes with role-based access
- Persistent login state

## 📊 State Management

### Context API
- **AuthContext**: User authentication and profile data
- **ThemeContext**: Dark/light mode preferences

### Custom Hooks
- **useAuth**: Authentication state and methods
- **useFetch**: Data fetching with loading states

## 🌐 API Integration

### Endpoints
- Authentication: `/api/users/`
- Jobs: `/api/jobs/`
- Applications: `/api/applications/`
- User Profiles: `/api/users/`

### Features
- Automatic authentication headers
- Request/response interceptors
- Error handling and user feedback
- Loading states and optimistic updates

## 🎯 Key Features

### For Candidates
- **Smart Job Matching**: AI-powered job recommendations
- **Profile Management**: Comprehensive candidate profiles
- **Application Tracking**: Monitor application status
- **Skill Assessment**: Skill matching and scoring

### For Recruiters
- **Job Posting**: Easy job creation and management
- **Candidate Search**: Find qualified candidates
- **Application Review**: Streamlined application process
- **Analytics**: Job performance metrics

## 🚀 Deployment

### Build for Production
```bash
npm run build
```

### Environment Variables
Set production environment variables:
```env
VITE_API_BASE_URL=https://your-api-domain.com/api
VITE_APP_NAME=JobBoard
```

### Static Hosting
The built application can be deployed to:
- Vercel
- Netlify
- AWS S3
- Any static hosting service

## 🔧 Development

### Code Style
- ESLint configuration for code quality
- Prettier for code formatting
- Consistent naming conventions
- Component-based architecture

### Testing
- Unit tests for utilities and hooks
- Component testing with React Testing Library
- Integration tests for API calls

### Performance
- Code splitting with React Router
- Lazy loading of components
- Optimized bundle size
- Image optimization

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🆘 Support

For support and questions:
- Create an issue in the repository
- Check the documentation
- Contact the development team

## 🔮 Roadmap

- **Real-time Chat**: Candidate-recruiter communication
- **Advanced Analytics**: Detailed job and application insights
- **Mobile App**: React Native mobile application
- **AI Enhancements**: Improved matching algorithms
- **Integration**: Third-party service integrations

---

Built with ❤️ using modern web technologies
