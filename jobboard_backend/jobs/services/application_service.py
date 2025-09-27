from django.contrib.auth import get_user_model
from django.db.models import Count, Avg, Q
from django.utils import timezone
from datetime import timedelta
from typing import List, Dict, Any

from ..models import Application, ApplicationStatusHistory, SavedJob, JobRecommendation
from ..repositories import ApplicationRepository
from ..utils import JobMatcher

User = get_user_model()


class ApplicationService:
    """
    Service class for application-related business logic
    """
    
    def __init__(self):
        self.application_repository = ApplicationRepository()
        self.matcher = JobMatcher()
    
    def create_application(self, candidate: User, job, application_data: Dict[str, Any]) -> Application:
        """
        Create a new job application
        """
        if not candidate.is_candidate:
            raise ValueError("Only candidates can create applications")
        
        # Check if already applied
        if Application.objects.filter(candidate=candidate, job=job).exists():
            raise ValueError("You have already applied for this job")
        
        # Check if job is accepting applications
        if not job.can_accept_applications:
            raise ValueError("This job is not currently accepting applications")
        
        # Create application
        application_data['candidate'] = candidate
        application_data['job'] = job
        application = self.application_repository.create_application(application_data)
        
        # Calculate match score
        match_result = self.matcher.calculate_job_match_score(candidate, job)
        
        # Update application with match scores
        application.match_score = match_result['overall_score']
        application.skill_match_percentage = match_result['skill_match']['match_percentage']
        application.experience_match_percentage = match_result['experience_match']['match_percentage']
        application.education_match_percentage = match_result['education_match']['match_percentage']
        application.save()
        
        # Increment job application count
        job.increment_application_count()
        
        return application
    
    def update_application_status(self, application: Application, new_status: str, 
                                updated_by: User, notes: str = '') -> Application:
        """
        Update application status with history tracking
        """
        old_status = application.status
        
        # Update application
        application.status = new_status
        application.status_updated_by = updated_by
        application.save()
        
        # Create status history entry
        ApplicationStatusHistory.objects.create(
            application=application,
            old_status=old_status,
            new_status=new_status,
            changed_by=updated_by,
            notes=notes
        )
        
        return application
    
    def get_application_statistics(self, user: User) -> Dict[str, Any]:
        """
        Get application statistics for a user
        """
        if user.is_candidate:
            return self._get_candidate_application_stats(user)
        elif user.is_company:
            return self._get_company_application_stats(user)
        else:
            return {}
    
    def _get_candidate_application_stats(self, candidate: User) -> Dict[str, Any]:
        """
        Get application statistics for a candidate
        """
        applications = Application.objects.filter(candidate=candidate)
        
        stats = {
            'total_applications': applications.count(),
            'applications_by_status': {},
            'average_match_score': 0,
            'application_success_rate': 0,
            'applications_by_month': {},
            'top_applied_jobs': []
        }
        
        # Applications by status
        for status_choice in Application.STATUS_CHOICES:
            count = applications.filter(status=status_choice[0]).count()
            stats['applications_by_status'][status_choice[1]] = count
        
        # Average match score
        avg_score = applications.aggregate(avg_score=Avg('match_score'))['avg_score']
        stats['average_match_score'] = round(avg_score, 2) if avg_score else 0
        
        # Application success rate
        successful_applications = applications.filter(status='accepted').count()
        total_applications = applications.count()
        if total_applications > 0:
            stats['application_success_rate'] = round(
                (successful_applications / total_applications) * 100, 2
            )
        
        # Applications by month (last 12 months)
        for i in range(12):
            month_start = timezone.now() - timedelta(days=30 * i)
            month_end = month_start + timedelta(days=30)
            count = applications.filter(applied_at__gte=month_start, applied_at__lt=month_end).count()
            month_name = month_start.strftime('%Y-%m')
            stats['applications_by_month'][month_name] = count
        
        # Top applied jobs
        top_jobs = applications.values('job__title', 'job__company__company_name').annotate(
            application_count=Count('id')
        ).order_by('-application_count')[:5]
        
        stats['top_applied_jobs'] = [
            {
                'job_title': job['job__title'],
                'company_name': job['job__company__company_name'],
                'application_count': job['application_count']
            }
            for job in top_jobs
        ]
        
        return stats
    
    def _get_company_application_stats(self, company: User) -> Dict[str, Any]:
        """
        Get application statistics for a company
        """
        applications = Application.objects.filter(job__company=company)
        
        stats = {
            'total_applications_received': applications.count(),
            'applications_by_job': {},
            'applications_by_status': {},
            'average_match_score': 0,
            'top_candidates': []
        }
        
        # Applications by job
        job_stats = applications.values('job__title').annotate(
            application_count=Count('id')
        ).order_by('-application_count')
        
        stats['applications_by_job'] = {
            job['job__title']: job['application_count']
            for job in job_stats
        }
        
        # Applications by status
        for status_choice in Application.STATUS_CHOICES:
            count = applications.filter(status=status_choice[0]).count()
            stats['applications_by_status'][status_choice[1]] = count
        
        # Average match score
        avg_score = applications.aggregate(avg_score=Avg('match_score'))['avg_score']
        stats['average_match_score'] = round(avg_score, 2) if avg_score else 0
        
        # Top candidates by match score
        top_candidates = applications.order_by('-match_score')[:5]
        stats['top_candidates'] = [
            {
                'candidate_name': app.candidate.get_full_name(),
                'job_title': app.job.title,
                'match_score': app.match_score,
                'status': app.status,
                'applied_at': app.applied_at
            }
            for app in top_candidates
        ]
        
        return stats
    
    def save_job(self, candidate: User, job, notes: str = '') -> SavedJob:
        """
        Save a job for later
        """
        if not candidate.is_candidate:
            raise ValueError("Only candidates can save jobs")
        
        # Check if already saved
        if SavedJob.objects.filter(candidate=candidate, job=job).exists():
            raise ValueError("Job is already saved")
        
        return SavedJob.objects.create(
            candidate=candidate,
            job=job,
            notes=notes
        )
    
    def unsave_job(self, candidate: User, job) -> bool:
        """
        Remove a saved job
        """
        try:
            saved_job = SavedJob.objects.get(candidate=candidate, job=job)
            saved_job.delete()
            return True
        except SavedJob.DoesNotExist:
            return False
    
    def get_saved_jobs(self, candidate: User) -> List[SavedJob]:
        """
        Get saved jobs for a candidate
        """
        if not candidate.is_candidate:
            return []
        
        return list(SavedJob.objects.filter(candidate=candidate).select_related('job__company'))
    
    def generate_job_recommendations(self, candidate: User, limit: int = 10) -> List[JobRecommendation]:
        """
        Generate job recommendations for a candidate
        """
        if not candidate.is_candidate:
            return []
        
        # Get existing recommendations
        existing_recommendations = JobRecommendation.objects.filter(
            candidate=candidate
        ).values_list('job_id', flat=True)
        
        # Get new recommendations
        recommendations = self.matcher.get_job_recommendations(candidate, limit * 2)
        
        new_recommendations = []
        for rec in recommendations:
            if rec['job'].id not in existing_recommendations:
                recommendation = JobRecommendation.objects.create(
                    candidate=candidate,
                    job=rec['job'],
                    recommendation_score=rec['match_score'],
                    recommendation_reasons=rec['match_details']['match_reasons']
                )
                new_recommendations.append(recommendation)
                
                if len(new_recommendations) >= limit:
                    break
        
        return new_recommendations
    
    def get_job_recommendations(self, candidate: User, limit: int = 10) -> List[JobRecommendation]:
        """
        Get job recommendations for a candidate
        """
        if not candidate.is_candidate:
            return []
        
        return list(JobRecommendation.objects.filter(
            candidate=candidate
        ).select_related('job__company').order_by('-recommendation_score')[:limit])
    
    def mark_recommendation_viewed(self, recommendation: JobRecommendation) -> None:
        """
        Mark a job recommendation as viewed
        """
        recommendation.is_viewed = True
        recommendation.save()
    
    def mark_recommendation_applied(self, recommendation: JobRecommendation) -> None:
        """
        Mark a job recommendation as applied
        """
        recommendation.is_applied = True
        recommendation.save()
    
    def schedule_interview(self, application: Application, interview_datetime, 
                          interview_notes: str = '') -> Application:
        """
        Schedule an interview for an application
        """
        application.interview_scheduled_at = interview_datetime
        application.interview_notes = interview_notes
        application.status = 'interview_scheduled'
        application.save()
        
        # Create status history entry
        ApplicationStatusHistory.objects.create(
            application=application,
            old_status=application.status,
            new_status='interview_scheduled',
            changed_by=application.job.company,
            notes=f"Interview scheduled for {interview_datetime}"
        )
        
        return application
    
    def make_offer(self, application: Application, offer_salary, offer_currency: str = 'USD',
                   offer_details: str = '', response_deadline=None) -> Application:
        """
        Make an offer to a candidate
        """
        application.offer_salary = offer_salary
        application.offer_currency = offer_currency
        application.offer_details = offer_details
        application.offer_response_deadline = response_deadline
        application.status = 'offer_made'
        application.offer_made_at = timezone.now()
        application.save()
        
        # Create status history entry
        ApplicationStatusHistory.objects.create(
            application=application,
            old_status=application.status,
            new_status='offer_made',
            changed_by=application.job.company,
            notes=f"Offer made: {offer_currency} {offer_salary}"
        )
        
        return application
    
    def get_application_trends(self, days: int = 30) -> Dict[str, Any]:
        """
        Get application trends over time
        """
        cutoff_date = timezone.now() - timedelta(days=days)
        
        # Applications by day
        applications_by_day = {}
        for i in range(days):
            day_start = cutoff_date + timedelta(days=i)
            day_end = day_start + timedelta(days=1)
            count = Application.objects.filter(
                applied_at__gte=day_start,
                applied_at__lt=day_end
            ).count()
            day_name = day_start.strftime('%Y-%m-%d')
            applications_by_day[day_name] = count
        
        # Applications by status
        applications_by_status = {}
        for status_choice in Application.STATUS_CHOICES:
            count = Application.objects.filter(
                status=status_choice[0],
                applied_at__gte=cutoff_date
            ).count()
            applications_by_status[status_choice[1]] = count
        
        # Top jobs by applications
        top_jobs = Application.objects.filter(
            applied_at__gte=cutoff_date
        ).values('job__title', 'job__company__company_name').annotate(
            application_count=Count('id')
        ).order_by('-application_count')[:10]
        
        return {
            'applications_by_day': applications_by_day,
            'applications_by_status': applications_by_status,
            'top_jobs': [
                {
                    'job_title': job['job__title'],
                    'company_name': job['job__company__company_name'],
                    'application_count': job['application_count']
                }
                for job in top_jobs
            ],
            'total_applications': Application.objects.filter(applied_at__gte=cutoff_date).count()
        }
    
    def get_application_analytics(self, application: Application) -> Dict[str, Any]:
        """
        Get detailed analytics for a specific application
        """
        analytics = {
            'application_id': application.id,
            'job_title': application.job.title,
            'company_name': application.job.company.company_name,
            'candidate_name': application.candidate.get_full_name(),
            'match_scores': {
                'overall': application.match_score,
                'skills': application.skill_match_percentage,
                'experience': application.experience_match_percentage,
                'education': application.education_match_percentage
            },
            'status_history': [],
            'timeline': {},
            'performance_metrics': {}
        }
        
        # Status history
        status_history = ApplicationStatusHistory.objects.filter(
            application=application
        ).order_by('changed_at')
        
        analytics['status_history'] = [
            {
                'old_status': hist.old_status,
                'new_status': hist.new_status,
                'changed_by': hist.changed_by.get_full_name() if hist.changed_by else 'System',
                'changed_at': hist.changed_at,
                'notes': hist.notes
            }
            for hist in status_history
        ]
        
        # Timeline
        analytics['timeline'] = {
            'applied_at': application.applied_at,
            'interview_scheduled_at': application.interview_scheduled_at,
            'offer_made_at': application.offer_made_at,
            'days_since_applied': application.days_since_applied
        }
        
        # Performance metrics
        analytics['performance_metrics'] = {
            'response_time': None,  # Would calculate based on status changes
            'interview_success_rate': None,  # Would calculate based on interview outcomes
            'offer_acceptance_rate': None  # Would calculate based on offer outcomes
        }
        
        return analytics
