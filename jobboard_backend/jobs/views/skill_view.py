from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.db.models import Count

from ..models import Skill
from ..serializers import SkillSerializer, SkillCreateSerializer, SkillSearchSerializer, SkillStatsSerializer
from ..services import SkillService
from ..repositories import SkillRepository


class SkillListView(generics.ListAPIView):
    """
    List all active skills with search and filtering
    """
    serializer_class = SkillSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        queryset = Skill.objects.filter(is_active=True)
        
        # Search by name
        search_query = self.request.query_params.get('search', '')
        if search_query:
            queryset = queryset.filter(name__icontains=search_query)
        
        # Filter by category
        category = self.request.query_params.get('category', '')
        if category:
            queryset = queryset.filter(category=category)
        
        return queryset.order_by('name')


class SkillDetailView(generics.RetrieveAPIView):
    """
    Retrieve a specific skill
    """
    serializer_class = SkillSerializer
    permission_classes = [AllowAny]
    queryset = Skill.objects.filter(is_active=True)


class SkillCreateView(generics.CreateAPIView):
    """
    Create a new skill (admin only)
    """
    serializer_class = SkillCreateSerializer
    permission_classes = [IsAuthenticated]
    
    def perform_create(self, serializer):
        # Only allow admin users to create skills
        if not self.request.user.is_staff:
            return Response(
                {'error': 'Only admin users can create skills'},
                status=status.HTTP_403_FORBIDDEN
            )
        serializer.save()


@api_view(['GET'])
@permission_classes([AllowAny])
def skill_statistics(request):
    """
    Get skill statistics including demand and usage
    """
    skill_service = SkillService()
    stats = skill_service.get_skill_statistics()
    
    return Response(stats, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def popular_skills(request):
    """
    Get most popular skills
    """
    limit = int(request.query_params.get('limit', 20))
    
    # Get skills with job and candidate counts
    skills = Skill.objects.filter(is_active=True).annotate(
        job_count=Count('jobs', distinct=True),
        candidate_count=Count('candidates', distinct=True)
    ).order_by('-job_count', '-candidate_count')[:limit]
    
    serializer = SkillStatsSerializer(skills, many=True)
    
    return Response({
        'skills': serializer.data,
        'total_count': len(serializer.data)
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def skill_categories(request):
    """
    Get all skill categories with counts
    """
    categories = Skill.objects.filter(is_active=True).values('category').annotate(
        count=Count('id')
    ).order_by('category')
    
    return Response({
        'categories': list(categories),
        'total_categories': len(categories)
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def suggest_skill(request):
    """
    Suggest a new skill (for candidates/companies)
    """
    skill_name = request.data.get('name', '').strip()
    category = request.data.get('category', 'other')
    description = request.data.get('description', '')
    
    if not skill_name:
        return Response(
            {'error': 'Skill name is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Check if skill already exists
    if Skill.objects.filter(name__iexact=skill_name).exists():
        return Response(
            {'error': 'Skill already exists'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Create suggested skill (inactive by default)
    skill = Skill.objects.create(
        name=skill_name,
        category=category,
        description=description,
        is_active=False  # Admin needs to approve
    )
    
    return Response({
        'message': 'Skill suggestion submitted successfully',
        'skill_id': skill.id
    }, status=status.HTTP_201_CREATED)
