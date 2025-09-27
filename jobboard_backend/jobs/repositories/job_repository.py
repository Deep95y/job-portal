from django.contrib.auth import get_user_model
from django.db.models import Q, Count, Avg
from typing import List, Optional, Dict, Any

from ..models import Job, JobSkill

User = get_user_model()


class JobRepository:
    """
    Repository class for job data access operations
    """
    
    def get_by_id(self, job_id: int) -> Optional[Job]:
        """
        Get job by ID
        """
        try:
            return Job.objects.get(id=job_id)
        except Job.DoesNotExist:
            return None
    
    def get_by_slug(self, slug: str) -> Optional[Job]:
        """
        Get job by slug
        """
        try:
            return Job.objects.get(slug=slug)
        except Job.DoesNotExist:
            return None
    
    def get_all_jobs(self, status: Optional[str] = None) -> List[Job]:
        """
        Get all jobs, optionally filtered by status
        """
        queryset = Job.objects.all()
        if status:
            queryset = queryset.filter(status=status)
        return list(queryset.select_related('company').order_by('-posted_at'))
    
    def get_active_jobs(self, limit: Optional[int] = None) -> List[Job]:
        """
        Get active jobs
        """
        queryset = Job.objects.filter(status='active').select_related('company')
        if limit:
            queryset = queryset[:limit]
        return list(queryset.order_by('-posted_at'))
    
    def get_jobs_by_company(self, company: User, status: Optional[str] = None) -> List[Job]:
        """
        Get jobs by company
        """
        queryset = Job.objects.filter(company=company)
        if status:
            queryset = queryset.filter(status=status)
        return list(queryset.order_by('-posted_at'))
    
    def search_jobs(self, query: str, filters: Optional[Dict[str, Any]] = None) -> List[Job]:
        """
        Search jobs with text query and filters
        """
        queryset = Job.objects.filter(status='active').select_related('company')
        
        # Text search
        if query:
            queryset = queryset.filter(
                Q(title__icontains=query) |
                Q(description__icontains=query) |
                Q(company__company_name__icontains=query)
            )
        
        # Apply filters
        if filters:
            if filters.get('location'):
                queryset = queryset.filter(location__icontains=filters['location'])
            
            if filters.get('job_type'):
                queryset = queryset.filter(job_type=filters['job_type'])
            
            if filters.get('work_model'):
                queryset = queryset.filter(work_model=filters['work_model'])
            
            if filters.get('experience_level'):
                queryset = queryset.filter(experience_level=filters['experience_level'])
            
            if filters.get('salary_min'):
                queryset = queryset.filter(salary_max__gte=filters['salary_min'])
            
            if filters.get('salary_max'):
                queryset = queryset.filter(salary_min__lte=filters['salary_max'])
            
            if filters.get('skills'):
                for skill in filters['skills']:
                    queryset = queryset.filter(required_skills__skill__name__icontains=skill)
        
        return list(queryset.order_by('-posted_at'))
    
    def get_jobs_by_skills(self, skills: List[str], limit: Optional[int] = None) -> List[Job]:
        """
        Get jobs that require specific skills
        """
        queryset = Job.objects.filter(
            status='active',
            required_skills__skill__name__in=skills
        ).distinct().select_related('company')
        
        if limit:
            queryset = queryset[:limit]
        
        return list(queryset.order_by('-posted_at'))
    
    def get_jobs_by_location(self, location: str, limit: Optional[int] = None) -> List[Job]:
        """
        Get jobs by location
        """
        queryset = Job.objects.filter(
            status='active',
            location__icontains=location
        ).select_related('company')
        
        if limit:
            queryset = queryset[:limit]
        
        return list(queryset.order_by('-posted_at'))
    
    def get_remote_jobs(self, limit: Optional[int] = None) -> List[Job]:
        """
        Get remote jobs
        """
        queryset = Job.objects.filter(
            status='active',
            work_model='remote'
        ).select_related('company')
        
        if limit:
            queryset = queryset[:limit]
        
        return list(queryset.order_by('-posted_at'))
    
    def get_recent_jobs(self, days: int = 30, limit: Optional[int] = None) -> List[Job]:
        """
        Get jobs posted in the last N days
        """
        from django.utils import timezone
        from datetime import timedelta
        
        cutoff_date = timezone.now() - timedelta(days=days)
        queryset = Job.objects.filter(
            status='active',
            posted_at__gte=cutoff_date
        ).select_related('company')
        
        if limit:
            queryset = queryset[:limit]
        
        return list(queryset.order_by('-posted_at'))
    
    def get_trending_jobs(self, limit: int = 10) -> List[Job]:
        """
        Get trending jobs (most applications in recent period)
        """
        from django.utils import timezone
        from datetime import timedelta
        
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
        # Get skills from the job
        job_skills = job.required_skills.values_list('skill__name', flat=True)
        
        # Find jobs with similar skills
        similar_jobs = Job.objects.filter(
            status='active',
            required_skills__skill__name__in=job_skills
        ).exclude(id=job.id).annotate(
            skill_match_count=Count('required_skills', filter=Q(required_skills__skill__name__in=job_skills))
        ).order_by('-skill_match_count', '-posted_at')[:limit]
        
        return list(similar_jobs)
    
    def create_job(self, job_data: Dict[str, Any]) -> Job:
        """
        Create a new job
        """
        required_skills_data = job_data.pop('required_skills', [])
        
        job = Job.objects.create(**job_data)
        
        # Add required skills
        for skill_data in required_skills_data:
            JobSkill.objects.create(
                job=job,
                skill_id=skill_data['skill_id'],
                importance=skill_data.get('importance', 'required'),
                years_required=skill_data.get('years_required', 0)
            )
        
        return job
    
    def update_job(self, job: Job, job_data: Dict[str, Any]) -> Job:
        """
        Update an existing job
        """
        required_skills_data = job_data.pop('required_skills', None)
        
        # Update job fields
        for field, value in job_data.items():
            if hasattr(job, field):
                setattr(job, field, value)
        
        job.save()
        
        # Update required skills if provided
        if required_skills_data is not None:
            # Remove existing skills
            JobSkill.objects.filter(job=job).delete()
            
            # Add new skills
            for skill_data in required_skills_data:
                JobSkill.objects.create(
                    job=job,
                    skill_id=skill_data['skill_id'],
                    importance=skill_data.get('importance', 'required'),
                    years_required=skill_data.get('years_required', 0)
                )
        
        return job
    
    def delete_job(self, job: Job) -> bool:
        """
        Delete a job (soft delete by changing status)
        """
        job.status = 'closed'
        job.save()
        return True
    
    def get_job_statistics(self, company: Optional[User] = None) -> Dict[str, Any]:
        """
        Get job statistics
        """
        queryset = Job.objects.all()
        if company:
            queryset = queryset.filter(company=company)
        
        stats = queryset.aggregate(
            total_jobs=Count('id'),
            active_jobs=Count('id', filter=Q(status='active')),
            draft_jobs=Count('id', filter=Q(status='draft')),
            closed_jobs=Count('id', filter=Q(status='closed')),
            average_salary_min=Avg('salary_min'),
            average_salary_max=Avg('salary_max')
        )
        
        return stats
    
    def get_jobs_by_salary_range(self, min_salary: float, max_salary: float) -> List[Job]:
        """
        Get jobs within a salary range
        """
        return list(Job.objects.filter(
            status='active',
            salary_min__lte=max_salary,
            salary_max__gte=min_salary
        ).select_related('company').order_by('-salary_min'))
    
    def get_jobs_by_experience_level(self, experience_level: str) -> List[Job]:
        """
        Get jobs by experience level
        """
        return list(Job.objects.filter(
            status='active',
            experience_level=experience_level
        ).select_related('company').order_by('-posted_at'))
    
    def get_jobs_by_job_type(self, job_type: str) -> List[Job]:
        """
        Get jobs by job type
        """
        return list(Job.objects.filter(
            status='active',
            job_type=job_type
        ).select_related('company').order_by('-posted_at'))
    
    def get_jobs_with_high_application_count(self, min_applications: int = 10) -> List[Job]:
        """
        Get jobs with high application count
        """
        return list(Job.objects.filter(
            status='active',
            application_count__gte=min_applications
        ).select_related('company').order_by('-application_count'))
    
    def get_expired_jobs(self) -> List[Job]:
        """
        Get expired jobs
        """
        from django.utils import timezone
        
        return list(Job.objects.filter(
            status='active',
            expires_at__lt=timezone.now()
        ).select_related('company'))
    
    def get_jobs_needing_attention(self, company: User) -> List[Job]:
        """
        Get jobs that need attention (low applications, expiring soon, etc.)
        """
        from django.utils import timezone
        from datetime import timedelta
        
        # Jobs with low application count
        low_applications = Job.objects.filter(
            company=company,
            status='active',
            application_count__lt=5
        )
        
        # Jobs expiring soon (within 7 days)
        expiring_soon = Job.objects.filter(
            company=company,
            status='active',
            expires_at__lte=timezone.now() + timedelta(days=7)
        )
        
        # Combine and return unique jobs
        all_jobs = list(low_applications) + list(expiring_soon)
        unique_jobs = list({job.id: job for job in all_jobs}.values())
        
        return unique_jobs
