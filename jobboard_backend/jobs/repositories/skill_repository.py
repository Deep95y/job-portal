from django.db.models import Q, Count
from typing import List, Optional, Dict, Any

from ..models import Skill


class SkillRepository:
    """
    Repository class for skill data access operations
    """
    
    def get_by_id(self, skill_id: int) -> Optional[Skill]:
        """
        Get skill by ID
        """
        try:
            return Skill.objects.get(id=skill_id)
        except Skill.DoesNotExist:
            return None
    
    def get_by_name(self, name: str) -> Optional[Skill]:
        """
        Get skill by name (case insensitive)
        """
        try:
            return Skill.objects.get(name__iexact=name)
        except Skill.DoesNotExist:
            return None
    
    def get_all_skills(self, is_active: Optional[bool] = None) -> List[Skill]:
        """
        Get all skills, optionally filtered by active status
        """
        queryset = Skill.objects.all()
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active)
        return list(queryset.order_by('name'))
    
    def get_active_skills(self, limit: Optional[int] = None) -> List[Skill]:
        """
        Get active skills
        """
        queryset = Skill.objects.filter(is_active=True)
        if limit:
            queryset = queryset[:limit]
        return list(queryset.order_by('name'))
    
    def search_skills(self, query: str, category: Optional[str] = None) -> List[Skill]:
        """
        Search skills by name or description
        """
        queryset = Skill.objects.filter(
            is_active=True,
            name__icontains=query
        )
        
        if category:
            queryset = queryset.filter(category=category)
        
        return list(queryset.order_by('name'))
    
    def get_skills_by_category(self, category: str) -> List[Skill]:
        """
        Get skills by category
        """
        return list(Skill.objects.filter(
            category=category,
            is_active=True
        ).order_by('name'))
    
    def get_popular_skills(self, limit: int = 20) -> List[Skill]:
        """
        Get most popular skills (by usage in jobs and candidate profiles)
        """
        skills = Skill.objects.filter(is_active=True).annotate(
            job_count=Count('jobs', distinct=True),
            candidate_count=Count('candidates', distinct=True)
        ).order_by('-job_count', '-candidate_count')[:limit]
        
        return list(skills)
    
    def get_emerging_skills(self, limit: int = 10) -> List[Skill]:
        """
        Get emerging skills (high job demand, low candidate supply)
        """
        skills = Skill.objects.filter(
            is_active=True,
            jobs__isnull=False
        ).annotate(
            job_count=Count('jobs', distinct=True),
            candidate_count=Count('candidates', distinct=True)
        ).filter(
            job_count__gte=5,
            candidate_count__lte=10
        ).order_by('-job_count')[:limit]
        
        return list(skills)
    
    def get_skill_gaps(self, limit: int = 10) -> List[Skill]:
        """
        Get skill gaps (high candidate supply, low job demand)
        """
        skills = Skill.objects.filter(
            is_active=True,
            candidates__isnull=False
        ).annotate(
            job_count=Count('jobs', distinct=True),
            candidate_count=Count('candidates', distinct=True)
        ).filter(
            candidate_count__gte=20,
            job_count__lte=5
        ).order_by('-candidate_count')[:limit]
        
        return list(skills)
    
    def get_skills_by_demand(self, limit: int = 20) -> List[Skill]:
        """
        Get skills ordered by job demand
        """
        skills = Skill.objects.filter(is_active=True).annotate(
            job_count=Count('jobs', distinct=True)
        ).order_by('-job_count')[:limit]
        
        return list(skills)
    
    def get_skills_by_supply(self, limit: int = 20) -> List[Skill]:
        """
        Get skills ordered by candidate supply
        """
        skills = Skill.objects.filter(is_active=True).annotate(
            candidate_count=Count('candidates', distinct=True)
        ).order_by('-candidate_count')[:limit]
        
        return list(skills)
    
    def create_skill(self, skill_data: Dict[str, Any]) -> Skill:
        """
        Create a new skill
        """
        return Skill.objects.create(**skill_data)
    
    def update_skill(self, skill: Skill, skill_data: Dict[str, Any]) -> Skill:
        """
        Update an existing skill
        """
        for field, value in skill_data.items():
            if hasattr(skill, field):
                setattr(skill, field, value)
        skill.save()
        return skill
    
    def delete_skill(self, skill: Skill) -> bool:
        """
        Soft delete a skill (deactivate)
        """
        skill.is_active = False
        skill.save()
        return True
    
    def get_skill_statistics(self) -> Dict[str, Any]:
        """
        Get skill statistics
        """
        stats = Skill.objects.aggregate(
            total_skills=Count('id'),
            active_skills=Count('id', filter=Q(is_active=True)),
            inactive_skills=Count('id', filter=Q(is_active=False))
        )
        
        # Skills by category
        category_stats = {}
        for category, _ in Skill.SKILL_CATEGORIES:
            count = Skill.objects.filter(category=category, is_active=True).count()
            category_stats[category] = count
        
        stats['skills_by_category'] = category_stats
        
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
            'trending_in_jobs': list(recent_job_skills),
            'trending_in_candidates': list(recent_candidate_skills)
        }
    
    def get_skill_competition_analysis(self, skill: Skill) -> Dict[str, Any]:
        """
        Analyze competition for a specific skill
        """
        job_count = skill.jobs.count()
        candidate_count = skill.candidates.count()
        
        competition_ratio = candidate_count / max(job_count, 1)
        
        if competition_ratio > 5:
            competition_level = "High"
        elif competition_ratio > 2:
            competition_level = "Medium"
        else:
            competition_level = "Low"
        
        return {
            'skill': skill.name,
            'job_count': job_count,
            'candidate_count': candidate_count,
            'competition_ratio': round(competition_ratio, 2),
            'competition_level': competition_level,
            'opportunity_score': 1 / max(competition_ratio, 0.1)
        }
    
    def get_related_skills(self, skill: Skill, limit: int = 5) -> List[Skill]:
        """
        Get skills related to the given skill (same category)
        """
        return list(Skill.objects.filter(
            category=skill.category,
            is_active=True
        ).exclude(id=skill.id).order_by('name')[:limit])
    
    def get_skill_suggestions(self, partial_name: str, limit: int = 10) -> List[Skill]:
        """
        Get skill suggestions based on partial name
        """
        return list(Skill.objects.filter(
            name__icontains=partial_name,
            is_active=True
        ).order_by('name')[:limit])
    
    def merge_skills(self, primary_skill: Skill, duplicate_skills: List[Skill]) -> Skill:
        """
        Merge duplicate skills into a primary skill
        """
        # This would require updating all references to the duplicate skills
        # Implementation would depend on the specific requirements
        for duplicate in duplicate_skills:
            # Update job skills
            duplicate.jobs.update(skill=primary_skill)
            
            # Update candidate skills
            duplicate.candidates.update(skill=primary_skill)
            
            # Delete the duplicate
            duplicate.delete()
        
        return primary_skill
    
    def get_skills_needing_approval(self) -> List[Skill]:
        """
        Get skills that need admin approval (inactive skills)
        """
        return list(Skill.objects.filter(is_active=False).order_by('-created_at'))
    
    def approve_skill(self, skill: Skill) -> Skill:
        """
        Approve a skill (activate it)
        """
        skill.is_active = True
        skill.save()
        return skill
    
    def get_skill_usage_stats(self, skill: Skill) -> Dict[str, Any]:
        """
        Get usage statistics for a specific skill
        """
        return {
            'job_count': skill.jobs.count(),
            'candidate_count': skill.candidates.count(),
            'recent_job_count': skill.jobs.filter(
                posted_at__gte=timezone.now() - timedelta(days=30)
            ).count(),
            'recent_candidate_count': skill.candidates.filter(
                created_at__gte=timezone.now() - timedelta(days=30)
            ).count()
        }
