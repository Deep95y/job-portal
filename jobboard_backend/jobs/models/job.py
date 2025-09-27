from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
from .skill import Skill

User = get_user_model()


class Job(models.Model):
    """
    Model for job postings
    """
    JOB_TYPES = [
        ('full_time', 'Full Time'),
        ('part_time', 'Part Time'),
        ('contract', 'Contract'),
        ('internship', 'Internship'),
        ('freelance', 'Freelance'),
    ]
    
    WORK_MODELS = [
        ('remote', 'Remote'),
        ('on_site', 'On Site'),
        ('hybrid', 'Hybrid'),
    ]
    
    EXPERIENCE_LEVELS = [
        ('entry', 'Entry Level'),
        ('mid', 'Mid Level'),
        ('senior', 'Senior Level'),
        ('lead', 'Lead/Principal'),
    ]
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('closed', 'Closed'),
        ('expired', 'Expired'),
    ]
    
    # Basic Information
    title = models.CharField(max_length=200)
    description = models.TextField()
    company = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posted_jobs')
    
    # Job Details
    job_type = models.CharField(max_length=20, choices=JOB_TYPES, default='full_time')
    work_model = models.CharField(max_length=20, choices=WORK_MODELS, default='on_site')
    experience_level = models.CharField(max_length=20, choices=EXPERIENCE_LEVELS, default='mid')
    
    # Location
    location = models.CharField(max_length=200)
    is_remote_allowed = models.BooleanField(default=False)
    
    # Salary Information
    salary_min = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    salary_max = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    currency = models.CharField(max_length=3, default='USD')
    salary_period = models.CharField(max_length=20, default='yearly')  # yearly, monthly, hourly
    
    # Requirements
    required_skills = models.ManyToManyField(Skill, through='JobSkill', related_name='jobs')
    years_of_experience_required = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(20)]
    )
    education_required = models.CharField(max_length=50, blank=True, null=True)
    
    # Additional Information
    benefits = models.TextField(blank=True, null=True)
    responsibilities = models.TextField(blank=True, null=True)
    requirements = models.TextField(blank=True, null=True)
    
    # Status and Dates
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    application_deadline = models.DateTimeField(blank=True, null=True)
    posted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField(blank=True, null=True)
    
    # Application Settings
    max_applications = models.PositiveIntegerField(default=100)
    application_count = models.PositiveIntegerField(default=0)
    
    # SEO and Search
    slug = models.SlugField(max_length=250, unique=True, blank=True)
    tags = models.JSONField(default=list, blank=True)
    
    class Meta:
        db_table = 'jobs'
        ordering = ['-posted_at']
        verbose_name = 'Job'
        verbose_name_plural = 'Jobs'
        indexes = [
            models.Index(fields=['status', 'posted_at']),
            models.Index(fields=['company', 'status']),
            models.Index(fields=['location']),
            models.Index(fields=['job_type', 'work_model']),
        ]
    
    def __str__(self):
        return f"{self.title} at {self.company.company_name or self.company.get_full_name()}"
    
    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(f"{self.title}-{self.company.company_name or self.company.username}")
        super().save(*args, **kwargs)
    
    @property
    def is_active(self):
        return self.status == 'active'
    
    @property
    def is_expired(self):
        if self.expires_at:
            from django.utils import timezone
            return timezone.now() > self.expires_at
        return False
    
    @property
    def can_accept_applications(self):
        return (
            self.is_active and 
            not self.is_expired and 
            self.application_count < self.max_applications
        )
    
    def increment_application_count(self):
        """Increment application count"""
        self.application_count += 1
        self.save(update_fields=['application_count'])
    
    def get_salary_range_display(self):
        """Get formatted salary range"""
        if self.salary_min and self.salary_max:
            return f"{self.currency} {self.salary_min:,.0f} - {self.salary_max:,.0f} {self.salary_period}"
        elif self.salary_min:
            return f"{self.currency} {self.salary_min:,.0f}+ {self.salary_period}"
        elif self.salary_max:
            return f"{self.currency} up to {self.salary_max:,.0f} {self.salary_period}"
        return "Salary not specified"


class JobSkill(models.Model):
    """
    Through model for job skills with importance level
    """
    IMPORTANCE_LEVELS = [
        ('required', 'Required'),
        ('preferred', 'Preferred'),
        ('nice_to_have', 'Nice to Have'),
    ]
    
    job = models.ForeignKey(Job, on_delete=models.CASCADE)
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)
    importance = models.CharField(max_length=20, choices=IMPORTANCE_LEVELS, default='required')
    years_required = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'job_skills'
        unique_together = ['job', 'skill']
        verbose_name = 'Job Skill'
        verbose_name_plural = 'Job Skills'
    
    def __str__(self):
        return f"{self.job.title} - {self.skill.name} ({self.importance})"


class JobApplication(models.Model):
    """
    Model for job applications (separate from the main Application model for clarity)
    """
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    candidate = models.ForeignKey(User, on_delete=models.CASCADE, related_name='job_applications')
    cover_letter = models.TextField(blank=True, null=True)
    resume_file = models.FileField(upload_to='application_resumes/', blank=True, null=True)
    applied_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'job_applications'
        unique_together = ['job', 'candidate']
        ordering = ['-applied_at']
        verbose_name = 'Job Application'
        verbose_name_plural = 'Job Applications'
    
    def __str__(self):
        return f"{self.candidate.get_full_name()} applied for {self.job.title}"
