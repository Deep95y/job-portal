from django.db import models
from django.contrib.auth import get_user_model
from .job import Job

User = get_user_model()


class Application(models.Model):
    """
    Model for job applications with status tracking
    """
    STATUS_CHOICES = [
        ('submitted', 'Submitted'),
        ('under_review', 'Under Review'),
        ('shortlisted', 'Shortlisted'),
        ('interview_scheduled', 'Interview Scheduled'),
        ('interview_completed', 'Interview Completed'),
        ('offer_made', 'Offer Made'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('withdrawn', 'Withdrawn'),
    ]
    
    # Basic Information
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='job_applications')
    candidate = models.ForeignKey(User, on_delete=models.CASCADE, related_name='applications')
    
    # Application Details
    cover_letter = models.TextField(blank=True, null=True)
    resume_file = models.FileField(upload_to='application_resumes/', blank=True, null=True)
    additional_documents = models.JSONField(default=list, blank=True)  # List of file paths
    
    # Status and Tracking
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='submitted')
    status_updated_at = models.DateTimeField(auto_now=True)
    status_updated_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='updated_applications'
    )
    
    # Matching and Scoring
    match_score = models.FloatField(default=0.0)  # AI-calculated match score
    skill_match_percentage = models.FloatField(default=0.0)
    experience_match_percentage = models.FloatField(default=0.0)
    education_match_percentage = models.FloatField(default=0.0)
    
    # Interview Information
    interview_scheduled_at = models.DateTimeField(blank=True, null=True)
    interview_notes = models.TextField(blank=True, null=True)
    interview_feedback = models.TextField(blank=True, null=True)
    
    # Offer Information
    offer_salary = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    offer_currency = models.CharField(max_length=3, default='USD')
    offer_details = models.TextField(blank=True, null=True)
    offer_made_at = models.DateTimeField(blank=True, null=True)
    offer_response_deadline = models.DateTimeField(blank=True, null=True)
    
    # Timestamps
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Notes and Comments
    internal_notes = models.TextField(blank=True, null=True)  # For company use only
    candidate_notes = models.TextField(blank=True, null=True)  # For candidate use only
    
    class Meta:
        db_table = 'applications'
        unique_together = ['job', 'candidate']
        ordering = ['-applied_at']
        verbose_name = 'Application'
        verbose_name_plural = 'Applications'
        indexes = [
            models.Index(fields=['status', 'applied_at']),
            models.Index(fields=['job', 'status']),
            models.Index(fields=['candidate', 'status']),
            models.Index(fields=['match_score']),
        ]
    
    def __str__(self):
        return f"{self.candidate.get_full_name()} - {self.job.title} ({self.status})"
    
    def update_status(self, new_status, updated_by=None, notes=None):
        """
        Update application status with tracking
        """
        self.status = new_status
        if updated_by:
            self.status_updated_by = updated_by
        if notes:
            self.internal_notes = notes
        self.save()
    
    @property
    def is_pending(self):
        return self.status in ['submitted', 'under_review', 'shortlisted']
    
    @property
    def is_active(self):
        return self.status not in ['rejected', 'withdrawn', 'accepted']
    
    @property
    def days_since_applied(self):
        from django.utils import timezone
        return (timezone.now() - self.applied_at).days
    
    def calculate_match_score(self):
        """
        Calculate overall match score based on various factors
        This would typically call the matching service
        """
        # This is a placeholder - actual implementation would be in the service layer
        return (self.skill_match_percentage + self.experience_match_percentage + self.education_match_percentage) / 3


class ApplicationStatusHistory(models.Model):
    """
    Model to track application status changes
    """
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='status_history')
    old_status = models.CharField(max_length=30, choices=Application.STATUS_CHOICES, blank=True, null=True)
    new_status = models.CharField(max_length=30, choices=Application.STATUS_CHOICES)
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True, null=True)
    changed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'application_status_history'
        ordering = ['-changed_at']
        verbose_name = 'Application Status History'
        verbose_name_plural = 'Application Status Histories'
    
    def __str__(self):
        return f"{self.application} - {self.old_status} → {self.new_status}"


class SavedJob(models.Model):
    """
    Model for candidates to save jobs for later
    """
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='saved_by')
    candidate = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_jobs')
    saved_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)
    
    class Meta:
        db_table = 'saved_jobs'
        unique_together = ['job', 'candidate']
        ordering = ['-saved_at']
        verbose_name = 'Saved Job'
        verbose_name_plural = 'Saved Jobs'
    
    def __str__(self):
        return f"{self.candidate.get_full_name()} saved {self.job.title}"


class JobRecommendation(models.Model):
    """
    Model for AI-generated job recommendations
    """
    candidate = models.ForeignKey(User, on_delete=models.CASCADE, related_name='job_recommendations')
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='recommendations')
    recommendation_score = models.FloatField()
    recommendation_reasons = models.JSONField(default=list, blank=True)  # List of reasons
    created_at = models.DateTimeField(auto_now_add=True)
    is_viewed = models.BooleanField(default=False)
    is_applied = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'job_recommendations'
        unique_together = ['candidate', 'job']
        ordering = ['-recommendation_score', '-created_at']
        verbose_name = 'Job Recommendation'
        verbose_name_plural = 'Job Recommendations'
    
    def __str__(self):
        return f"{self.candidate.get_full_name()} - {self.job.title} (Score: {self.recommendation_score})"
