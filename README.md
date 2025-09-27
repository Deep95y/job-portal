# Job Board Backend

A comprehensive job board backend built with Django and PostgreSQL, featuring AI-powered skill matching and resume parsing.

## Features

- *User Management*: Separate user types for candidates and companies
- *Job Postings*: Companies can create and manage job postings
- *Resume Parsing*: AI-powered resume parsing using NLP libraries
- *Skill Matching*: Intelligent matching between candidates and jobs
- *Application Management*: Complete application lifecycle management
- *Recommendations*: AI-generated job recommendations for candidates
- *Analytics*: Comprehensive statistics and analytics

## Technology Stack

- *Backend*: Django 4.2, Django REST Framework
- *Database*: PostgreSQL
- *NLP/AI*: spaCy, NLTK, scikit-learn
- *File Processing*: PyPDF2, python-docx
- *Authentication*: Django REST Framework Token Authentication

## Project Structure


jobboard_backend/
├── core/                        # Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── ...
├── users/                       # User management
│   ├── models/
│   ├── serializers/
│   ├── views/
│   ├── services/
│   └── repositories/
├── jobs/                        # Job postings and applications
│   ├── models/
│   ├── serializers/
│   ├── views/
│   ├── services/
│   ├── repositories/
│   └── utils/                   # AI/NLP utilities
├── tests/                       # Test files
├── requirements.txt
└── manage.py


## Installation

1. *Clone the repository*
   bash
   git clone <repository-url>
   cd jobboard_backend
   

2. *Create virtual environment*
   bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   

3. *Install dependencies*
   bash
   pip install -r requirements.txt
   

4. *Set up environment variables*
   Create a .env file in the root directory:
   env
   DB_NAME=jobboard_db
   DB_USER=postgres
   DB_PASSWORD=your_password
   DB_HOST=localhost
   DB_PORT=5432
   SECRET_KEY=your-secret-key-here
   DEBUG=True
   

5. *Set up PostgreSQL database*
   bash
   createdb jobboard_db
   

6. *Run migrations*
   bash
   python manage.py makemigrations
   python manage.py migrate
   

7. *Create superuser*
   bash
   python manage.py createsuperuser
   

8. *Download spaCy model (optional)*
   bash
   python -m spacy download en_core_web_sm
   

9. *Run the server*
   bash
   python manage.py runserver
   

## API Endpoints

### Authentication
- POST /api/auth/register/ - User registration
- POST /api/auth/login/ - User login
- POST /api/auth/logout/ - User logout
- GET /api/auth/profile/ - Get user profile
- PUT /api/auth/profile/ - Update user profile

### Jobs
- GET /api/jobs/ - List all active jobs
- POST /api/jobs/create/ - Create a new job (company only)
- GET /api/jobs/<slug>/ - Get job details
- PUT /api/jobs/<slug>/update/ - Update job (company only)
- POST /api/jobs/<slug>/apply/ - Apply for a job (candidate only)
- GET /api/jobs/search/ - Search jobs with filters
- GET /api/jobs/recommendations/ - Get job recommendations (candidate only)

### Skills
- GET /api/jobs/skills/ - List all skills
- POST /api/jobs/skills/create/ - Create a new skill (admin only)
- GET /api/jobs/skills/statistics/ - Get skill statistics
- GET /api/jobs/skills/popular/ - Get popular skills

### Candidates
- GET /api/jobs/candidates/ - Search candidates (company only)
- GET /api/jobs/candidates/profile/ - Get candidate profile
- POST /api/jobs/candidates/profile/create/ - Create candidate profile
- POST /api/jobs/candidates/profile/upload-resume/ - Upload resume
- GET /api/jobs/candidates/statistics/ - Get candidate statistics

### Applications
- GET /api/jobs/applications/ - List applications
- GET /api/jobs/applications/<id>/ - Get application details
- POST /api/jobs/applications/<id>/update-status/ - Update application status
- GET /api/jobs/applications/statistics/ - Get application statistics

## Key Features

### Resume Parsing
The system uses NLP libraries to extract information from resumes:
- Text extraction from PDF and DOCX files
- Skill extraction using keyword matching and NLP
- Experience and education information extraction
- Contact information parsing

### Skill Matching
Intelligent matching algorithm that considers:
- Required vs. preferred skills
- Experience level matching
- Education requirements
- Location preferences
- Salary expectations

### Job Recommendations
AI-powered recommendations based on:
- Skill compatibility
- Experience level alignment
- Location preferences
- Salary expectations
- Application history

## Testing

Run tests with:
bash
python manage.py test


## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## License

This project is licensed under the MIT License.