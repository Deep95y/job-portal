from django.contrib.auth import get_user_model
from django.db.models import Count, Avg, Q
from typing import List, Dict, Any, Optional

from ..models import CandidateProfile, CandidateSkill, Skill
from ..repositories import CandidateRepository
from ..utils import ResumeParser

User = get_user_model()


class CandidateService:
    """
    Service class for candidate-related business logic
    """
    
    def __init__(self):
        self.candidate_repository = CandidateRepository()
        self.resume_parser = ResumeParser()
    
    def create_candidate_profile(self, user: User, profile_data: Dict[str, Any]) -> CandidateProfile:
        """
        Create a new candidate profile
        """
        if not user.is_candidate:
            raise ValueError("Only candidates can create profiles")
        
        if hasattr(user, 'candidate_profile'):
            raise ValueError("Profile already exists")
        
        profile_data['user'] = user
        profile = self.candidate_repository.create_profile(profile_data)
        
        # Calculate initial profile completion
        profile.calculate_profile_completion()
        
        return profile
    
    def update_candidate_profile(self, profile: CandidateProfile, profile_data: Dict[str, Any]) -> CandidateProfile:
        """
        Update candidate profile
        """
        updated_profile = self.candidate_repository.update_profile(profile, profile_data)
        
        # Recalculate profile completion
        updated_profile.calculate_profile_completion()
        
        return updated_profile
    
    def add_skills_from_resume(self, profile: CandidateProfile, extracted_skills: List[str]) -> None:
        """
        Add skills extracted from resume to candidate profile
        """
        for skill_name in extracted_skills:
            # Try to find existing skill
            try:
                skill = Skill.objects.get(name__iexact=skill_name, is_active=True)
            except Skill.DoesNotExist:
                # Create new skill if it doesn't exist
                skill = Skill.objects.create(
                    name=skill_name.lower(),
                    category='other',
                    is_active=True
                )
            
            # Add skill to candidate profile if not already present
            if not CandidateSkill.objects.filter(candidate=profile, skill=skill).exists():
                CandidateSkill.objects.create(
                    candidate=profile,
                    skill=skill,
                    proficiency_level='intermediate',  # Default level
                    years_of_experience=0,
                    is_primary=False
                )
    
    def get_candidate_statistics(self) -> Dict[str, Any]:
        """
        Get overall candidate statistics
        """
        profiles = CandidateProfile.objects.all()
        
        stats = {
            'total_candidates': profiles.count(),
            'available_candidates': profiles.filter(is_available=True).count(),
            'candidates_by_experience': {},
            'candidates_by_education': {},
            'top_skills': [],
            'average_salary_expectation': 0,
            'profile_completion_stats': {}
        }
        
        # Candidates by experience level
        for exp_level, _ in CandidateProfile.EXPERIENCE_LEVELS:
            count = profiles.filter(experience_level=exp_level).count()
            stats['candidates_by_experience'][exp_level] = count
        
        # Candidates by education level
        for edu_level, _ in CandidateProfile.EDUCATION_LEVELS:
            count = profiles.filter(education_level=edu_level).count()
            stats['candidates_by_education'][edu_level] = count
        
        # Top skills
        top_skills = Skill.objects.filter(
            candidates__isnull=False,
            is_active=True
        ).annotate(
            candidate_count=Count('candidates', distinct=True)
        ).order_by('-candidate_count')[:10]
        
        stats['top_skills'] = [
            {
                'skill': skill.name,
                'category': skill.category,
                'candidate_count': skill.candidate_count
            }
            for skill in top_skills
        ]
        
        # Average salary expectation
        avg_salary = profiles.filter(expected_salary__isnull=False).aggregate(
            avg_salary=Avg('expected_salary')
        )['avg_salary']
        stats['average_salary_expectation'] = round(avg_salary, 2) if avg_salary else 0
        
        # Profile completion stats
        completion_stats = profiles.aggregate(
            avg_completion=Avg('profile_completion_score'),
            min_completion=Avg('profile_completion_score'),
            max_completion=Avg('profile_completion_score')
        )
        stats['profile_completion_stats'] = {
            'average': round(completion_stats['avg_completion'] or 0, 2),
            'minimum': round(completion_stats['min_completion'] or 0, 2),
            'maximum': round(completion_stats['max_completion'] or 0, 2)
        }
        
        return stats
    
    def search_candidates(self, search_params: Dict[str, Any]) -> List[CandidateProfile]:
        """
        Search candidates with various filters
        """
        queryset = CandidateProfile.objects.filter(is_available=True).select_related('user')
        
        # Text search
        if search_params.get('query'):
            query = search_params['query']
            queryset = queryset.filter(
                Q(user__first_name__icontains=query) |
                Q(user__last_name__icontains=query) |
                Q(current_position__icontains=query) |
                Q(current_company__icontains=query)
            )
        
        # Location filter
        if search_params.get('location'):
            queryset = queryset.filter(user__location__icontains=search_params['location'])
        
        # Experience level filter
        if search_params.get('experience_level'):
            queryset = queryset.filter(experience_level=search_params['experience_level'])
        
        # Education level filter
        if search_params.get('education_level'):
            queryset = queryset.filter(education_level=search_params['education_level'])
        
        # Skills filter
        if search_params.get('skills'):
            for skill in search_params['skills']:
                queryset = queryset.filter(skills__skill__name__icontains=skill)
        
        # Years of experience filter
        if search_params.get('years_of_experience_min'):
            queryset = queryset.filter(years_of_experience__gte=search_params['years_of_experience_min'])
        if search_params.get('years_of_experience_max'):
            queryset = queryset.filter(years_of_experience__lte=search_params['years_of_experience_max'])
        
        # Salary expectation filter
        if search_params.get('salary_expectation_min'):
            queryset = queryset.filter(expected_salary__gte=search_params['salary_expectation_min'])
        if search_params.get('salary_expectation_max'):
            queryset = queryset.filter(expected_salary__lte=search_params['salary_expectation_max'])
        
        # Availability filter
        if search_params.get('is_available') is not None:
            queryset = queryset.filter(is_available=search_params['is_available'])
        
        return list(queryset.order_by('-profile_completion_score', '-last_updated'))
    
    def get_candidate_recommendations_for_job(self, job, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get candidate recommendations for a specific job
        """
        from ..utils import JobMatcher
        
        matcher = JobMatcher()
        recommendations = matcher.get_candidate_recommendations(job, limit)
        
        return [
            {
                'candidate': rec['candidate'],
                'match_score': rec['match_score'],
                'match_details': rec['match_details']
            }
            for rec in recommendations
        ]
    
    def get_candidate_analytics(self, candidate: User) -> Dict[str, Any]:
        """
        Get analytics for a specific candidate
        """
        if not candidate.is_candidate:
            raise ValueError("User must be a candidate")
        
        try:
            profile = candidate.candidate_profile
        except CandidateProfile.DoesNotExist:
            raise ValueError("Candidate profile not found")
        
        from ..models import Application
        
        applications = Application.objects.filter(candidate=candidate)
        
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
    
    def suggest_profile_improvements(self, profile: CandidateProfile) -> List[Dict[str, Any]]:
        """
        Suggest improvements for candidate profile
        """
        suggestions = []
        
        # Check profile completion
        if profile.profile_completion_score < 80:
            suggestions.append({
                'type': 'profile_completion',
                'priority': 'high',
                'message': 'Complete your profile to increase visibility',
                'action': 'Fill in missing information'
            })
        
        # Check skills
        if profile.skills.count() < 5:
            suggestions.append({
                'type': 'skills',
                'priority': 'medium',
                'message': 'Add more skills to your profile',
                'action': 'Add relevant technical and soft skills'
            })
        
        # Check resume
        if not profile.resume_file:
            suggestions.append({
                'type': 'resume',
                'priority': 'high',
                'message': 'Upload your resume',
                'action': 'Upload a current resume'
            })
        
        # Check salary expectations
        if not profile.expected_salary:
            suggestions.append({
                'type': 'salary',
                'priority': 'low',
                'message': 'Set your salary expectations',
                'action': 'Add expected salary range'
            })
        
        # Check availability
        if not profile.is_available:
            suggestions.append({
                'type': 'availability',
                'priority': 'medium',
                'message': 'Update your availability status',
                'action': 'Mark yourself as available for opportunities'
            })
        
        return suggestions
    
    def get_candidate_trends(self, days: int = 30) -> Dict[str, Any]:
        """
        Get candidate trends over time
        """
        from django.utils import timezone
        from datetime import timedelta
        
        cutoff_date = timezone.now() - timedelta(days=days)
        
        # New candidates
        new_candidates = CandidateProfile.objects.filter(created_at__gte=cutoff_date)
        
        # Candidates by experience level
        experience_trends = {}
        for exp_level, _ in CandidateProfile.EXPERIENCE_LEVELS:
            count = new_candidates.filter(experience_level=exp_level).count()
            experience_trends[exp_level] = count
        
        # Top skills in new profiles
        top_skills = Skill.objects.filter(
            candidates__candidate__created_at__gte=cutoff_date,
            is_active=True
        ).annotate(
            new_candidate_count=Count('candidates', filter=Q(candidates__candidate__created_at__gte=cutoff_date))
        ).order_by('-new_candidate_count')[:10]
        
        return {
            'new_candidates_count': new_candidates.count(),
            'candidates_by_experience': experience_trends,
            'trending_skills': [
                {
                    'skill': skill.name,
                    'category': skill.category,
                    'new_candidate_count': skill.new_candidate_count
                }
                for skill in top_skills
            ]
        }
