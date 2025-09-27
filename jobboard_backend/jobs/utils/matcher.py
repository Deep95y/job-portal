import logging
import math
from typing import List, Dict, Any, Tuple, Optional
from collections import Counter
from difflib import SequenceMatcher

try:
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    from sklearn.preprocessing import normalize
except ImportError:
    np = None
    TfidfVectorizer = None
    cosine_similarity = None
    normalize = None

from django.contrib.auth import get_user_model
from ..models import Job, CandidateProfile, Skill, Application

User = get_user_model()
logger = logging.getLogger(__name__)


class JobMatcher:
    """
    Job matching system using various algorithms to match candidates with jobs
    """
    
    def __init__(self):
        self.skill_weights = {
            'required': 1.0,
            'preferred': 0.7,
            'nice_to_have': 0.3
        }
        
        self.experience_weights = {
            'exact_match': 1.0,
            'over_qualified': 0.8,
            'under_qualified': 0.6,
            'no_match': 0.0
        }
        
        self.education_weights = {
            'phd': 1.0,
            'master': 0.8,
            'bachelor': 0.6,
            'associate': 0.4,
            'high_school': 0.2,
            'other': 0.1
        }
    
    def calculate_job_match_score(self, candidate: User, job: Job) -> Dict[str, Any]:
        """
        Calculate comprehensive match score between candidate and job
        """
        try:
            if not candidate.is_candidate:
                raise ValueError("User must be a candidate")
            
            candidate_profile = getattr(candidate, 'candidate_profile', None)
            if not candidate_profile:
                return self._create_empty_match_result()
            
            # Calculate individual match components
            skill_match = self._calculate_skill_match(candidate_profile, job)
            experience_match = self._calculate_experience_match(candidate_profile, job)
            education_match = self._calculate_education_match(candidate_profile, job)
            location_match = self._calculate_location_match(candidate, job)
            salary_match = self._calculate_salary_match(candidate_profile, job)
            
            # Calculate overall score with weights
            weights = {
                'skills': 0.35,
                'experience': 0.25,
                'education': 0.15,
                'location': 0.15,
                'salary': 0.10
            }
            
            overall_score = (
                skill_match['score'] * weights['skills'] +
                experience_match['score'] * weights['experience'] +
                education_match['score'] * weights['education'] +
                location_match['score'] * weights['location'] +
                salary_match['score'] * weights['salary']
            )
            
            # Generate match reasons
            match_reasons = self._generate_match_reasons(
                skill_match, experience_match, education_match, 
                location_match, salary_match
            )
            
            return {
                'overall_score': round(overall_score, 2),
                'skill_match': skill_match,
                'experience_match': experience_match,
                'education_match': education_match,
                'location_match': location_match,
                'salary_match': salary_match,
                'match_reasons': match_reasons,
                'recommendation': self._get_recommendation(overall_score),
                'candidate_id': candidate.id,
                'job_id': job.id
            }
            
        except Exception as e:
            logger.error(f"Error calculating job match score: {e}")
            return self._create_empty_match_result()
    
    def _calculate_skill_match(self, candidate_profile: CandidateProfile, job: Job) -> Dict[str, Any]:
        """Calculate skill match between candidate and job"""
        try:
            candidate_skills = set(candidate_profile.skills.values_list('skill__name', flat=True))
            job_skills = job.required_skills.all()
            
            if not job_skills.exists():
                return {
                    'score': 0.5,  # Neutral score if no skills specified
                    'matched_skills': [],
                    'missing_skills': [],
                    'extra_skills': list(candidate_skills),
                    'match_percentage': 50
                }
            
            matched_skills = []
            missing_skills = []
            skill_scores = []
            
            for job_skill in job_skills:
                skill_name = job_skill.skill.name.lower()
                importance = job_skill.importance
                weight = self.skill_weights.get(importance, 0.5)
                
                # Check for exact match
                if skill_name in [s.lower() for s in candidate_skills]:
                    matched_skills.append({
                        'skill': job_skill.skill.name,
                        'importance': importance,
                        'match_type': 'exact'
                    })
                    skill_scores.append(weight)
                else:
                    # Check for similar skills
                    best_match = self._find_similar_skill(skill_name, candidate_skills)
                    if best_match and self._calculate_skill_similarity(skill_name, best_match) > 0.7:
                        matched_skills.append({
                            'skill': job_skill.skill.name,
                            'importance': importance,
                            'match_type': 'similar',
                            'matched_with': best_match
                        })
                        skill_scores.append(weight * 0.7)
                    else:
                        missing_skills.append({
                            'skill': job_skill.skill.name,
                            'importance': importance
                        })
                        skill_scores.append(0)
            
            # Calculate overall skill score
            total_weight = sum(self.skill_weights.get(js.importance, 0.5) for js in job_skills)
            skill_score = sum(skill_scores) / total_weight if total_weight > 0 else 0
            
            # Find extra skills (skills candidate has but job doesn't require)
            job_skill_names = {js.skill.name.lower() for js in job_skills}
            extra_skills = [skill for skill in candidate_skills if skill.lower() not in job_skill_names]
            
            return {
                'score': round(skill_score, 2),
                'matched_skills': matched_skills,
                'missing_skills': missing_skills,
                'extra_skills': extra_skills,
                'match_percentage': round(skill_score * 100, 1)
            }
            
        except Exception as e:
            logger.error(f"Error calculating skill match: {e}")
            return {'score': 0, 'matched_skills': [], 'missing_skills': [], 'extra_skills': [], 'match_percentage': 0}
    
    def _calculate_experience_match(self, candidate_profile: CandidateProfile, job: Job) -> Dict[str, Any]:
        """Calculate experience match between candidate and job"""
        try:
            candidate_years = candidate_profile.years_of_experience or 0
            required_years = job.years_of_experience_required
            
            if required_years == 0:
                return {
                    'score': 1.0,
                    'candidate_years': candidate_years,
                    'required_years': required_years,
                    'match_type': 'no_requirement',
                    'match_percentage': 100
                }
            
            # Calculate match type and score
            if candidate_years >= required_years:
                if candidate_years <= required_years + 2:
                    match_type = 'exact_match'
                    score = self.experience_weights['exact_match']
                else:
                    match_type = 'over_qualified'
                    score = self.experience_weights['over_qualified']
            else:
                if candidate_years >= required_years * 0.7:  # Within 70% of requirement
                    match_type = 'under_qualified'
                    score = self.experience_weights['under_qualified']
                else:
                    match_type = 'no_match'
                    score = self.experience_weights['no_match']
            
            return {
                'score': score,
                'candidate_years': candidate_years,
                'required_years': required_years,
                'match_type': match_type,
                'match_percentage': round(score * 100, 1)
            }
            
        except Exception as e:
            logger.error(f"Error calculating experience match: {e}")
            return {'score': 0, 'candidate_years': 0, 'required_years': 0, 'match_type': 'error', 'match_percentage': 0}
    
    def _calculate_education_match(self, candidate_profile: CandidateProfile, job: Job) -> Dict[str, Any]:
        """Calculate education match between candidate and job"""
        try:
            candidate_education = candidate_profile.education_level
            required_education = job.education_required
            
            if not required_education:
                return {
                    'score': 1.0,
                    'candidate_education': candidate_education,
                    'required_education': required_education,
                    'match_type': 'no_requirement',
                    'match_percentage': 100
                }
            
            # Map education levels to numeric values for comparison
            education_levels = {
                'high_school': 1,
                'associate': 2,
                'bachelor': 3,
                'master': 4,
                'phd': 5,
                'other': 1
            }
            
            candidate_level = education_levels.get(candidate_education, 1)
            required_level = education_levels.get(required_education.lower(), 1)
            
            if candidate_level >= required_level:
                score = 1.0
                match_type = 'meets_requirement'
            else:
                score = candidate_level / required_level
                match_type = 'below_requirement'
            
            return {
                'score': round(score, 2),
                'candidate_education': candidate_education,
                'required_education': required_education,
                'match_type': match_type,
                'match_percentage': round(score * 100, 1)
            }
            
        except Exception as e:
            logger.error(f"Error calculating education match: {e}")
            return {'score': 0, 'candidate_education': None, 'required_education': None, 'match_type': 'error', 'match_percentage': 0}
    
    def _calculate_location_match(self, candidate: User, job: Job) -> Dict[str, Any]:
        """Calculate location match between candidate and job"""
        try:
            candidate_location = candidate.location or ''
            job_location = job.location
            
            if not candidate_location:
                return {
                    'score': 0.5,  # Neutral if no location specified
                    'candidate_location': candidate_location,
                    'job_location': job_location,
                    'match_type': 'unknown',
                    'match_percentage': 50
                }
            
            # Check for remote work compatibility
            if job.is_remote_allowed or job.work_model == 'remote':
                return {
                    'score': 1.0,
                    'candidate_location': candidate_location,
                    'job_location': job_location,
                    'match_type': 'remote_ok',
                    'match_percentage': 100
                }
            
            # Calculate location similarity
            similarity = self._calculate_location_similarity(candidate_location, job_location)
            
            if similarity > 0.8:
                match_type = 'exact_match'
                score = 1.0
            elif similarity > 0.5:
                match_type = 'similar'
                score = 0.7
            else:
                match_type = 'different'
                score = 0.3
            
            return {
                'score': score,
                'candidate_location': candidate_location,
                'job_location': job_location,
                'match_type': match_type,
                'match_percentage': round(score * 100, 1)
            }
            
        except Exception as e:
            logger.error(f"Error calculating location match: {e}")
            return {'score': 0, 'candidate_location': '', 'job_location': '', 'match_type': 'error', 'match_percentage': 0}
    
    def _calculate_salary_match(self, candidate_profile: CandidateProfile, job: Job) -> Dict[str, Any]:
        """Calculate salary match between candidate and job"""
        try:
            candidate_expected = candidate_profile.expected_salary
            job_min = job.salary_min
            job_max = job.salary_max
            
            if not candidate_expected or not job_min:
                return {
                    'score': 0.5,  # Neutral if salary info not available
                    'candidate_expected': candidate_expected,
                    'job_range': f"{job_min or 'N/A'} - {job_max or 'N/A'}",
                    'match_type': 'unknown',
                    'match_percentage': 50
                }
            
            # Calculate salary match
            if job_max:
                job_avg = (job_min + job_max) / 2
            else:
                job_avg = job_min
            
            if candidate_expected <= job_avg * 1.1 and candidate_expected >= job_avg * 0.9:
                match_type = 'exact_match'
                score = 1.0
            elif candidate_expected <= job_avg * 1.2 and candidate_expected >= job_avg * 0.8:
                match_type = 'close_match'
                score = 0.8
            elif candidate_expected > job_avg * 1.2:
                match_type = 'over_expected'
                score = 0.6
            else:
                match_type = 'under_expected'
                score = 0.4
            
            return {
                'score': score,
                'candidate_expected': candidate_expected,
                'job_range': f"{job_min} - {job_max or 'N/A'}",
                'match_type': match_type,
                'match_percentage': round(score * 100, 1)
            }
            
        except Exception as e:
            logger.error(f"Error calculating salary match: {e}")
            return {'score': 0, 'candidate_expected': None, 'job_range': 'N/A', 'match_type': 'error', 'match_percentage': 0}
    
    def _find_similar_skill(self, target_skill: str, candidate_skills: List[str]) -> Optional[str]:
        """Find the most similar skill in candidate's skills"""
        best_match = None
        best_similarity = 0
        
        for skill in candidate_skills:
            similarity = self._calculate_skill_similarity(target_skill, skill)
            if similarity > best_similarity and similarity > 0.7:
                best_similarity = similarity
                best_match = skill
        
        return best_match
    
    def _calculate_skill_similarity(self, skill1: str, skill2: str) -> float:
        """Calculate similarity between two skills"""
        return SequenceMatcher(None, skill1.lower(), skill2.lower()).ratio()
    
    def _calculate_location_similarity(self, location1: str, location2: str) -> float:
        """Calculate similarity between two locations"""
        # Simple implementation - could be enhanced with geocoding
        return SequenceMatcher(None, location1.lower(), location2.lower()).ratio()
    
    def _generate_match_reasons(self, skill_match: Dict, experience_match: Dict, 
                              education_match: Dict, location_match: Dict, 
                              salary_match: Dict) -> List[str]:
        """Generate human-readable match reasons"""
        reasons = []
        
        # Skill reasons
        if skill_match['score'] > 0.8:
            reasons.append(f"Strong skill match ({skill_match['match_percentage']}%)")
        elif skill_match['score'] > 0.5:
            reasons.append(f"Good skill match ({skill_match['match_percentage']}%)")
        else:
            reasons.append(f"Limited skill match ({skill_match['match_percentage']}%)")
        
        # Experience reasons
        if experience_match['match_type'] == 'exact_match':
            reasons.append("Perfect experience level match")
        elif experience_match['match_type'] == 'over_qualified':
            reasons.append("Overqualified - may be a good fit for senior role")
        elif experience_match['match_type'] == 'under_qualified':
            reasons.append("Somewhat underqualified but may still be suitable")
        
        # Location reasons
        if location_match['match_type'] == 'remote_ok':
            reasons.append("Remote work available")
        elif location_match['score'] > 0.7:
            reasons.append("Good location match")
        
        # Salary reasons
        if salary_match['match_type'] == 'exact_match':
            reasons.append("Salary expectations align well")
        
        return reasons
    
    def _get_recommendation(self, overall_score: float) -> str:
        """Get recommendation based on overall score"""
        if overall_score >= 0.8:
            return "Highly Recommended"
        elif overall_score >= 0.6:
            return "Recommended"
        elif overall_score >= 0.4:
            return "Consider"
        else:
            return "Not Recommended"
    
    def _create_empty_match_result(self) -> Dict[str, Any]:
        """Create empty match result for error cases"""
        return {
            'overall_score': 0.0,
            'skill_match': {'score': 0, 'matched_skills': [], 'missing_skills': [], 'extra_skills': [], 'match_percentage': 0},
            'experience_match': {'score': 0, 'candidate_years': 0, 'required_years': 0, 'match_type': 'error', 'match_percentage': 0},
            'education_match': {'score': 0, 'candidate_education': None, 'required_education': None, 'match_type': 'error', 'match_percentage': 0},
            'location_match': {'score': 0, 'candidate_location': '', 'job_location': '', 'match_type': 'error', 'match_percentage': 0},
            'salary_match': {'score': 0, 'candidate_expected': None, 'job_range': 'N/A', 'match_type': 'error', 'match_percentage': 0},
            'match_reasons': ['Unable to calculate match'],
            'recommendation': 'Not Recommended',
            'candidate_id': None,
            'job_id': None
        }
    
    def get_job_recommendations(self, candidate: User, limit: int = 10) -> List[Dict[str, Any]]:
        """Get job recommendations for a candidate"""
        try:
            if not candidate.is_candidate:
                return []
            
            # Get active jobs
            active_jobs = Job.objects.filter(status='active').select_related('company')
            
            recommendations = []
            for job in active_jobs:
                match_result = self.calculate_job_match_score(candidate, job)
                if match_result['overall_score'] > 0.3:  # Only include jobs with decent match
                    recommendations.append({
                        'job': job,
                        'match_score': match_result['overall_score'],
                        'match_details': match_result
                    })
            
            # Sort by match score and return top recommendations
            recommendations.sort(key=lambda x: x['match_score'], reverse=True)
            return recommendations[:limit]
            
        except Exception as e:
            logger.error(f"Error getting job recommendations: {e}")
            return []
    
    def get_candidate_recommendations(self, job: Job, limit: int = 10) -> List[Dict[str, Any]]:
        """Get candidate recommendations for a job"""
        try:
            # Get candidates with profiles
            candidates = User.objects.filter(
                user_type='candidate',
                is_active=True,
                candidate_profile__isnull=False
            ).select_related('candidate_profile')
            
            recommendations = []
            for candidate in candidates:
                match_result = self.calculate_job_match_score(candidate, job)
                if match_result['overall_score'] > 0.3:  # Only include candidates with decent match
                    recommendations.append({
                        'candidate': candidate,
                        'match_score': match_result['overall_score'],
                        'match_details': match_result
                    })
            
            # Sort by match score and return top recommendations
            recommendations.sort(key=lambda x: x['match_score'], reverse=True)
            return recommendations[:limit]
            
        except Exception as e:
            logger.error(f"Error getting candidate recommendations: {e}")
            return []
