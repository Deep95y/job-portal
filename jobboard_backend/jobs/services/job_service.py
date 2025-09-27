from django.contrib.auth import get_user_model
from django.db.models import Count, Avg, Q
from django.utils import timezone
from datetime import timedelta
from typing import List, Dict, Any

from ..models import Job, Application
from ..repositories import JobRepository
from ..utils import JobMatcher

User = get_user_model()


class JobService:
    """
    Service class for job-related business logic
    """
    
    def __init__(self):
        self.job_repository = JobRepository()
        self.matcher = JobMatcher()
    
    def create_job(self, company: User, job_data: Dict[str, Any]) -> Job:
        """
        Create a new job posting
        """
        if not company.is_company:
            raise ValueError("Only companies can create jobs")
        
        # Set default values
        job_data['company'] = company
        job_data['status'] = 'draft'  # Start as draft
        
        job = self.job_repository.create_job(job_data)
        return job
    
    def update_job(self, job: Job, job_data: Dict[str, Any]) -> Job:
        """
        Update an existing job
        """
        return self.job_repository.update_job(job, job_data)
    
    def publish_job(self, job: Job) -> Job:
        """
        Publish a job (change status from draft to active)
        """
        if job.status != 'draft':
            raise ValueError("Only draft jobs can be published")
        
        job.status = 'active'
        job.posted_at = timezone.now()
        job.save()
        
        return job
    
    def close_job(self, job: Job) -> Job:
        """
        Close a job posting
        """
        job.status = 'closed'
        job.save()
        return job
    
    def get_job_statistics(self, company: User) -> Dict[str, Any]:
        """
        Get job statistics for a company
        """
        jobs = Job.objects.filter(company=company)
        
        stats = {
            'total_jobs': jobs.count(),
            'active_jobs': jobs.filter(status='active').count(),
            'draft_jobs': jobs.filter(status='draft').count(),
            'closed_jobs': jobs.filter(status='closed').count(),
            'total_applications': Application.objects.filter(job__company=company).count(),
            'average_applications_per_job': 0,
            'jobs_by_type': {},
            'jobs_by_experience_level': {},
            'recent_jobs': []
        }
        
        # Calculate average applications per job
        if stats['total_jobs'] > 0:
            stats['average_applications_per_job'] = stats['total_applications'] / stats['total_jobs']
        
        # Jobs by type
        for job_type, _ in Job.JOB_TYPES:
            count = jobs.filter(job_type=job_type).count()
            stats['jobs_by_type'][job_type] = count
        
        # Jobs by experience level
        for exp_level, _ in Job.EXPERIENCE_LEVELS:
            count = jobs.filter(experience_level=exp_level).count()
            stats['jobs_by_experience_level'][exp_level] = count
        
        # Recent jobs (last 30 days)
        recent_cutoff = timezone.now() - timedelta(days=30)
        recent_jobs = jobs.filter(posted_at__gte=recent_cutoff).order_by('-posted_at')[:5]
        stats['recent_jobs'] = [
            {
                'id': job.id,
                'title': job.title,
                'status': job.status,
                'applications_count': job.application_count,
                'posted_at': job.posted_at
            }
            for job in recent_jobs
        ]
        
        return stats
    
    def get_job_recommendations_for_candidate(self, candidate: User, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get job recommendations for a candidate
        """
        if not candidate.is_candidate:
            raise ValueError("Only candidates can get job recommendations")
        
        recommendations = self.matcher.get_job_recommendations(candidate, limit)
        
        return [
            {
                'job': rec['job'],
                'match_score': rec['match_score'],
                'match_details': rec['match_details']
            }
            for rec in recommendations
        ]
    
    def get_candidate_recommendations_for_job(self, job: Job, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get candidate recommendations for a job
        """
        recommendations = self.matcher.get_candidate_recommendations(job, limit)
        
        return [
            {
                'candidate': rec['candidate'],
                'match_score': rec['match_score'],
                'match_details': rec['match_details']
            }
            for rec in recommendations
        ]
    
    def search_jobs(self, search_params: Dict[str, Any]) -> List[Job]:
        """
        Search jobs with various filters
        """
        queryset = Job.objects.filter(status='active').select_related('company')
        
        # Text search
        if search_params.get('query'):
            query = search_params['query']
            queryset = queryset.filter(
                Q(title__icontains=query) |
                Q(description__icontains=query) |
                Q(company__company_name__icontains=query)
            )
        
        # Location filter
        if search_params.get('location'):
            queryset = queryset.filter(location__icontains=search_params['location'])
        
        # Job type filter
        if search_params.get('job_type'):
            queryset = queryset.filter(job_type=search_params['job_type'])
        
        # Work model filter
        if search_params.get('work_model'):
            queryset = queryset.filter(work_model=search_params['work_model'])
        
        # Experience level filter
        if search_params.get('experience_level'):
            queryset = queryset.filter(experience_level=search_params['experience_level'])
        
        # Salary range filter
        if search_params.get('salary_min'):
            queryset = queryset.filter(salary_max__gte=search_params['salary_min'])
        if search_params.get('salary_max'):
            queryset = queryset.filter(salary_min__lte=search_params['salary_max'])
        
        # Skills filter
        if search_params.get('skills'):
            for skill in search_params['skills']:
                queryset = queryset.filter(required_skills__skill__name__icontains=skill)
        
        # Company filter
        if search_params.get('company'):
            queryset = queryset.filter(company__company_name__icontains=search_params['company'])
        
        # Posted within days filter
        if search_params.get('posted_within_days'):
            cutoff_date = timezone.now() - timedelta(days=search_params['posted_within_days'])
            queryset = queryset.filter(posted_at__gte=cutoff_date)
        
        return list(queryset.order_by('-posted_at'))
    
    def get_trending_jobs(self, limit: int = 10) -> List[Job]:
        """
        Get trending jobs (most applications in last 7 days)
        """
        cutoff_date = timezone.now() - timedelta(days=7)
        
        trending_jobs = Job.objects.filter(
            status='active',
            applications__applied_at__gte=cutoff_date
        ).annotate(
            recent_applications=Count('applications', filter=Q(applications__applied_at__gte=cutoff_date))
        ).order_by('-recent_applications', '-posted_at')[:limit]
        
        return list(trending_jobs)
    
    def get_similar_jobs(self, job: Job, limit: int = 5) -> List[Job]:
        """
        Get jobs similar to the given job
        """
        # Find jobs with similar skills
        job_skills = job.required_skills.values_list('skill__name', flat=True)
        
        similar_jobs = Job.objects.filter(
            status='active',
            required_skills__skill__name__in=job_skills
        ).exclude(id=job.id).annotate(
            skill_match_count=Count('required_skills', filter=Q(required_skills__skill__name__in=job_skills))
        ).order_by('-skill_match_count', '-posted_at')[:limit]
        
        return list(similar_jobs)
    
    def get_job_analytics(self, job: Job) -> Dict[str, Any]:
        """
        Get analytics for a specific job
        """
        applications = Application.objects.filter(job=job)
        
        analytics = {
            'total_applications': applications.count(),
            'applications_by_status': {},
            'average_match_score': 0,
            'applications_by_day': {},
            'top_candidates': [],
            'skill_match_breakdown': {}
        }
        
        # Applications by status
        for status_choice in Application.STATUS_CHOICES:
            count = applications.filter(status=status_choice[0]).count()
            analytics['applications_by_status'][status_choice[1]] = count
        
        # Average match score
        avg_score = applications.aggregate(avg_score=Avg('match_score'))['avg_score']
        analytics['average_match_score'] = round(avg_score, 2) if avg_score else 0
        
        # Top candidates by match score
        top_candidates = applications.order_by('-match_score')[:5]
        analytics['top_candidates'] = [
            {
                'candidate_name': app.candidate.get_full_name(),
                'match_score': app.match_score,
                'status': app.status,
                'applied_at': app.applied_at
            }
            for app in top_candidates
        ]
        
        return analytics
    
    def expire_old_jobs(self) -> int:
        """
        Expire jobs that have passed their expiration date
        """
        now = timezone.now()
        expired_jobs = Job.objects.filter(
            status='active',
            expires_at__lt=now
        )
        
        count = expired_jobs.count()
        expired_jobs.update(status='expired')
        
        return count
