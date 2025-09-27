from rest_framework import serializers
from ..models import CandidateProfile, CandidateSkill, WorkExperience, Education
from users.models import User


class CandidateSkillSerializer(serializers.ModelSerializer):
    skill_name = serializers.CharField(source='skill.name', read_only=True)
    skill_category = serializers.CharField(source='skill.category', read_only=True)
    
    class Meta:
        model = CandidateSkill
        fields = ['id', 'skill', 'skill_name', 'skill_category', 'proficiency_level', 
                 'years_of_experience', 'is_primary']


class WorkExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkExperience
        fields = ['id', 'company_name', 'position', 'start_date', 'end_date', 
                 'is_current', 'description', 'location']
    
    def validate(self, attrs):
        start_date = attrs.get('start_date')
        end_date = attrs.get('end_date')
        is_current = attrs.get('is_current', False)
        
        if not is_current and end_date and start_date and end_date <= start_date:
            raise serializers.ValidationError("End date must be after start date")
        
        return attrs


class EducationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Education
        fields = ['id', 'institution', 'degree', 'field_of_study', 'start_date', 
                 'end_date', 'gpa', 'description']
    
    def validate(self, attrs):
        start_date = attrs.get('start_date')
        end_date = attrs.get('end_date')
        
        if end_date and start_date and end_date <= start_date:
            raise serializers.ValidationError("End date must be after start date")
        
        gpa = attrs.get('gpa')
        if gpa and (gpa < 0 or gpa > 4):
            raise serializers.ValidationError("GPA must be between 0 and 4")
        
        return attrs


class CandidateProfileSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    skills = CandidateSkillSerializer(source='candidateskill_set', many=True, read_only=True)
    work_experiences = WorkExperienceSerializer(many=True, read_only=True)
    educations = EducationSerializer(many=True, read_only=True)
    profile_completion_percentage = serializers.SerializerMethodField()
    
    class Meta:
        model = CandidateProfile
        fields = [
            'id', 'user', 'user_name', 'user_email', 'experience_level', 'education_level',
            'current_salary', 'expected_salary', 'currency', 'resume_file', 'resume_text',
            'years_of_experience', 'current_company', 'current_position', 'is_available',
            'available_from', 'notice_period_days', 'preferred_job_types', 'preferred_locations',
            'preferred_industries', 'skills', 'work_experiences', 'educations',
            'profile_completion_score', 'profile_completion_percentage', 'last_updated', 'created_at'
        ]
        read_only_fields = ['id', 'profile_completion_score', 'last_updated', 'created_at']
    
    def get_profile_completion_percentage(self, obj):
        return obj.calculate_profile_completion()


class CandidateProfileCreateSerializer(serializers.ModelSerializer):
    skills = serializers.ListField(
        child=serializers.DictField(),
        write_only=True,
        required=False
    )
    
    class Meta:
        model = CandidateProfile
        fields = [
            'experience_level', 'education_level', 'current_salary', 'expected_salary',
            'currency', 'years_of_experience', 'current_company', 'current_position',
            'is_available', 'available_from', 'notice_period_days', 'preferred_job_types',
            'preferred_locations', 'preferred_industries', 'skills'
        ]
    
    def create(self, validated_data):
        skills_data = validated_data.pop('skills', [])
        candidate_profile = CandidateProfile.objects.create(**validated_data)
        
        # Add skills
        for skill_data in skills_data:
            CandidateSkill.objects.create(
                candidate=candidate_profile,
                skill_id=skill_data['skill_id'],
                proficiency_level=skill_data.get('proficiency_level', 'intermediate'),
                years_of_experience=skill_data.get('years_of_experience', 0),
                is_primary=skill_data.get('is_primary', False)
            )
        
        return candidate_profile


class CandidateProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CandidateProfile
        fields = [
            'experience_level', 'education_level', 'current_salary', 'expected_salary',
            'currency', 'years_of_experience', 'current_company', 'current_position',
            'is_available', 'available_from', 'notice_period_days', 'preferred_job_types',
            'preferred_locations', 'preferred_industries'
        ]


class ResumeUploadSerializer(serializers.Serializer):
    """Serializer for resume upload"""
    resume_file = serializers.FileField()
    
    def validate_resume_file(self, value):
        # Validate file type
        allowed_types = ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document']
        if value.content_type not in allowed_types:
            raise serializers.ValidationError("Only PDF and DOCX files are allowed")
        
        # Validate file size (max 10MB)
        if value.size > 10 * 1024 * 1024:
            raise serializers.ValidationError("File size cannot exceed 10MB")
        
        return value


class CandidateSearchSerializer(serializers.Serializer):
    """Serializer for candidate search parameters"""
    query = serializers.CharField(required=False, allow_blank=True)
    location = serializers.CharField(required=False, allow_blank=True)
    experience_level = serializers.ChoiceField(choices=CandidateProfile.EXPERIENCE_LEVELS, required=False)
    education_level = serializers.ChoiceField(choices=CandidateProfile.EDUCATION_LEVELS, required=False)
    skills = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )
    years_of_experience_min = serializers.IntegerField(required=False, min_value=0)
    years_of_experience_max = serializers.IntegerField(required=False, min_value=0)
    salary_expectation_min = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    salary_expectation_max = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    is_available = serializers.BooleanField(required=False)
    
    def validate(self, attrs):
        years_min = attrs.get('years_of_experience_min')
        years_max = attrs.get('years_of_experience_max')
        
        if years_min and years_max and years_min > years_max:
            raise serializers.ValidationError("Minimum years cannot be greater than maximum years")
        
        salary_min = attrs.get('salary_expectation_min')
        salary_max = attrs.get('salary_expectation_max')
        
        if salary_min and salary_max and salary_min > salary_max:
            raise serializers.ValidationError("Minimum salary cannot be greater than maximum salary")
        
        return attrs


class CandidateStatsSerializer(serializers.Serializer):
    """Serializer for candidate statistics"""
    total_candidates = serializers.IntegerField()
    available_candidates = serializers.IntegerField()
    candidates_by_experience = serializers.DictField()
    candidates_by_education = serializers.DictField()
    top_skills = serializers.ListField()
    average_salary_expectation = serializers.DecimalField(max_digits=10, decimal_places=2)
