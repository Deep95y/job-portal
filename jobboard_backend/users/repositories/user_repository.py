from django.contrib.auth import get_user_model
from django.db.models import Q, Count
from typing import List, Optional, Dict, Any

User = get_user_model()


class UserRepository:
    """
    Repository class for user data access operations
    """
    
    def get_by_id(self, user_id: int) -> Optional[User]:
        """
        Get user by ID
        """
        try:
            return User.objects.get(id=user_id)
        except User.DoesNotExist:
            return None
    
    def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email
        """
        try:
            return User.objects.get(email=email)
        except User.DoesNotExist:
            return None
    
    def get_by_username(self, username: str) -> Optional[User]:
        """
        Get user by username
        """
        try:
            return User.objects.get(username=username)
        except User.DoesNotExist:
            return None
    
    def get_all_users(self, user_type: Optional[str] = None) -> List[User]:
        """
        Get all users, optionally filtered by user type
        """
        queryset = User.objects.all()
        if user_type:
            queryset = queryset.filter(user_type=user_type)
        return list(queryset.order_by('-created_at'))
    
    def get_candidates(self, limit: Optional[int] = None) -> List[User]:
        """
        Get all candidate users
        """
        queryset = User.objects.filter(user_type='candidate', is_active=True)
        if limit:
            queryset = queryset[:limit]
        return list(queryset.order_by('-created_at'))
    
    def get_companies(self, limit: Optional[int] = None) -> List[User]:
        """
        Get all company users
        """
        queryset = User.objects.filter(user_type='company', is_active=True)
        if limit:
            queryset = queryset[:limit]
        return list(queryset.order_by('-created_at'))
    
    def search_users(self, query: str, user_type: Optional[str] = None) -> List[User]:
        """
        Search users by name, email, or company name
        """
        queryset = User.objects.filter(
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(email__icontains=query) |
            Q(company_name__icontains=query) |
            Q(username__icontains=query)
        )
        
        if user_type:
            queryset = queryset.filter(user_type=user_type)
        
        return list(queryset.order_by('-created_at'))
    
    def get_verified_users(self, user_type: Optional[str] = None) -> List[User]:
        """
        Get verified users
        """
        queryset = User.objects.filter(is_verified=True, is_active=True)
        if user_type:
            queryset = queryset.filter(user_type=user_type)
        return list(queryset.order_by('-created_at'))
    
    def get_users_by_location(self, location: str, user_type: Optional[str] = None) -> List[User]:
        """
        Get users by location
        """
        queryset = User.objects.filter(location__icontains=location, is_active=True)
        if user_type:
            queryset = queryset.filter(user_type=user_type)
        return list(queryset.order_by('-created_at'))
    
    def get_recent_users(self, days: int = 30, user_type: Optional[str] = None) -> List[User]:
        """
        Get users created in the last N days
        """
        from django.utils import timezone
        from datetime import timedelta
        
        cutoff_date = timezone.now() - timedelta(days=days)
        queryset = User.objects.filter(created_at__gte=cutoff_date, is_active=True)
        
        if user_type:
            queryset = queryset.filter(user_type=user_type)
        
        return list(queryset.order_by('-created_at'))
    
    def get_user_statistics(self) -> Dict[str, Any]:
        """
        Get user statistics
        """
        stats = User.objects.aggregate(
            total_users=Count('id'),
            total_candidates=Count('id', filter=Q(user_type='candidate')),
            total_companies=Count('id', filter=Q(user_type='company')),
            verified_users=Count('id', filter=Q(is_verified=True)),
            active_users=Count('id', filter=Q(is_active=True))
        )
        
        return stats
    
    def update_user(self, user: User, **kwargs) -> User:
        """
        Update user fields
        """
        for field, value in kwargs.items():
            if hasattr(user, field):
                setattr(user, field, value)
        user.save()
        return user
    
    def delete_user(self, user: User) -> bool:
        """
        Soft delete user (deactivate)
        """
        user.is_active = False
        user.save()
        return True
    
    def get_users_with_incomplete_profiles(self, user_type: Optional[str] = None) -> List[User]:
        """
        Get users with incomplete profiles
        """
        queryset = User.objects.filter(is_active=True)
        
        if user_type == 'candidate':
            queryset = queryset.filter(
                Q(user_type='candidate') &
                (Q(first_name__isnull=True) | Q(first_name='') |
                 Q(last_name__isnull=True) | Q(last_name='') |
                 Q(phone_number__isnull=True) | Q(phone_number='') |
                 Q(location__isnull=True) | Q(location=''))
            )
        elif user_type == 'company':
            queryset = queryset.filter(
                Q(user_type='company') &
                (Q(company_name__isnull=True) | Q(company_name='') |
                 Q(phone_number__isnull=True) | Q(phone_number='') |
                 Q(company_website__isnull=True) | Q(company_website=''))
            )
        
        return list(queryset.order_by('-created_at'))
    
    def get_users_by_company_size(self, company_size: str) -> List[User]:
        """
        Get companies by size
        """
        return list(User.objects.filter(
            user_type='company',
            company_size=company_size,
            is_active=True
        ).order_by('-created_at'))
