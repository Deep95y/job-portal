from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status

User = get_user_model()


class UserModelTest(TestCase):
    """Test cases for User model"""
    
    def setUp(self):
        self.user_data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'testpass123',
            'user_type': 'candidate',
            'first_name': 'Test',
            'last_name': 'User'
        }
    
    def test_create_candidate_user(self):
        """Test creating a candidate user"""
        user = User.objects.create_user(**self.user_data)
        self.assertEqual(user.user_type, 'candidate')
        self.assertTrue(user.is_candidate)
        self.assertFalse(user.is_company)
    
    def test_create_company_user(self):
        """Test creating a company user"""
        company_data = self.user_data.copy()
        company_data.update({
            'user_type': 'company',
            'company_name': 'Test Company'
        })
        user = User.objects.create_user(**company_data)
        self.assertEqual(user.user_type, 'company')
        self.assertTrue(user.is_company)
        self.assertFalse(user.is_candidate)
    
    def test_user_display_name(self):
        """Test user display name"""
        user = User.objects.create_user(**self.user_data)
        self.assertEqual(user.get_display_name(), 'Test User')
        
        # Test company display name
        company_data = self.user_data.copy()
        company_data.update({
            'user_type': 'company',
            'company_name': 'Test Company'
        })
        company = User.objects.create_user(**company_data)
        self.assertEqual(company.get_display_name(), 'Test Company')


class UserAPITest(APITestCase):
    """Test cases for User API endpoints"""
    
    def setUp(self):
        self.registration_url = reverse('user-register')
        self.login_url = reverse('user-login')
        self.profile_url = reverse('user-profile')
        
        self.user_data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'testpass123',
            'password_confirm': 'testpass123',
            'user_type': 'candidate',
            'first_name': 'Test',
            'last_name': 'User'
        }
    
    def test_user_registration(self):
        """Test user registration"""
        response = self.client.post(self.registration_url, self.user_data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', response.data)
        self.assertIn('user', response.data)
    
    def test_user_login(self):
        """Test user login"""
        # First create a user
        User.objects.create_user(**self.user_data)
        
        login_data = {
            'email': 'test@example.com',
            'password': 'testpass123'
        }
        
        response = self.client.post(self.login_url, login_data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)
    
    def test_user_profile_access(self):
        """Test user profile access"""
        user = User.objects.create_user(**self.user_data)
        self.client.force_authenticate(user=user)
        
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'test@example.com')
