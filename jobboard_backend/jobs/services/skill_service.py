from django.db.models import Count, Q
from typing import List, Dict, Any

from ..models import Skill, Job, CandidateProfile
from ..repositories import SkillRepository


class SkillService:
    """
    Service class for skill-related business logic
    """
    
    def __init__(self):
        self.skill_repository = SkillRepository()
    
    def create_skill(self, skill_data: Dict[str, Any]) -> Skill:
        """
        Create a new skill
        """
        return self.skill_repository.create_skill(skill_data)
    
    def get_skill_statistics(self) -> Dict[str, Any]:
        """
        Get skill statistics including demand and usage
        """
        skills = Skill.objects.filter(is_active=True).annotate(
            job_count=Count('jobs', distinct=True),
            candidate_count=Count('candidates', distinct=True)
        )
        
        stats = {
            'total_skills': skills.count(),
            'skills_by_category': {},
            'most_demanded_skills': [],
            'most_common_skills': [],
            'emerging_skills': [],
            'skill_gaps': []
        }
        
        # Skills by category
        for category, _ in Skill.SKILL_CATEGORIES:
            count = skills.filter(category=category).count()
            stats['skills_by_category'][category] = count
        
        # Most demanded skills (by job count)
        most_demanded = skills.order_by('-job_count')[:10]
        stats['most_demanded_skills'] = [
            {
                'skill': skill.name,
                'category': skill.category,
                'job_count': skill.job_count,
                'candidate_count': skill.candidate_count,
                'demand_score': skill.job_count / max(skill.candidate_count, 1)  # Higher ratio = more demand
            }
            for skill in most_demanded
        ]
        
        # Most common skills (by candidate count)
        most_common = skills.order_by('-candidate_count')[:10]
        stats['most_common_skills'] = [
            {
                'skill': skill.name,
                'category': skill.category,
                'job_count': skill.job_count,
                'candidate_count': skill.candidate_count,
                'supply_score': skill.candidate_count / max(skill.job_count, 1)  # Higher ratio = more supply
            }
            for skill in most_common
        ]
        
        # Emerging skills (high job count, low candidate count)
        emerging_skills = skills.filter(
            job_count__gte=5,
            candidate_count__lte=10
        ).order_by('-job_count')[:5]
        
        stats['emerging_skills'] = [
            {
                'skill': skill.name,
                'category': skill.category,
                'job_count': skill.job_count,
                'candidate_count': skill.candidate_count,
                'opportunity_score': skill.job_count / max(skill.candidate_count, 1)
            }
            for skill in emerging_skills
        ]
        
        # Skill gaps (high candidate count, low job count)
        skill_gaps = skills.filter(
            candidate_count__gte=20,
            job_count__lte=5
        ).order_by('-candidate_count')[:5]
        
        stats['skill_gaps'] = [
            {
                'skill': skill.name,
                'category': skill.category,
                'job_count': skill.job_count,
                'candidate_count': skill.candidate_count,
                'gap_score': skill.candidate_count / max(skill.job_count, 1)
            }
            for skill in skill_gaps
        ]
        
        return stats
    
    def get_skill_trends(self, days: int = 30) -> Dict[str, Any]:
        """
        Get skill trends over time
        """
        from django.utils import timezone
        from datetime import timedelta
        
        cutoff_date = timezone.now() - timedelta(days=days)
        
        # Skills in recent jobs
        recent_job_skills = Skill.objects.filter(
            jobs__posted_at__gte=cutoff_date,
            is_active=True
        ).annotate(
            recent_job_count=Count('jobs', filter=Q(jobs__posted_at__gte=cutoff_date))
        ).order_by('-recent_job_count')[:10]
        
        # Skills in recent candidate profiles
        recent_candidate_skills = Skill.objects.filter(
            candidates__created_at__gte=cutoff_date,
            is_active=True
        ).annotate(
            recent_candidate_count=Count('candidates', filter=Q(candidates__created_at__gte=cutoff_date))
        ).order_by('-recent_candidate_count')[:10]
        
        return {
            'trending_in_jobs': [
                {
                    'skill': skill.name,
                    'category': skill.category,
                    'recent_job_count': skill.recent_job_count
                }
                for skill in recent_job_skills
            ],
            'trending_in_candidates': [
                {
                    'skill': skill.name,
                    'category': skill.category,
                    'recent_candidate_count': skill.recent_candidate_count
                }
                for skill in recent_candidate_skills
            ]
        }
    
    def suggest_skills_for_job(self, job_title: str, job_description: str) -> List[Dict[str, Any]]:
        """
        Suggest skills for a job based on title and description
        """
        # This is a simplified implementation
        # In a real system, you might use NLP or machine learning
        
        text = f"{job_title} {job_description}".lower()
        suggested_skills = []
        
        # Get all active skills
        all_skills = Skill.objects.filter(is_active=True)
        
        for skill in all_skills:
            if skill.name.lower() in text:
                suggested_skills.append({
                    'skill': skill,
                    'relevance_score': 1.0,
                    'reason': f"Found in job description"
                })
        
        # Sort by relevance and return top suggestions
        suggested_skills.sort(key=lambda x: x['relevance_score'], reverse=True)
        return suggested_skills[:10]
    
    def suggest_skills_for_candidate(self, candidate_profile: CandidateProfile) -> List[Dict[str, Any]]:
        """
        Suggest skills for a candidate based on their profile
        """
        # Get skills from similar candidates
        similar_candidates = CandidateProfile.objects.filter(
            experience_level=candidate_profile.experience_level,
            education_level=candidate_profile.education_level
        ).exclude(id=candidate_profile.id)
        
        # Get skills that are common among similar candidates
        common_skills = Skill.objects.filter(
            candidates__candidate__in=similar_candidates,
            is_active=True
        ).annotate(
            frequency=Count('candidates', filter=Q(candidates__candidate__in=similar_candidates))
        ).order_by('-frequency')
        
        # Filter out skills the candidate already has
        candidate_skill_names = set(candidate_profile.skills.values_list('skill__name', flat=True))
        suggested_skills = []
        
        for skill in common_skills:
            if skill.name not in candidate_skill_names:
                suggested_skills.append({
                    'skill': skill,
                    'frequency': skill.frequency,
                    'reason': f"Common among {candidate_profile.experience_level} level candidates"
                })
        
        return suggested_skills[:10]
    
    def get_skill_demand_forecast(self, skill: Skill, days: int = 90) -> Dict[str, Any]:
        """
        Get demand forecast for a specific skill
        """
        from django.utils import timezone
        from datetime import timedelta
        
        # Get historical data
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        
        # Jobs requiring this skill over time
        jobs_with_skill = Job.objects.filter(
            required_skills__skill=skill,
            posted_at__gte=start_date,
            posted_at__lte=end_date
        ).order_by('posted_at')
        
        # Calculate trend
        if jobs_with_skill.count() > 1:
            first_half = jobs_with_skill[:jobs_with_skill.count()//2].count()
            second_half = jobs_with_skill[jobs_with_skill.count()//2:].count()
            trend = "increasing" if second_half > first_half else "decreasing"
        else:
            trend = "stable"
        
        return {
            'skill': skill.name,
            'total_jobs': jobs_with_skill.count(),
            'trend': trend,
            'average_jobs_per_week': jobs_with_skill.count() / (days / 7),
            'forecast': {
                'next_30_days': jobs_with_skill.count() * 0.33,  # Rough estimate
                'next_90_days': jobs_with_skill.count()
            }
        }
    
    def merge_duplicate_skills(self, primary_skill: Skill, duplicate_skills: List[Skill]) -> Skill:
        """
        Merge duplicate skills into a primary skill
        """
        # Update all references to use the primary skill
        for duplicate in duplicate_skills:
            # Update job skills
            Job.objects.filter(required_skills__skill=duplicate).update(
                required_skills__skill=primary_skill
            )
            
            # Update candidate skills
            CandidateProfile.objects.filter(skills__skill=duplicate).update(
                skills__skill=primary_skill
            )
            
            # Delete the duplicate skill
            duplicate.delete()
        
        return primary_skill
    
    def get_skill_competition_analysis(self, skill: Skill) -> Dict[str, Any]:
        """
        Analyze competition for a specific skill
        """
        # Get jobs requiring this skill
        jobs_with_skill = Job.objects.filter(required_skills__skill=skill)
        
        # Get candidates with this skill
        candidates_with_skill = CandidateProfile.objects.filter(skills__skill=skill)
        
        # Calculate competition ratio
        total_jobs = jobs_with_skill.count()
        total_candidates = candidates_with_skill.count()
        
        competition_ratio = total_candidates / max(total_jobs, 1)
        
        # Determine competition level
        if competition_ratio > 5:
            competition_level = "High"
        elif competition_ratio > 2:
            competition_level = "Medium"
        else:
            competition_level = "Low"
        
        return {
            'skill': skill.name,
            'total_jobs': total_jobs,
            'total_candidates': total_candidates,
            'competition_ratio': round(competition_ratio, 2),
            'competition_level': competition_level,
            'opportunity_score': 1 / max(competition_ratio, 0.1)  # Higher score = more opportunity
        }
