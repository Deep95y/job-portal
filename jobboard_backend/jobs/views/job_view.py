from rest_framework import generics, status, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q

from ..models import Job, Application
from ..serializers import JobSerializer, JobCreateSerializer, JobListSerializer, JobSearchSerializer
from ..services import JobService
from ..repositories import JobRepository
from ..utils import JobMatcher


class JobListView(generics.ListAPIView):
    """
    List all active jobs with filtering and search
    """
    serializer_class = JobListSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['job_type', 'work_model', 'experience_level', 'location']
    search_fields = ['title', 'description', 'company__company_name']
    ordering_fields = ['posted_at', 'salary_min', 'salary_max']
    ordering = ['-posted_at']
    
    def get_queryset(self):
        return Job.objects.filter(status='active').select_related('company')


class JobDetailView(generics.RetrieveAPIView):
    """
    Retrieve a specific job
    """
    serializer_class = JobSerializer
    permission_classes = [AllowAny]
    lookup_field = 'slug'
    
    def get_queryset(self):
        return Job.objects.filter(status='active').select_related('company').prefetch_related('required_skills__skill')


class JobCreateView(generics.CreateAPIView):
    """
    Create a new job posting
    """
    serializer_class = JobCreateSerializer
    permission_classes = [IsAuthenticated]
    
    def perform_create(self, serializer):
        # Ensure only companies can create jobs
        if not self.request.user.is_company:
            return Response(
                {'error': 'Only companies can create job postings'},
                status=status.HTTP_403_FORBIDDEN
            )
        serializer.save(company=self.request.user)


class JobUpdateView(generics.UpdateAPIView):
    """
    Update a job posting
    """
    serializer_class = JobCreateSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        # Only allow the company that created the job to update it
        return Job.objects.filter(company=self.request.user)
    
    def perform_update(self, serializer):
        serializer.save()


class JobSearchView(generics.ListAPIView):
    """
    Advanced job search with multiple filters
    """
    serializer_class = JobListSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        queryset = Job.objects.filter(status='active').select_related('company')
        
        # Get search parameters
        search_serializer = JobSearchSerializer(data=self.request.query_params)
        if search_serializer.is_valid():
            data = search_serializer.validated_data
            
            # Text search
            if data.get('query'):
                queryset = queryset.filter(
                    Q(title__icontains=data['query']) |
                    Q(description__icontains=data['query']) |
                    Q(company__company_name__icontains=data['query'])
                )
            
            # Location filter
            if data.get('location'):
                queryset = queryset.filter(location__icontains=data['location'])
            
            # Job type filter
            if data.get('job_type'):
                queryset = queryset.filter(job_type=data['job_type'])
            
            # Work model filter
            if data.get('work_model'):
                queryset = queryset.filter(work_model=data['work_model'])
            
            # Experience level filter
            if data.get('experience_level'):
                queryset = queryset.filter(experience_level=data['experience_level'])
            
            # Salary range filter
            if data.get('salary_min'):
                queryset = queryset.filter(salary_max__gte=data['salary_min'])
            if data.get('salary_max'):
                queryset = queryset.filter(salary_min__lte=data['salary_max'])
            
            # Skills filter
            if data.get('skills'):
                for skill in data['skills']:
                    queryset = queryset.filter(required_skills__skill__name__icontains=skill)
            
            # Company filter
            if data.get('company'):
                queryset = queryset.filter(company__company_name__icontains=data['company'])
            
            # Posted within days filter
            if data.get('posted_within_days'):
                from django.utils import timezone
                from datetime import timedelta
                cutoff_date = timezone.now() - timedelta(days=data['posted_within_days'])
                queryset = queryset.filter(posted_at__gte=cutoff_date)
        
        return queryset.order_by('-posted_at')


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
    
    matcher = JobMatcher()
    recommendations = matcher.get_job_recommendations(request.user, limit=10)
    
    # Serialize recommendations
    from ..serializers import JobRecommendationSerializer
    recommendation_data = []
    
    for rec in recommendations:
        recommendation_data.append({
            'job': JobListSerializer(rec['job']).data,
            'match_score': rec['match_score'],
            'match_details': rec['match_details']
        })
    
    return Response({
        'recommendations': recommendation_data,
        'total_count': len(recommendation_data)
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def apply_for_job(request, job_slug):
    """
    Apply for a job
    """
    if not request.user.is_candidate:
        return Response(
            {'error': 'Only candidates can apply for jobs'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    try:
        job = Job.objects.get(slug=job_slug, status='active')
    except Job.DoesNotExist:
        return Response(
            {'error': 'Job not found or not active'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Check if already applied
    if Application.objects.filter(job=job, candidate=request.user).exists():
        return Response(
            {'error': 'You have already applied for this job'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Check if job is accepting applications
    if not job.can_accept_applications:
        return Response(
            {'error': 'This job is not currently accepting applications'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Create application
    from ..serializers import ApplicationCreateSerializer
    serializer = ApplicationCreateSerializer(data=request.data, context={'request': request})
    
    if serializer.is_valid():
        application = serializer.save(job=job, candidate=request.user)
        
        # Calculate match score
        matcher = JobMatcher()
        match_result = matcher.calculate_job_match_score(request.user, job)
        
        # Update application with match scores
        application.match_score = match_result['overall_score']
        application.skill_match_percentage = match_result['skill_match']['match_percentage']
        application.experience_match_percentage = match_result['experience_match']['match_percentage']
        application.education_match_percentage = match_result['education_match']['match_percentage']
        application.save()
        
        # Increment job application count
        job.increment_application_count()
        
        return Response({
            'message': 'Application submitted successfully',
            'application_id': application.id,
            'match_score': match_result['overall_score']
        }, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def job_applications(request, job_slug):
    """
    Get applications for a specific job (company only)
    """
    try:
        job = Job.objects.get(slug=job_slug, company=request.user)
    except Job.DoesNotExist:
        return Response(
            {'error': 'Job not found or you do not have permission to view applications'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    applications = Application.objects.filter(job=job).select_related('candidate').order_by('-applied_at')
    
    from ..serializers import ApplicationSerializer
    serializer = ApplicationSerializer(applications, many=True)
    
    return Response({
        'job': JobSerializer(job).data,
        'applications': serializer.data,
        'total_count': applications.count()
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_applications(request):
    """
    Get current user's job applications
    """
    if not request.user.is_candidate:
        return Response(
            {'error': 'Only candidates can view their applications'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    applications = Application.objects.filter(candidate=request.user).select_related('job__company').order_by('-applied_at')
    
    from ..serializers import ApplicationSerializer
    serializer = ApplicationSerializer(applications, many=True)
    
    return Response({
        'applications': serializer.data,
        'total_count': applications.count()
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def job_statistics(request):
    """
    Get job statistics for the authenticated company
    """
    if not request.user.is_company:
        return Response(
            {'error': 'Only companies can view job statistics'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    job_service = JobService()
    stats = job_service.get_company_job_statistics(request.user)
    
    return Response(stats, status=status.HTTP_200_OK)
