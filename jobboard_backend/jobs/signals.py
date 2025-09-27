from django.db.models.signals import post_save, pre_save, post_delete
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Job, Application, CandidateProfile, JobRecommendation
from .utils import JobMatcher

User = get_user_model()


@receiver(post_save, sender=User)
def create_candidate_profile(sender, instance, created, **kwargs):
    """
    Create candidate profile when a candidate user is created
    """
    if created and instance.is_candidate:
        CandidateProfile.objects.create(user=instance)


@receiver(post_save, sender=Job)
def update_job_slug(sender, instance, created, **kwargs):
    """
    Update job slug when job is saved
    """
    if not instance.slug:
        from django.utils.text import slugify
        company_name = instance.company.company_name or instance.company.username
        instance.slug = slugify(f"{instance.title}-{company_name}")
        instance.save(update_fields=['slug'])


@receiver(post_save, sender=Application)
def update_application_match_score(sender, instance, created, **kwargs):
    """
    Update application match score when application is created
    """
    if created:
        matcher = JobMatcher()
        match_result = matcher.calculate_job_match_score(instance.candidate, instance.job)
        
        instance.match_score = match_result['overall_score']
        instance.skill_match_percentage = match_result['skill_match']['match_percentage']
        instance.experience_match_percentage = match_result['experience_match']['match_percentage']
        instance.education_match_percentage = match_result['education_match']['match_percentage']
        
        # Save without triggering signals again
        Application.objects.filter(id=instance.id).update(
            match_score=instance.match_score,
            skill_match_percentage=instance.skill_match_percentage,
            experience_match_percentage=instance.experience_match_percentage,
            education_match_percentage=instance.education_match_percentage
        )


@receiver(post_save, sender=CandidateProfile)
def update_profile_completion(sender, instance, **kwargs):
    """
    Update profile completion score when candidate profile is updated
    """
    instance.calculate_profile_completion()


@receiver(post_save, sender=Job)
def generate_job_recommendations(sender, instance, created, **kwargs):
    """
    Generate job recommendations for candidates when a new job is created
    """
    if created and instance.status == 'active':
        # Get all active candidates
        candidates = User.objects.filter(
            user_type='candidate',
            is_active=True,
            candidate_profile__isnull=False
        )
        
        matcher = JobMatcher()
        
        for candidate in candidates:
            # Calculate match score
            match_result = matcher.calculate_job_match_score(candidate, instance)
            
            # Only create recommendation if match score is above threshold
            if match_result['overall_score'] > 0.3:
                JobRecommendation.objects.get_or_create(
                    candidate=candidate,
                    job=instance,
                    defaults={
                        'recommendation_score': match_result['overall_score'],
                        'recommendation_reasons': match_result['match_reasons']
                    }
                )


@receiver(post_save, sender=CandidateProfile)
def generate_candidate_recommendations(sender, instance, created, **kwargs):
    """
    Generate job recommendations for a candidate when their profile is updated
    """
    if not created and instance.is_available:
        # Get active jobs
        active_jobs = Job.objects.filter(status='active')
        
        matcher = JobMatcher()
        
        for job in active_jobs:
            # Calculate match score
            match_result = matcher.calculate_job_match_score(instance.user, job)
            
            # Only create recommendation if match score is above threshold
            if match_result['overall_score'] > 0.3:
                JobRecommendation.objects.get_or_create(
                    candidate=instance.user,
                    job=job,
                    defaults={
                        'recommendation_score': match_result['overall_score'],
                        'recommendation_reasons': match_result['match_reasons']
                    }
                )


@receiver(pre_save, sender=Job)
def check_job_expiration(sender, instance, **kwargs):
    """
    Check if job has expired and update status
    """
    if instance.expires_at and instance.expires_at <= timezone.now():
        instance.status = 'expired'


@receiver(post_delete, sender=Application)
def update_job_application_count(sender, instance, **kwargs):
    """
    Update job application count when application is deleted
    """
    job = instance.job
    job.application_count = Application.objects.filter(job=job).count()
    job.save(update_fields=['application_count'])


@receiver(post_save, sender=Application)
def update_job_application_count_on_save(sender, instance, created, **kwargs):
    """
    Update job application count when application is created
    """
    if created:
        job = instance.job
        job.application_count = Application.objects.filter(job=job).count()
        job.save(update_fields=['application_count'])
