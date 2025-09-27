from django.urls import path
from .views import (
    # Job views
    JobListView, JobDetailView, JobCreateView, JobUpdateView, JobSearchView,
    job_recommendations, apply_for_job, job_applications, my_applications, job_statistics,
    
    # Skill views
    SkillListView, SkillDetailView, SkillCreateView, skill_statistics, 
    popular_skills, skill_categories, suggest_skill,
    
    # Candidate views
    CandidateProfileView, CandidateProfileCreateView, CandidateProfileUpdateView,
    upload_resume, CandidateSearchView, candidate_statistics, my_candidate_profile,
    add_skill_to_profile, remove_skill_from_profile,
    
    # Application views
    ApplicationListView, ApplicationDetailView, ApplicationCreateView, ApplicationUpdateView,
    SavedJobListView, SavedJobCreateView, SavedJobDeleteView, update_application_status,
    application_statistics, schedule_interview, make_offer
)

urlpatterns = [
    # Job URLs
    path('', JobListView.as_view(), name='job-list'),
    path('search/', JobSearchView.as_view(), name='job-search'),
    path('create/', JobCreateView.as_view(), name='job-create'),
    path('recommendations/', job_recommendations, name='job-recommendations'),
    path('statistics/', job_statistics, name='job-statistics'),
    path('<slug:slug>/', JobDetailView.as_view(), name='job-detail'),
    path('<slug:slug>/update/', JobUpdateView.as_view(), name='job-update'),
    path('<slug:slug>/apply/', apply_for_job, name='apply-for-job'),
    path('<slug:slug>/applications/', job_applications, name='job-applications'),
    path('my-applications/', my_applications, name='my-applications'),
    
    # Skill URLs
    path('skills/', SkillListView.as_view(), name='skill-list'),
    path('skills/create/', SkillCreateView.as_view(), name='skill-create'),
    path('skills/statistics/', skill_statistics, name='skill-statistics'),
    path('skills/popular/', popular_skills, name='popular-skills'),
    path('skills/categories/', skill_categories, name='skill-categories'),
    path('skills/suggest/', suggest_skill, name='suggest-skill'),
    path('skills/<int:pk>/', SkillDetailView.as_view(), name='skill-detail'),
    
    # Candidate URLs
    path('candidates/', CandidateSearchView.as_view(), name='candidate-search'),
    path('candidates/statistics/', candidate_statistics, name='candidate-statistics'),
    path('candidates/profile/', my_candidate_profile, name='my-candidate-profile'),
    path('candidates/profile/create/', CandidateProfileCreateView.as_view(), name='candidate-profile-create'),
    path('candidates/profile/update/', CandidateProfileUpdateView.as_view(), name='candidate-profile-update'),
    path('candidates/profile/upload-resume/', upload_resume, name='upload-resume'),
    path('candidates/profile/add-skill/', add_skill_to_profile, name='add-skill-to-profile'),
    path('candidates/profile/remove-skill/<int:skill_id>/', remove_skill_from_profile, name='remove-skill-from-profile'),
    path('candidates/<int:pk>/', CandidateProfileView.as_view(), name='candidate-profile'),
    
    # Application URLs
    path('applications/', ApplicationListView.as_view(), name='application-list'),
    path('applications/create/', ApplicationCreateView.as_view(), name='application-create'),
    path('applications/statistics/', application_statistics, name='application-statistics'),
    path('applications/<int:pk>/', ApplicationDetailView.as_view(), name='application-detail'),
    path('applications/<int:pk>/update/', ApplicationUpdateView.as_view(), name='application-update'),
    path('applications/<int:application_id>/update-status/', update_application_status, name='update-application-status'),
    path('applications/<int:application_id>/schedule-interview/', schedule_interview, name='schedule-interview'),
    path('applications/<int:application_id>/make-offer/', make_offer, name='make-offer'),
    
    # Saved Jobs URLs
    path('saved-jobs/', SavedJobListView.as_view(), name='saved-job-list'),
    path('saved-jobs/create/', SavedJobCreateView.as_view(), name='saved-job-create'),
    path('saved-jobs/<int:pk>/delete/', SavedJobDeleteView.as_view(), name='saved-job-delete'),
]
