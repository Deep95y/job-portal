from rest_framework import serializers
from ..models import Job, JobSkill
from users.models import User


class JobSkillSerializer(serializers.ModelSerializer):
    skill_name = serializers.CharField(source='skill.name', read_only=True)
    skill_category = serializers.CharField(source='skill.category', read_only=True)
    
    class Meta:
        model = JobSkill
        fields = ['id', 'skill', 'skill_name', 'skill_category', 'importance', 'years_required']


class JobSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source='company.company_name', read_only=True)
    company_logo = serializers.ImageField(source='company.profile_picture', read_only=True)
    required_skills_detail = JobSkillSerializer(source='jobskill_set', many=True, read_only=True)
    application_count = serializers.ReadOnlyField()
    can_apply = serializers.SerializerMethodField()
    salary_range_display = serializers.SerializerMethodField()
    
    class Meta:
        model = Job
        fields = [
            'id', 'title', 'description', 'company', 'company_name', 'company_logo',
            'job_type', 'work_model', 'experience_level', 'location', 'is_remote_allowed',
            'salary_min', 'salary_max', 'currency', 'salary_period', 'salary_range_display',
            'years_of_experience_required', 'education_required', 'benefits', 'responsibilities',
            'requirements', 'status', 'application_deadline', 'posted_at', 'updated_at',
            'expires_at', 'max_applications', 'application_count', 'can_apply',
            'required_skills', 'required_skills_detail', 'slug', 'tags'
        ]
        read_only_fields = ['id', 'posted_at', 'updated_at', 'application_count', 'slug']
    
    def get_can_apply(self, obj):
        return obj.can_accept_applications
    
    def get_salary_range_display(self, obj):
        return obj.get_salary_range_display()
    
    def validate(self, attrs):
        # Validate salary range
        salary_min = attrs.get('salary_min')
        salary_max = attrs.get('salary_max')
        
        if salary_min and salary_max and salary_min > salary_max:
            raise serializers.ValidationError("Minimum salary cannot be greater than maximum salary")
        
        # Validate application deadline
        application_deadline = attrs.get('application_deadline')
        if application_deadline:
            from django.utils import timezone
            if application_deadline <= timezone.now():
                raise serializers.ValidationError("Application deadline must be in the future")
        
        return attrs


class JobCreateSerializer(serializers.ModelSerializer):
    required_skills = serializers.ListField(
        child=serializers.DictField(),
        write_only=True,
        required=False
    )
    
    class Meta:
        model = Job
        fields = [
            'title', 'description', 'job_type', 'work_model', 'experience_level',
            'location', 'is_remote_allowed', 'salary_min', 'salary_max', 'currency',
            'salary_period', 'years_of_experience_required', 'education_required',
            'benefits', 'responsibilities', 'requirements', 'application_deadline',
            'expires_at', 'max_applications', 'required_skills', 'tags'
        ]
    
    def create(self, validated_data):
        required_skills_data = validated_data.pop('required_skills', [])
        job = Job.objects.create(**validated_data)
        
        # Add required skills
        for skill_data in required_skills_data:
            JobSkill.objects.create(
                job=job,
                skill_id=skill_data['skill_id'],
                importance=skill_data.get('importance', 'required'),
                years_required=skill_data.get('years_required', 0)
            )
        
        return job


class JobListSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source='company.company_name', read_only=True)
    company_logo = serializers.ImageField(source='company.profile_picture', read_only=True)
    salary_range_display = serializers.SerializerMethodField()
    days_since_posted = serializers.SerializerMethodField()
    
    class Meta:
        model = Job
        fields = [
            'id', 'title', 'company_name', 'company_logo', 'location', 'job_type',
            'work_model', 'experience_level', 'salary_range_display', 'posted_at',
            'days_since_posted', 'application_count', 'slug'
        ]
    
    def get_salary_range_display(self, obj):
        return obj.get_salary_range_display()
    
    def get_days_since_posted(self, obj):
        from django.utils import timezone
        return (timezone.now() - obj.posted_at).days


class JobSearchSerializer(serializers.Serializer):
    """Serializer for job search parameters"""
    query = serializers.CharField(required=False, allow_blank=True)
    location = serializers.CharField(required=False, allow_blank=True)
    job_type = serializers.ChoiceField(choices=Job.JOB_TYPES, required=False)
    work_model = serializers.ChoiceField(choices=Job.WORK_MODELS, required=False)
    experience_level = serializers.ChoiceField(choices=Job.EXPERIENCE_LEVELS, required=False)
    salary_min = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    salary_max = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    skills = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )
    company = serializers.CharField(required=False, allow_blank=True)
    posted_within_days = serializers.IntegerField(required=False, min_value=1, max_value=365)
    
    def validate(self, attrs):
        salary_min = attrs.get('salary_min')
        salary_max = attrs.get('salary_max')
        
        if salary_min and salary_max and salary_min > salary_max:
            raise serializers.ValidationError("Minimum salary cannot be greater than maximum salary")
        
        return attrs


class JobApplicationSerializer(serializers.Serializer):
    """Serializer for job application"""
    cover_letter = serializers.CharField(required=False, allow_blank=True)
    resume_file = serializers.FileField(required=False)
    
    def validate_cover_letter(self, value):
        if value and len(value) > 5000:
            raise serializers.ValidationError("Cover letter cannot exceed 5000 characters")
        return value
