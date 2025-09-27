from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db.models import Q

from ..models import Application, SavedJob, JobRecommendation
from ..serializers import (
    ApplicationSerializer, ApplicationCreateSerializer, ApplicationUpdateSerializer,
    SavedJobSerializer, SavedJobCreateSerializer, JobRecommendationSerializer
)
from ..services import ApplicationService
from ..repositories import ApplicationRepository


class ApplicationListView(generics.ListAPIView):
    """
    List applications for the authenticated user
    """
    serializer_class = ApplicationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_candidate:
            # Candidates see their own applications
            return Application.objects.filter(candidate=self.request.user).select_related('job__company')
        elif self.request.user.is_company:
            # Companies see applications for their jobs
            return Application.objects.filter(job__company=self.request.user).select_related('candidate')
        else:
            return Application.objects.none()


class ApplicationDetailView(generics.RetrieveUpdateAPIView):
    """
    Retrieve or update a specific application
    """
    serializer_class = ApplicationUpdateSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_candidate:
            return Application.objects.filter(candidate=self.request.user)
        elif self.request.user.is_company:
            return Application.objects.filter(job__company=self.request.user)
        else:
            return Application.objects.none()
    
    def get_serializer_class(self):
        if self.request.method == 'GET':
            return ApplicationSerializer
        return ApplicationUpdateSerializer


class ApplicationCreateView(generics.CreateAPIView):
    """
    Create a new application
    """
    serializer_class = ApplicationCreateSerializer
    permission_classes = [IsAuthenticated]
    
    def perform_create(self, serializer):
        # Only candidates can create applications
        if not self.request.user.is_candidate:
            return Response(
                {'error': 'Only candidates can create applications'},
                status=status.HTTP_403_FORBIDDEN
            )
        serializer.save(candidate=self.request.user)


class SavedJobListView(generics.ListAPIView):
    """
    List saved jobs for the authenticated candidate
    """
    serializer_class = SavedJobSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_candidate:
            return SavedJob.objects.filter(candidate=self.request.user).select_related('job__company')
        return SavedJob.objects.none()


class SavedJobCreateView(generics.CreateAPIView):
    """
    Save a job for later
    """
    serializer_class = SavedJobCreateSerializer
    permission_classes = [IsAuthenticated]
    
    def perform_create(self, serializer):
        # Only candidates can save jobs
        if not self.request.user.is_candidate:
            return Response(
                {'error': 'Only candidates can save jobs'},
                status=status.HTTP_403_FORBIDDEN
            )
        serializer.save(candidate=self.request.user)


