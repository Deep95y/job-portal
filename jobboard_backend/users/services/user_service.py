from django.contrib.auth import get_user_model
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from PIL import Image
import os
import uuid

from ..repositories import UserRepository

User = get_user_model()


class UserService:
    """
    Service class for user-related business logic
    """
    
    def __init__(self):
        self.user_repository = UserRepository()
    
    def get_dashboard_data(self, user):
        """
        Get dashboard data for a user based on their type
        """
        if user.is_candidate:
            return self._get_candidate_dashboard(user)
        elif user.is_company:
            return self._get_company_dashboard(user)
        else:
            return self._get_admin_dashboard(user)
    
    def _get_candidate_dashboard(self, user):
        """
        Get dashboard data for candidate users
        """
        # This would typically include job applications, saved jobs, etc.
        # For now, return basic user info
        return {
            'user_type': 'candidate',
            'user': {
                'id': user.id,
                'name': user.get_full_name(),
                'email': user.email,
                'location': user.location,
                'bio': user.bio,
            },
            'stats': {
                'applications_sent': 0,  # Would be calculated from applications
                'jobs_saved': 0,  # Would be calculated from saved jobs
                'profile_completion': self._calculate_profile_completion(user),
            }
        }
    
    def _get_company_dashboard(self, user):
        """
        Get dashboard data for company users
        """
        return {
            'user_type': 'company',
            'user': {
                'id': user.id,
                'company_name': user.company_name,
                'email': user.email,
                'company_website': user.company_website,
                'company_description': user.company_description,
            },
            'stats': {
                'jobs_posted': 0,  # Would be calculated from jobs
                'applications_received': 0,  # Would be calculated from applications
                'profile_completion': self._calculate_profile_completion(user),
            }
        }
    
    def _get_admin_dashboard(self, user):
        """
        Get dashboard data for admin users
        """
        return {
            'user_type': 'admin',
            'user': {
                'id': user.id,
                'name': user.get_full_name(),
                'email': user.email,
            },
            'stats': {
                'total_users': 0,  # Would be calculated from all users
                'total_jobs': 0,  # Would be calculated from all jobs
                'total_applications': 0,  # Would be calculated from all applications
            }
        }
    
    def _calculate_profile_completion(self, user):
        """
        Calculate profile completion percentage
        """
        required_fields = []
        
        if user.is_candidate:
            required_fields = [
                'first_name', 'last_name', 'email', 'phone_number',
                'location', 'bio', 'date_of_birth'
            ]
        elif user.is_company:
            required_fields = [
                'company_name', 'email', 'phone_number',
                'company_website', 'company_description'
            ]
        
        completed_fields = 0
        for field in required_fields:
            if getattr(user, field, None):
                completed_fields += 1
        
        return int((completed_fields / len(required_fields)) * 100) if required_fields else 0
    
    def upload_profile_picture(self, user, profile_picture):
        """
        Upload and process profile picture
        """
        try:
            # Validate file type
            allowed_types = ['image/jpeg', 'image/png', 'image/gif']
            if profile_picture.content_type not in allowed_types:
                return {
                    'success': False,
                    'error': 'Invalid file type. Only JPEG, PNG, and GIF files are allowed.'
                }
            
            # Validate file size (max 5MB)
            if profile_picture.size > 5 * 1024 * 1024:
                return {
                    'success': False,
                    'error': 'File size too large. Maximum size is 5MB.'
                }
            
            # Generate unique filename
            file_extension = os.path.splitext(profile_picture.name)[1]
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            
            # Process image (resize if needed)
            image = Image.open(profile_picture)
            if image.mode in ('RGBA', 'LA', 'P'):
                image = image.convert('RGB')
            
            # Resize image to max 500x500
            image.thumbnail((500, 500), Image.Resampling.LANCZOS)
            
            # Save processed image
            processed_image = ContentFile(b'')
            image.save(processed_image, format='JPEG', quality=85)
            processed_image.seek(0)
            
            # Delete old profile picture if exists
            if user.profile_picture:
                user.profile_picture.delete(save=False)
            
            # Save new profile picture
            user.profile_picture.save(unique_filename, processed_image, save=True)
            
            return {
                'success': True,
                'profile_picture_url': user.profile_picture.url
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error processing image: {str(e)}'
            }
    
    def verify_user(self, user):
        """
        Verify a user account
        """
        user.is_verified = True
        user.save()
        return True
    
    def deactivate_user(self, user):
        """
        Deactivate a user account
        """
        user.is_active = False
        user.save()
        return True
    
    def get_user_statistics(self, user):
        """
        Get user statistics
        """
        if user.is_candidate:
            return self._get_candidate_statistics(user)
        elif user.is_company:
            return self._get_company_statistics(user)
        return {}
    
    def _get_candidate_statistics(self, user):
        """
        Get candidate-specific statistics
        """
        # This would typically query the jobs app for applications, etc.
        return {
            'total_applications': 0,
            'pending_applications': 0,
            'accepted_applications': 0,
            'rejected_applications': 0,
        }
    
    def _get_company_statistics(self, user):
        """
        Get company-specific statistics
        """
        # This would typically query the jobs app for posted jobs, etc.
        return {
            'total_jobs_posted': 0,
            'active_jobs': 0,
            'total_applications_received': 0,
            'pending_applications': 0,
        }
