from .job_view import (
    JobListView, JobDetailView, JobCreateView, JobUpdateView, 
    JobSearchView, JobRecommendationsView
)
from .skill_view import SkillListView, SkillDetailView, SkillCreateView
from .candidate_view import (
    CandidateProfileView, CandidateProfileCreateView, CandidateProfileUpdateView,
    ResumeUploadView, CandidateSearchView, CandidateStatsView
)
from .application_view import (
    ApplicationListView, ApplicationDetailView, ApplicationCreateView,
    ApplicationUpdateView, SavedJobListView, SavedJobCreateView,
    SavedJobDeleteView, JobRecommendationsView
)

__all__ = [
    'JobListView', 'JobDetailView', 'JobCreateView', 'JobUpdateView', 
    'JobSearchView', 'JobRecommendationsView',
    'SkillListView', 'SkillDetailView', 'SkillCreateView',
    'CandidateProfileView', 'CandidateProfileCreateView', 'CandidateProfileUpdateView',
    'ResumeUploadView', 'CandidateSearchView', 'CandidateStatsView',
    'ApplicationListView', 'ApplicationDetailView', 'ApplicationCreateView',
    'ApplicationUpdateView', 'SavedJobListView', 'SavedJobCreateView',
    'SavedJobDeleteView', 'JobRecommendationsView'
]