class SavedJobDeleteView(generics.DestroyAPIView):
    """
    Remove a saved job
    """
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_candidate:
            return SavedJob.objects.filter(candidate=self.request.user)
        return SavedJob.objects.none()


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def job_recommendations(request):
    """
    Get job recommendations for the authenticated candidate
    """
    if not request.user.is_candidate:
        return Response(
            {'error': 'Only candidates can get job recommendations'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    from ..utils import JobMatcher
    matcher = JobMatcher()
    recommendations = matcher.get_job_recommendations(request.user, limit=10)
    
    # Serialize recommendations
    recommendation_data = []
    for rec in recommendations:
        recommendation_data.append({
            'job': {
                'id': rec['job'].id,
                'title': rec['job'].title,
                'company_name': rec['job'].company.company_name,
                'location': rec['job'].location,
                'job_type': rec['job'].job_type,
                'work_model': rec['job'].work_model,
                'salary_range': rec['job'].get_salary_range_display(),
                'slug': rec['job'].slug
            },
            'match_score': rec['match_score'],
            'match_details': rec['match_details']
        })
    
    return Response({
        'recommendations': recommendation_data,
        'total_count': len(recommendation_data)
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_application_status(request, application_id):
    """
    Update application status (company only)
    """
    if not request.user.is_company:
        return Response(
            {'error': 'Only companies can update application status'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    try:
        application = Application.objects.get(
            id=application_id,
            job__company=request.user
        )
    except Application.DoesNotExist:
        return Response(
            {'error': 'Application not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    new_status = request.data.get('status')
    notes = request.data.get('notes', '')
    
    if not new_status:
        return Response(
            {'error': 'Status is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Update status
    application.update_status(new_status, updated_by=request.user, notes=notes)
    
    return Response({
        'message': 'Application status updated successfully',
        'new_status': new_status
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def application_statistics(request):
    """
    Get application statistics
    """
    if request.user.is_candidate:
        # Candidate statistics
        applications = Application.objects.filter(candidate=request.user)
        total_applications = applications.count()
        pending_applications = applications.filter(status__in=['submitted', 'under_review', 'shortlisted']).count()
        accepted_applications = applications.filter(status='accepted').count()
        rejected_applications = applications.filter(status='rejected').count()
        
        avg_match_score = applications.aggregate(avg_score=models.Avg('match_score'))['avg_score'] or 0
        
        success_rate = (accepted_applications / total_applications * 100) if total_applications > 0 else 0
        
        return Response({
            'total_applications': total_applications,
            'pending_applications': pending_applications,
            'accepted_applications': accepted_applications,
            'rejected_applications': rejected_applications,
            'average_match_score': round(avg_match_score, 2),
            'success_rate': round(success_rate, 2)
        }, status=status.HTTP_200_OK)
    
    elif request.user.is_company:
        # Company statistics
        applications = Application.objects.filter(job__company=request.user)
        total_applications = applications.count()
        
        applications_by_status = {}
        for status_choice in Application.STATUS_CHOICES:
            count = applications.filter(status=status_choice[0]).count()
            applications_by_status[status_choice[1]] = count
        
        avg_match_score = applications.aggregate(avg_score=models.Avg('match_score'))['avg_score'] or 0
        
        # Top candidates by match score
        top_candidates = applications.order_by('-match_score')[:5]
        top_candidates_data = []
        for app in top_candidates:
            top_candidates_data.append({
                'candidate_name': app.candidate.get_full_name(),
                'job_title': app.job.title,
                'match_score': app.match_score,
                'status': app.status
            })
        
        return Response({
            'total_applications_received': total_applications,
            'applications_by_status': applications_by_status,
            'average_match_score': round(avg_match_score, 2),
            'top_candidates': top_candidates_data
        }, status=status.HTTP_200_OK)
    
    else:
        return Response(
            {'error': 'Invalid user type'},
            status=status.HTTP_403_FORBIDDEN
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def schedule_interview(request, application_id):
    """
    Schedule an interview for an application
    """
    if not request.user.is_company:
        return Response(
            {'error': 'Only companies can schedule interviews'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    try:
        application = Application.objects.get(
            id=application_id,
            job__company=request.user
        )
    except Application.DoesNotExist:
        return Response(
            {'error': 'Application not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    interview_datetime = request.data.get('interview_datetime')
    interview_notes = request.data.get('interview_notes', '')
    
    if not interview_datetime:
        return Response(
            {'error': 'Interview datetime is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Update application
    application.interview_scheduled_at = interview_datetime
    application.interview_notes = interview_notes
    application.status = 'interview_scheduled'
    application.save()
    
    return Response({
        'message': 'Interview scheduled successfully',
        'interview_datetime': interview_datetime
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def make_offer(request, application_id):
    """
    Make an offer to a candidate
    """
    if not request.user.is_company:
        return Response(
            {'error': 'Only companies can make offers'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    try:
        application = Application.objects.get(
            id=application_id,
            job__company=request.user
        )
    except Application.DoesNotExist:
        return Response(
            {'error': 'Application not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    offer_salary = request.data.get('offer_salary')
    offer_currency = request.data.get('offer_currency', 'USD')
    offer_details = request.data.get('offer_details', '')
    response_deadline = request.data.get('response_deadline')
    
    if not offer_salary:
        return Response(
            {'error': 'Offer salary is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Update application
    application.offer_salary = offer_salary
    application.offer_currency = offer_currency
    application.offer_details = offer_details
    application.offer_response_deadline = response_deadline
    application.status = 'offer_made'
    application.offer_made_at = timezone.now()
    application.save()
    
    return Response({
        'message': 'Offer made successfully',
        'offer_salary': offer_salary,
        'offer_currency': offer_currency
    }, status=status.HTTP_200_OK)
