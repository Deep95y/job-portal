from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
from .skill import Skill

User = get_user_model()


class CandidateProfile(models.Model):
    """
    Extended profile for candidate users with resume and skills information
    """
    EXPERIENCE_LEVELS = [
        ('entry', 'Entry Level (0-2 years)'),
        ('mid', 'Mid Level (3-5 years)'),
        ('senior', 'Senior Level (6-10 years)'),
        ('lead', 'Lead/Principal (10+ years)'),
    ]
    
    EDUCATION_LEVELS = [
        ('high_school', 'High School'),
        ('associate', 'Associate Degree'),
        ('bachelor', 'Bachelor\'s Degree'),
        ('master', 'Master\'s Degree'),
        ('phd', 'PhD'),
        ('other', 'Other'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='candidate_profile')
    
    # Professional Information
    experience_level = models.CharField(max_length=20, choices=EXPERIENCE_LEVELS, blank=True, null=True)
    education_level = models.CharField(max_length=20, choices=EDUCATION_LEVELS, blank=True, null=True)
    current_salary = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    expected_salary = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    currency = models.CharField(max_length=3, default='USD')
    
    # Resume Information
    resume_file = models.FileField(upload_to='resumes/', blank=True, null=True)
    resume_text = models.TextField(blank=True, null=True)  # Extracted text from resume
    resume_skills = models.TextField(blank=True, null=True)  # JSON string of extracted skills
    
    # Work Experience
    years_of_experience = models.PositiveIntegerField(
        blank=True, 
        null=True,
        validators=[MinValueValidator(0), MaxValueValidator(50)]
    )
    current_company = models.CharField(max_length=200, blank=True, null=True)
    current_position = models.CharField(max_length=200, blank=True, null=True)
    
    # Availability
    is_available = models.BooleanField(default=True)
    available_from = models.DateField(blank=True, null=True)
    notice_period_days = models.PositiveIntegerField(default=30)
    
    # Preferences
    preferred_job_types = models.JSONField(default=list, blank=True)  # ['full-time', 'part-time', 'contract']
    preferred_locations = models.JSONField(default=list, blank=True)  # ['remote', 'hybrid', 'on-site']
    preferred_industries = models.JSONField(default=list, blank=True)
    
    # Skills
    skills = models.ManyToManyField(Skill, through='CandidateSkill', related_name='candidates')
    
    # Metadata
    profile_completion_score = models.PositiveIntegerField(default=0)
    last_updated = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'candidate_profiles'
        verbose_name = 'Candidate Profile'
        verbose_name_plural = 'Candidate Profiles'
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.current_position or 'Candidate'}"
    
    def calculate_profile_completion(self):
        """
        Calculate profile completion percentage
        """
        required_fields = [
            'experience_level', 'education_level', 'years_of_experience',
            'current_position', 'resume_file', 'skills'
        ]
        
        completed_fields = 0
        for field in required_fields:
            if field == 'skills':
                if self.skills.exists():
                    completed_fields += 1
            elif getattr(self, field, None):
                completed_fields += 1
        
        completion_percentage = int((completed_fields / len(required_fields)) * 100)
        self.profile_completion_score = completion_percentage
        self.save(update_fields=['profile_completion_score'])
        return completion_percentage


class CandidateSkill(models.Model):
    """
    Through model for candidate skills with proficiency level
    """
    PROFICIENCY_LEVELS = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
        ('expert', 'Expert'),
    ]
    
    candidate = models.ForeignKey(CandidateProfile, on_delete=models.CASCADE)
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)
    proficiency_level = models.CharField(max_length=20, choices=PROFICIENCY_LEVELS, default='intermediate')
    years_of_experience = models.PositiveIntegerField(default=0)
    is_primary = models.BooleanField(default=False)  # Primary skills for the candidate
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'candidate_skills'
        unique_together = ['candidate', 'skill']
        verbose_name = 'Candidate Skill'
        verbose_name_plural = 'Candidate Skills'
    
    def __str__(self):
        return f"{self.candidate.user.get_full_name()} - {self.skill.name} ({self.proficiency_level})"


class WorkExperience(models.Model):
    """
    Model for candidate work experience
    """
    candidate = models.ForeignKey(CandidateProfile, on_delete=models.CASCADE, related_name='work_experiences')
    company_name = models.CharField(max_length=200)
    position = models.CharField(max_length=200)
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)
    is_current = models.BooleanField(default=False)
    description = models.TextField(blank=True, null=True)
    location = models.CharField(max_length=200, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'work_experiences'
        ordering = ['-start_date']
        verbose_name = 'Work Experience'
        verbose_name_plural = 'Work Experiences'
    
    def __str__(self):
        return f"{self.candidate.user.get_full_name()} - {self.position} at {self.company_name}"


class Education(models.Model):
    """
    Model for candidate education
    """
    candidate = models.ForeignKey(CandidateProfile, on_delete=models.CASCADE, related_name='educations')
    institution = models.CharField(max_length=200)
    degree = models.CharField(max_length=200)
    field_of_study = models.CharField(max_length=200, blank=True, null=True)
    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)
    gpa = models.DecimalField(max_digits=3, decimal_places=2, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'educations'
        ordering = ['-end_date']
        verbose_name = 'Education'
        verbose_name_plural = 'Educations'
    
    def __str__(self):
        return f"{self.candidate.user.get_full_name()} - {self.degree} from {self.institution}"
