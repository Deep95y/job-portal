from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.db.models import Q

from ..models import CandidateProfile, CandidateSkill
from ..serializers import (
    CandidateProfileSerializer, CandidateProfileCreateSerializer, 
    CandidateProfileUpdateSerializer, ResumeUploadSerializer,
    CandidateSearchSerializer, CandidateStatsSerializer
)
from ..services import CandidateService
from ..repositories import CandidateRepository
from ..utils import ResumeParser


class CandidateProfileView(generics.RetrieveAPIView):
    """
    Retrieve candidate profile
    """
    serializer_class = CandidateProfileSerializer
    permission_classes = [IsAuthenticated]
    
    def get_object(self):
        # Users can only view their own profile or public profiles
        if self.request.user.is_candidate:
            return self.request.user.candidate_profile
        else:
            # For companies viewing candidate profiles
            candidate_id = self.kwargs.get('pk')
            return CandidateProfile.objects.get(id=candidate_id)


class CandidateProfileCreateView(generics.CreateAPIView):
    """
    Create candidate profile
    """
    serializer_class = CandidateProfileCreateSerializer
    permission_classes = [IsAuthenticated]
    
    def perform_create(self, serializer):
        # Only candidates can create profiles
        if not self.request.user.is_candidate:
            return Response(
                {'error': 'Only candidates can create profiles'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Check if profile already exists
        if hasattr(self.request.user, 'candidate_profile'):
            return Response(
                {'error': 'Profile already exists'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer.save(user=self.request.user)


class CandidateProfileUpdateView(generics.UpdateAPIView):
    """
    Update candidate profile
    """
    serializer_class = CandidateProfileUpdateSerializer
    permission_classes = [IsAuthenticated]
    
    def get_object(self):
        return self.request.user.candidate_profile


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def upload_resume(request):
    """
    Upload and parse resume
    """
    if not request.user.is_candidate:
        return Response(
            {'error': 'Only candidates can upload resumes'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    serializer = ResumeUploadSerializer(data=request.data)
    if serializer.is_valid():
        resume_file = serializer.validated_data['resume_file']
        
        # Save file to candidate profile
        candidate_profile = request.user.candidate_profile
        candidate_profile.resume_file = resume_file
        candidate_profile.save()
        
        # Parse resume
        try:
            resume_parser = ResumeParser()
            parsed_data = resume_parser.parse_resume(candidate_profile.resume_file.path)
            
            # Update profile with parsed data
            candidate_profile.resume_text = parsed_data['raw_text']
            candidate_profile.resume_skills = str(parsed_data['skills'])
            
            # Update years of experience if found
            if parsed_data.get('experience_years'):
                candidate_profile.years_of_experience = parsed_data['experience_years']
            
            candidate_profile.save()
            
            # Add extracted skills to profile
            skill_service = CandidateService()
            skill_service.add_skills_from_resume(candidate_profile, parsed_data['skills'])
            
            return Response({
                'message': 'Resume uploaded and parsed successfully',
                'parsed_data': {
                    'skills_found': len(parsed_data['skills']),
                    'experience_years': parsed_data.get('experience_years'),
                    'education': parsed_data.get('education', []),
                    'contact_info': parsed_data.get('contact_info', {})
                }
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': f'Error parsing resume: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CandidateSearchView(generics.ListAPIView):
    """
    Search candidates with advanced filters
    """
    serializer_class = CandidateProfileSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        # Only companies can search candidates
        if not self.request.user.is_company:
            return CandidateProfile.objects.none()
        
        queryset = CandidateProfile.objects.filter(is_available=True).select_related('user')
        
        # Get search parameters
        search_serializer = CandidateSearchSerializer(data=self.request.query_params)
        if search_serializer.is_valid():
            data = search_serializer.validated_data
            
            # Text search
            if data.get('query'):
                queryset = queryset.filter(
                    Q(user__first_name__icontains=data['query']) |
                    Q(user__last_name__icontains=data['query']) |
                    Q(current_position__icontains=data['query']) |
                    Q(current_company__icontains=data['query'])
                )
            
            # Location filter
            if data.get('location'):
                queryset = queryset.filter(user__location__icontains=data['location'])
            
            # Experience level filter
            if data.get('experience_level'):
                queryset = queryset.filter(experience_level=data['experience_level'])
            
            # Education level filter
            if data.get('education_level'):
                queryset = queryset.filter(education_level=data['education_level'])
            
            # Skills filter
            if data.get('skills'):
                for skill in data['skills']:
                    queryset = queryset.filter(skills__skill__name__icontains=skill)
            
            # Years of experience filter
            if data.get('years_of_experience_min'):
                queryset = queryset.filter(years_of_experience__gte=data['years_of_experience_min'])
            if data.get('years_of_experience_max'):
                queryset = queryset.filter(years_of_experience__lte=data['years_of_experience_max'])
            
            # Salary expectation filter
            if data.get('salary_expectation_min'):
                queryset = queryset.filter(expected_salary__gte=data['salary_expectation_min'])
            if data.get('salary_expectation_max'):
                queryset = queryset.filter(expected_salary__lte=data['salary_expectation_max'])
            
            # Availability filter
            if data.get('is_available') is not None:
                queryset = queryset.filter(is_available=data['is_available'])
        
        return queryset.order_by('-profile_completion_score', '-last_updated')


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def candidate_statistics(request):
    """
    Get candidate statistics
    """
    if not request.user.is_company:
        return Response(
            {'error': 'Only companies can view candidate statistics'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    candidate_service = CandidateService()
    stats = candidate_service.get_candidate_statistics()
    
    return Response(stats, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_candidate_profile(request):
    """
    Get current user's candidate profile
    """
    if not request.user.is_candidate:
        return Response(
            {'error': 'Only candidates can view their profile'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    try:
        profile = request.user.candidate_profile
        serializer = CandidateProfileSerializer(profile)
        return Response(serializer.data, status=status.HTTP_200_OK)
    except CandidateProfile.DoesNotExist:
        return Response(
            {'error': 'Candidate profile not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_skill_to_profile(request):
    """
    Add a skill to candidate profile
    """
    if not request.user.is_candidate:
        return Response(
            {'error': 'Only candidates can add skills'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    skill_id = request.data.get('skill_id')
    proficiency_level = request.data.get('proficiency_level', 'intermediate')
    years_of_experience = request.data.get('years_of_experience', 0)
    is_primary = request.data.get('is_primary', False)
    
    if not skill_id:
        return Response(
            {'error': 'Skill ID is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        from ..models import Skill
        skill = Skill.objects.get(id=skill_id, is_active=True)
        candidate_profile = request.user.candidate_profile
        
        # Check if skill already exists
        if CandidateSkill.objects.filter(candidate=candidate_profile, skill=skill).exists():
            return Response(
                {'error': 'Skill already added to profile'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Add skill
        CandidateSkill.objects.create(
            candidate=candidate_profile,
            skill=skill,
            proficiency_level=proficiency_level,
            years_of_experience=years_of_experience,
            is_primary=is_primary
        )
        
        return Response({
            'message': 'Skill added successfully',
            'skill': skill.name
        }, status=status.HTTP_201_CREATED)
        
    except Skill.DoesNotExist:
        return Response(
            {'error': 'Skill not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def remove_skill_from_profile(request, skill_id):
    """
    Remove a skill from candidate profile
    """
    if not request.user.is_candidate:
        return Response(
            {'error': 'Only candidates can remove skills'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    try:
        candidate_skill = CandidateSkill.objects.get(
            candidate=request.user.candidate_profile,
            skill_id=skill_id
        )
        candidate_skill.delete()
        
        return Response({
            'message': 'Skill removed successfully'
        }, status=status.HTTP_200_OK)
        
    except CandidateSkill.DoesNotExist:
        return Response(
            {'error': 'Skill not found in profile'},
            status=status.HTTP_404_NOT_FOUND
        )
