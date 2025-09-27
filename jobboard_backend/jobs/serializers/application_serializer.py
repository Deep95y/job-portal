from rest_framework import serializers
from ..models import Application, ApplicationStatusHistory, SavedJob, JobRecommendation
from users.models import User


class ApplicationSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source='job.title', read_only=True)
    job_company = serializers.CharField(source='job.company.company_name', read_only=True)
    candidate_name = serializers.CharField(source='candidate.get_full_name', read_only=True)
    candidate_email = serializers.CharField(source='candidate.email', read_only=True)
    days_since_applied = serializers.SerializerMethodField()
    
    class Meta:
        model = Application
        fields = [
            'id', 'job', 'job_title', 'job_company', 'candidate', 'candidate_name', 'candidate_email',
            'cover_letter', 'resume_file', 'additional_documents', 'status', 'status_updated_at',
            'status_updated_by', 'match_score', 'skill_match_percentage', 'experience_match_percentage',
            'education_match_percentage', 'interview_scheduled_at', 'interview_notes', 'interview_feedback',
            'offer_salary', 'offer_currency', 'offer_details', 'offer_made_at', 'offer_response_deadline',
            'applied_at', 'updated_at', 'internal_notes', 'candidate_notes', 'days_since_applied'
        ]
        read_only_fields = [
            'id', 'applied_at', 'updated_at', 'status_updated_at', 'match_score',
            'skill_match_percentage', 'experience_match_percentage', 'education_match_percentage'
        ]
    
    def get_days_since_applied(self, obj):
        return obj.days_since_applied


class ApplicationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ['job', 'cover_letter', 'resume_file', 'additional_documents']
    
    def validate(self, attrs):
        job = attrs.get('job')
        candidate = self.context['request'].user
        
        # Check if candidate already applied
        if Application.objects.filter(job=job, candidate=candidate).exists():
            raise serializers.ValidationError("You have already applied for this job")
        
        # Check if job is accepting applications
        if not job.can_accept_applications:
            raise serializers.ValidationError("This job is not currently accepting applications")
        
        return attrs


class ApplicationUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ['status', 'interview_scheduled_at', 'interview_notes', 'interview_feedback',
                 'offer_salary', 'offer_currency', 'offer_details', 'offer_response_deadline',
                 'internal_notes', 'candidate_notes']
    
    def validate_status(self, value):
        # Validate status transitions
        current_status = self.instance.status if self.instance else None
        valid_transitions = {
            'submitted': ['under_review', 'rejected', 'withdrawn'],
            'under_review': ['shortlisted', 'rejected', 'withdrawn'],
            'shortlisted': ['interview_scheduled', 'rejected', 'withdrawn'],
            'interview_scheduled': ['interview_completed', 'rejected', 'withdrawn'],
            'interview_completed': ['offer_made', 'rejected', 'withdrawn'],
            'offer_made': ['accepted', 'rejected', 'withdrawn'],
            'accepted': [],
            'rejected': [],
            'withdrawn': []
        }
        
        if current_status and value not in valid_transitions.get(current_status, []):
            raise serializers.ValidationError(f"Cannot change status from {current_status} to {value}")
        
        return value


class ApplicationStatusHistorySerializer(serializers.ModelSerializer):
    changed_by_name = serializers.CharField(source='changed_by.get_full_name', read_only=True)
    
    class Meta:
        model = ApplicationStatusHistory
        fields = ['id', 'old_status', 'new_status', 'changed_by', 'changed_by_name', 
                 'notes', 'changed_at']


class SavedJobSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source='job.title', read_only=True)
    job_company = serializers.CharField(source='job.company.company_name', read_only=True)
    job_location = serializers.CharField(source='job.location', read_only=True)
    job_type = serializers.CharField(source='job.job_type', read_only=True)
    work_model = serializers.CharField(source='job.work_model', read_only=True)
    salary_range = serializers.SerializerMethodField()
    
    class Meta:
        model = SavedJob
        fields = ['id', 'job', 'job_title', 'job_company', 'job_location', 'job_type',
                 'work_model', 'salary_range', 'saved_at', 'notes']
        read_only_fields = ['id', 'saved_at']
    
    def get_salary_range(self, obj):
        return obj.job.get_salary_range_display()


class SavedJobCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SavedJob
        fields = ['job', 'notes']
    
    def validate(self, attrs):
        job = attrs.get('job')
        candidate = self.context['request'].user
        
        # Check if job is already saved
        if SavedJob.objects.filter(job=job, candidate=candidate).exists():
            raise serializers.ValidationError("Job is already saved")
        
        return attrs


class JobRecommendationSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source='job.title', read_only=True)
    job_company = serializers.CharField(source='job.company.company_name', read_only=True)
    job_location = serializers.CharField(source='job.location', read_only=True)
    job_type = serializers.CharField(source='job.job_type', read_only=True)
    work_model = serializers.CharField(source='job.work_model', read_only=True)
    salary_range = serializers.SerializerMethodField()
    
    class Meta:
        model = JobRecommendation
        fields = ['id', 'job', 'job_title', 'job_company', 'job_location', 'job_type',
                 'work_model', 'salary_range', 'recommendation_score', 'recommendation_reasons',
                 'created_at', 'is_viewed', 'is_applied']
        read_only_fields = ['id', 'created_at', 'is_viewed', 'is_applied']
    
    def get_salary_range(self, obj):
        return obj.job.get_salary_range_display()


class ApplicationStatsSerializer(serializers.Serializer):
    """Serializer for application statistics"""
    total_applications = serializers.IntegerField()
    applications_by_status = serializers.DictField()
    average_match_score = serializers.FloatField()
    applications_by_month = serializers.DictField()
    top_applied_jobs = serializers.ListField()


class CandidateApplicationStatsSerializer(serializers.Serializer):
    """Serializer for candidate application statistics"""
    total_applications = serializers.IntegerField()
    pending_applications = serializers.IntegerField()
    accepted_applications = serializers.IntegerField()
    rejected_applications = serializers.IntegerField()
    average_match_score = serializers.FloatField()
    application_success_rate = serializers.FloatField()


class CompanyApplicationStatsSerializer(serializers.Serializer):
    """Serializer for company application statistics"""
    total_applications_received = serializers.IntegerField()
    applications_by_job = serializers.DictField()
    applications_by_status = serializers.DictField()
    average_match_score = serializers.FloatField()
    top_candidates = serializers.ListField()
