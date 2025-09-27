from django.contrib.auth import get_user_model
from django.db.models import Q, Count, Avg
from typing import List, Optional, Dict, Any

from ..models import CandidateProfile, CandidateSkill, WorkExperience, Education

User = get_user_model()


class CandidateRepository:
    """
    Repository class for candidate data access operations
    """
    
    def get_by_id(self, profile_id: int) -> Optional[CandidateProfile]:
        """
        Get candidate profile by ID
        """
        try:
            return CandidateProfile.objects.get(id=profile_id)
        except CandidateProfile.DoesNotExist:
            return None
    
    def get_by_user(self, user: User) -> Optional[CandidateProfile]:
        """
        Get candidate profile by user
        """
        try:
            return user.candidate_profile
        except CandidateProfile.DoesNotExist:
            return None
    
    def get_all_profiles(self, is_available: Optional[bool] = None) -> List[CandidateProfile]:
        """
        Get all candidate profiles, optionally filtered by availability
        """
        queryset = CandidateProfile.objects.all()
        if is_available is not None:
            queryset = queryset.filter(is_available=is_available)
        return list(queryset.select_related('user').order_by('-created_at'))
    
    def get_available_profiles(self, limit: Optional[int] = None) -> List[CandidateProfile]:
        """
        Get available candidate profiles
        """
        queryset = CandidateProfile.objects.filter(is_available=True).select_related('user')
        if limit:
            queryset = queryset[:limit]
        return list(queryset.order_by('-profile_completion_score', '-last_updated'))
    
    def search_profiles(self, query: str, filters: Optional[Dict[str, Any]] = None) -> List[CandidateProfile]:
        """
        Search candidate profiles with text query and filters
        """
        queryset = CandidateProfile.objects.filter(is_available=True).select_related('user')
        
        # Text search
        if query:
            queryset = queryset.filter(
                Q(user__first_name__icontains=query) |
                Q(user__last_name__icontains=query) |
                Q(current_position__icontains=query) |
                Q(current_company__icontains=query)
            )
        
        # Apply filters
        if filters:
            if filters.get('location'):
                queryset = queryset.filter(user__location__icontains=filters['location'])
            
            if filters.get('experience_level'):
                queryset = queryset.filter(experience_level=filters['experience_level'])
            
            if filters.get('education_level'):
                queryset = queryset.filter(education_level=filters['education_level'])
            
            if filters.get('skills'):
                for skill in filters['skills']:
                    queryset = queryset.filter(skills__skill__name__icontains=skill)
            
            if filters.get('years_of_experience_min'):
                queryset = queryset.filter(years_of_experience__gte=filters['years_of_experience_min'])
            
            if filters.get('years_of_experience_max'):
                queryset = queryset.filter(years_of_experience__lte=filters['years_of_experience_max'])
            
            if filters.get('salary_expectation_min'):
                queryset = queryset.filter(expected_salary__gte=filters['salary_expectation_min'])
            
            if filters.get('salary_expectation_max'):
                queryset = queryset.filter(expected_salary__lte=filters['salary_expectation_max'])
        
        return list(queryset.order_by('-profile_completion_score', '-last_updated'))
    
    def get_profiles_by_skills(self, skills: List[str], limit: Optional[int] = None) -> List[CandidateProfile]:
        """
        Get candidate profiles that have specific skills
        """
        queryset = CandidateProfile.objects.filter(
            is_available=True,
            skills__skill__name__in=skills
        ).distinct().select_related('user')
        
        if limit:
            queryset = queryset[:limit]
        
        return list(queryset.order_by('-profile_completion_score'))
    
    def get_profiles_by_location(self, location: str, limit: Optional[int] = None) -> List[CandidateProfile]:
        """
        Get candidate profiles by location
        """
        queryset = CandidateProfile.objects.filter(
            is_available=True,
            user__location__icontains=location
        ).select_related('user')
        
        if limit:
            queryset = queryset[:limit]
        
        return list(queryset.order_by('-profile_completion_score'))
    
    def get_profiles_by_experience_level(self, experience_level: str) -> List[CandidateProfile]:
        """
        Get candidate profiles by experience level
        """
        return list(CandidateProfile.objects.filter(
            experience_level=experience_level,
            is_available=True
        ).select_related('user').order_by('-profile_completion_score'))
    
    def get_profiles_by_education_level(self, education_level: str) -> List[CandidateProfile]:
        """
        Get candidate profiles by education level
        """
        return list(CandidateProfile.objects.filter(
            education_level=education_level,
            is_available=True
        ).select_related('user').order_by('-profile_completion_score'))
    
    def get_recent_profiles(self, days: int = 30, limit: Optional[int] = None) -> List[CandidateProfile]:
        """
        Get candidate profiles created in the last N days
        """
        from django.utils import timezone
        from datetime import timedelta
        
        cutoff_date = timezone.now() - timedelta(days=days)
        queryset = CandidateProfile.objects.filter(
            created_at__gte=cutoff_date,
            is_available=True
        ).select_related('user')
        
        if limit:
            queryset = queryset[:limit]
        
        return list(queryset.order_by('-created_at'))
    
    def get_top_profiles(self, limit: int = 10) -> List[CandidateProfile]:
        """
        Get top candidate profiles by completion score
        """
        return list(CandidateProfile.objects.filter(
            is_available=True
        ).select_related('user').order_by('-profile_completion_score', '-last_updated')[:limit])
    
    def get_profiles_with_incomplete_profiles(self, limit: Optional[int] = None) -> List[CandidateProfile]:
        """
        Get candidate profiles with incomplete information
        """
        queryset = CandidateProfile.objects.filter(
            is_available=True,
            profile_completion_score__lt=70
        ).select_related('user')
        
        if limit:
            queryset = queryset[:limit]
        
        return list(queryset.order_by('profile_completion_score'))
    
    def create_profile(self, profile_data: Dict[str, Any]) -> CandidateProfile:
        """
        Create a new candidate profile
        """
        skills_data = profile_data.pop('skills', [])
        
        profile = CandidateProfile.objects.create(**profile_data)
        
        # Add skills
        for skill_data in skills_data:
            CandidateSkill.objects.create(
                candidate=profile,
                skill_id=skill_data['skill_id'],
                proficiency_level=skill_data.get('proficiency_level', 'intermediate'),
                years_of_experience=skill_data.get('years_of_experience', 0),
                is_primary=skill_data.get('is_primary', False)
            )
        
        return profile
    
    def update_profile(self, profile: CandidateProfile, profile_data: Dict[str, Any]) -> CandidateProfile:
        """
        Update an existing candidate profile
        """
        for field, value in profile_data.items():
            if hasattr(profile, field):
                setattr(profile, field, value)
        profile.save()
        return profile
    
    def delete_profile(self, profile: CandidateProfile) -> bool:
        """
        Soft delete a candidate profile (deactivate)
        """
        profile.is_available = False
        profile.save()
        return True
    
    def get_profile_statistics(self) -> Dict[str, Any]:
        """
        Get candidate profile statistics
        """
        stats = CandidateProfile.objects.aggregate(
            total_profiles=Count('id'),
            available_profiles=Count('id', filter=Q(is_available=True)),
            profiles_with_resumes=Count('id', filter=Q(resume_file__isnull=False)),
            average_completion_score=Avg('profile_completion_score')
        )
        
        # Profiles by experience level
        experience_stats = {}
        for exp_level, _ in CandidateProfile.EXPERIENCE_LEVELS:
            count = CandidateProfile.objects.filter(experience_level=exp_level).count()
            experience_stats[exp_level] = count
        
        # Profiles by education level
        education_stats = {}
        for edu_level, _ in CandidateProfile.EDUCATION_LEVELS:
            count = CandidateProfile.objects.filter(education_level=edu_level).count()
            education_stats[edu_level] = count
        
        stats['profiles_by_experience'] = experience_stats
        stats['profiles_by_education'] = education_stats
        
        return stats
    
    def get_profiles_by_salary_expectation(self, min_salary: float, max_salary: float) -> List[CandidateProfile]:
        """
        Get candidate profiles within a salary expectation range
        """
        return list(CandidateProfile.objects.filter(
            is_available=True,
            expected_salary__gte=min_salary,
            expected_salary__lte=max_salary
        ).select_related('user').order_by('expected_salary'))
    
    def get_profiles_by_years_of_experience(self, min_years: int, max_years: int) -> List[CandidateProfile]:
        """
        Get candidate profiles within a years of experience range
        """
        return list(CandidateProfile.objects.filter(
            is_available=True,
            years_of_experience__gte=min_years,
            years_of_experience__lte=max_years
        ).select_related('user').order_by('-years_of_experience'))
    
    def get_profiles_with_resumes(self, limit: Optional[int] = None) -> List[CandidateProfile]:
        """
        Get candidate profiles that have uploaded resumes
        """
        queryset = CandidateProfile.objects.filter(
            is_available=True,
            resume_file__isnull=False
        ).select_related('user')
        
        if limit:
            queryset = queryset[:limit]
        
        return list(queryset.order_by('-last_updated'))
    
    def get_profiles_without_resumes(self, limit: Optional[int] = None) -> List[CandidateProfile]:
        """
        Get candidate profiles that haven't uploaded resumes
        """
        queryset = CandidateProfile.objects.filter(
            is_available=True,
            resume_file__isnull=True
        ).select_related('user')
        
        if limit:
            queryset = queryset[:limit]
        
        return list(queryset.order_by('-last_updated'))
    
    def get_profiles_by_availability_date(self, available_from_date) -> List[CandidateProfile]:
        """
        Get candidate profiles available from a specific date
        """
        return list(CandidateProfile.objects.filter(
            is_available=True,
            available_from__lte=available_from_date
        ).select_related('user').order_by('available_from'))
    
    def get_profiles_with_short_notice_period(self, max_days: int = 30) -> List[CandidateProfile]:
        """
        Get candidate profiles with short notice period
        """
        return list(CandidateProfile.objects.filter(
            is_available=True,
            notice_period_days__lte=max_days
        ).select_related('user').order_by('notice_period_days'))
    
    def get_profiles_trends(self, days: int = 30) -> Dict[str, Any]:
        """
        Get candidate profile trends over time
        """
        from django.utils import timezone
        from datetime import timedelta
        
        cutoff_date = timezone.now() - timedelta(days=days)
        
        # New profiles
        new_profiles = CandidateProfile.objects.filter(created_at__gte=cutoff_date)
        
        # Profiles by experience level
        experience_trends = {}
        for exp_level, _ in CandidateProfile.EXPERIENCE_LEVELS:
            count = new_profiles.filter(experience_level=exp_level).count()
            experience_trends[exp_level] = count
        
        # Top skills in new profiles
        from ..models import Skill
        top_skills = Skill.objects.filter(
            candidates__candidate__created_at__gte=cutoff_date,
            is_active=True
        ).annotate(
            new_candidate_count=Count('candidates', filter=Q(candidates__candidate__created_at__gte=cutoff_date))
        ).order_by('-new_candidate_count')[:10]
        
        return {
            'new_profiles_count': new_profiles.count(),
            'profiles_by_experience': experience_trends,
            'trending_skills': list(top_skills)
        }
    
    def get_profile_analytics(self, profile: CandidateProfile) -> Dict[str, Any]:
        """
        Get analytics for a specific candidate profile
        """
        from ..models import Application
        
        applications = Application.objects.filter(candidate=profile.user)
        
        analytics = {
            'profile_completion': profile.profile_completion_score,
            'total_applications': applications.count(),
            'applications_by_status': {},
            'average_match_score': 0,
            'application_success_rate': 0,
            'skill_analysis': {},
            'experience_analysis': {},
            'salary_analysis': {}
        }
        
        # Applications by status
        for status_choice in Application.STATUS_CHOICES:
            count = applications.filter(status=status_choice[0]).count()
            analytics['applications_by_status'][status_choice[1]] = count
        
        # Average match score
        avg_score = applications.aggregate(avg_score=Avg('match_score'))['avg_score']
        analytics['average_match_score'] = round(avg_score, 2) if avg_score else 0
        
        # Application success rate
        successful_applications = applications.filter(status='accepted').count()
        total_applications = applications.count()
        if total_applications > 0:
            analytics['application_success_rate'] = round(
                (successful_applications / total_applications) * 100, 2
            )
        
        # Skill analysis
        candidate_skills = profile.skills.all()
        analytics['skill_analysis'] = {
            'total_skills': candidate_skills.count(),
            'primary_skills': candidate_skills.filter(is_primary=True).count(),
            'skill_categories': {}
        }
        
        # Skills by category
        from ..models import Skill
        for category, _ in Skill.SKILL_CATEGORIES:
            count = candidate_skills.filter(skill__category=category).count()
            analytics['skill_analysis']['skill_categories'][category] = count
        
        # Experience analysis
        analytics['experience_analysis'] = {
            'years_of_experience': profile.years_of_experience or 0,
            'experience_level': profile.experience_level,
            'current_position': profile.current_position,
            'current_company': profile.current_company
        }
        
        # Salary analysis
        analytics['salary_analysis'] = {
            'current_salary': profile.current_salary,
            'expected_salary': profile.expected_salary,
            'currency': profile.currency
        }
        
        return analytics
