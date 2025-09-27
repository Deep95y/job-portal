from django.contrib.auth import get_user_model
from django.db.models import Q, Count, Avg
from django.utils import timezone
from datetime import timedelta
from typing import List, Optional, Dict, Any

from ..models import Application, ApplicationStatusHistory, SavedJob, JobRecommendation

User = get_user_model()


class ApplicationRepository:
    """
    Repository class for application data access operations
    """
    
    def get_by_id(self, application_id: int) -> Optional[Application]:
        """
        Get application by ID
        """
        try:
            return Application.objects.get(id=application_id)
        except Application.DoesNotExist:
            return None
    
    def get_all_applications(self, status: Optional[str] = None) -> List[Application]:
        """
        Get all applications, optionally filtered by status
        """
        queryset = Application.objects.all()
        if status:
            queryset = queryset.filter(status=status)
        return list(queryset.select_related('job__company', 'candidate').order_by('-applied_at'))
    
    def get_applications_by_candidate(self, candidate: User, status: Optional[str] = None) -> List[Application]:
        """
        Get applications by candidate
        """
        queryset = Application.objects.filter(candidate=candidate).select_related('job__company')
        if status:
            queryset = queryset.filter(status=status)
        return list(queryset.order_by('-applied_at'))
    
    def get_applications_by_job(self, job, status: Optional[str] = None) -> List[Application]:
        """
        Get applications by job
        """
        queryset = Application.objects.filter(job=job).select_related('candidate')
        if status:
            queryset = queryset.filter(status=status)
        return list(queryset.order_by('-applied_at'))
    
    def get_applications_by_company(self, company: User, status: Optional[str] = None) -> List[Application]:
        """
        Get applications for jobs posted by a company
        """
        queryset = Application.objects.filter(job__company=company).select_related('job', 'candidate')
        if status:
            queryset = queryset.filter(status=status)
        return list(queryset.order_by('-applied_at'))
    
    def get_pending_applications(self, limit: Optional[int] = None) -> List[Application]:
        """
        Get pending applications (submitted, under_review, shortlisted)
        """
        queryset = Application.objects.filter(
            status__in=['submitted', 'under_review', 'shortlisted']
        ).select_related('job__company', 'candidate')
        
        if limit:
            queryset = queryset[:limit]
        
        return list(queryset.order_by('-applied_at'))
    
    def get_recent_applications(self, days: int = 30, limit: Optional[int] = None) -> List[Application]:
        """
        Get applications submitted in the last N days
        """
        cutoff_date = timezone.now() - timedelta(days=days)
        queryset = Application.objects.filter(
            applied_at__gte=cutoff_date
        ).select_related('job__company', 'candidate')
        
        if limit:
            queryset = queryset[:limit]
        
        return list(queryset.order_by('-applied_at'))
    
    def get_high_match_applications(self, min_score: float = 0.7, limit: Optional[int] = None) -> List[Application]:
        """
        Get applications with high match scores
        """
        queryset = Application.objects.filter(
            match_score__gte=min_score
        ).select_related('job__company', 'candidate')
        
        if limit:
            queryset = queryset[:limit]
        
        return list(queryset.order_by('-match_score'))
    
    def get_applications_by_status(self, status: str) -> List[Application]:
        """
        Get applications by specific status
        """
        return list(Application.objects.filter(
            status=status
        ).select_related('job__company', 'candidate').order_by('-applied_at'))
    
    def create_application(self, application_data: Dict[str, Any]) -> Application:
        """
        Create a new application
        """
        return Application.objects.create(**application_data)
    
    def update_application(self, application: Application, application_data: Dict[str, Any]) -> Application:
        """
        Update an existing application
        """
        for field, value in application_data.items():
            if hasattr(application, field):
                setattr(application, field, value)
        application.save()
        return application
    
    def delete_application(self, application: Application) -> bool:
        """
        Delete an application
        """
        application.delete()
        return True
    
    def get_application_statistics(self, user: Optional[User] = None) -> Dict[str, Any]:
        """
        Get application statistics
        """
        queryset = Application.objects.all()
        
        if user:
            if user.is_candidate:
                queryset = queryset.filter(candidate=user)
            elif user.is_company:
                queryset = queryset.filter(job__company=user)
        
        stats = queryset.aggregate(
            total_applications=Count('id'),
            average_match_score=Avg('match_score'),
            applications_by_status=Count('id', filter=Q(status='submitted')) + 
                                 Count('id', filter=Q(status='under_review')) +
                                 Count('id', filter=Q(status='shortlisted'))
        )
        
        # Applications by status
        status_stats = {}
        for status_choice in Application.STATUS_CHOICES:
            count = queryset.filter(status=status_choice[0]).count()
            status_stats[status_choice[1]] = count
        
        stats['applications_by_status'] = status_stats
        
        return stats
    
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
        
        return {
            'applications_by_day': applications_by_day,
            'applications_by_status': applications_by_status,
            'total_applications': Application.objects.filter(applied_at__gte=cutoff_date).count()
        }
    
    def get_top_applied_jobs(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get jobs with most applications
        """
        top_jobs = Application.objects.values(
            'job__title', 'job__company__company_name', 'job__id'
        ).annotate(
            application_count=Count('id')
        ).order_by('-application_count')[:limit]
        
        return list(top_jobs)
    
    def get_top_candidates(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get candidates with most applications
        """
        top_candidates = Application.objects.values(
            'candidate__first_name', 'candidate__last_name', 'candidate__id'
        ).annotate(
            application_count=Count('id'),
            average_match_score=Avg('match_score')
        ).order_by('-application_count')[:limit]
        
        return list(top_candidates)
    
    def get_application_status_history(self, application: Application) -> List[ApplicationStatusHistory]:
        """
        Get status history for an application
        """
        return list(ApplicationStatusHistory.objects.filter(
            application=application
        ).order_by('changed_at'))
    
    def create_status_history(self, application: Application, old_status: str, 
                            new_status: str, changed_by: User, notes: str = '') -> ApplicationStatusHistory:
        """
        Create a status history entry
        """
        return ApplicationStatusHistory.objects.create(
            application=application,
            old_status=old_status,
            new_status=new_status,
            changed_by=changed_by,
            notes=notes
        )
    
    def get_saved_jobs(self, candidate: User) -> List[SavedJob]:
        """
        Get saved jobs for a candidate
        """
        return list(SavedJob.objects.filter(
            candidate=candidate
        ).select_related('job__company').order_by('-saved_at'))
    
    def create_saved_job(self, candidate: User, job, notes: str = '') -> SavedJob:
        """
        Create a saved job entry
        """
        return SavedJob.objects.create(
            candidate=candidate,
            job=job,
            notes=notes
        )
    
    def delete_saved_job(self, candidate: User, job) -> bool:
        """
        Delete a saved job entry
        """
        try:
            saved_job = SavedJob.objects.get(candidate=candidate, job=job)
            saved_job.delete()
            return True
        except SavedJob.DoesNotExist:
            return False
    
    def get_job_recommendations(self, candidate: User, limit: Optional[int] = None) -> List[JobRecommendation]:
        """
        Get job recommendations for a candidate
        """
        queryset = JobRecommendation.objects.filter(
            candidate=candidate
        ).select_related('job__company')
        
        if limit:
            queryset = queryset[:limit]
        
        return list(queryset.order_by('-recommendation_score'))
    
    def create_job_recommendation(self, candidate: User, job, score: float, 
                                reasons: List[str]) -> JobRecommendation:
        """
        Create a job recommendation
        """
        return JobRecommendation.objects.create(
            candidate=candidate,
            job=job,
            recommendation_score=score,
            recommendation_reasons=reasons
        )
    
    def update_job_recommendation(self, recommendation: JobRecommendation, 
                                is_viewed: bool = None, is_applied: bool = None) -> JobRecommendation:
        """
        Update a job recommendation
        """
        if is_viewed is not None:
            recommendation.is_viewed = is_viewed
        if is_applied is not None:
            recommendation.is_applied = is_applied
        recommendation.save()
        return recommendation
    
    def get_applications_needing_attention(self, company: User) -> List[Application]:
        """
        Get applications that need attention (pending for too long, etc.)
        """
        # Applications pending for more than 7 days
        cutoff_date = timezone.now() - timedelta(days=7)
        
        pending_applications = Application.objects.filter(
            job__company=company,
            status__in=['submitted', 'under_review'],
            applied_at__lt=cutoff_date
        ).select_related('job', 'candidate')
        
        return list(pending_applications.order_by('applied_at'))
    
    def get_interview_scheduled_applications(self, company: User) -> List[Application]:
        """
        Get applications with scheduled interviews
        """
        return list(Application.objects.filter(
            job__company=company,
            status='interview_scheduled',
            interview_scheduled_at__isnull=False
        ).select_related('job', 'candidate').order_by('interview_scheduled_at'))
    
    def get_offer_made_applications(self, company: User) -> List[Application]:
        """
        Get applications with offers made
        """
        return list(Application.objects.filter(
            job__company=company,
            status='offer_made'
        ).select_related('job', 'candidate').order_by('-offer_made_at'))
    
    def get_applications_by_match_score_range(self, min_score: float, max_score: float) -> List[Application]:
        """
        Get applications within a match score range
        """
        return list(Application.objects.filter(
            match_score__gte=min_score,
            match_score__lte=max_score
        ).select_related('job__company', 'candidate').order_by('-match_score'))
    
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
        status_history = self.get_application_status_history(application)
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
        
        return analytics
