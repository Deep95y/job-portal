from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status

from jobs.models import Job, Skill, CandidateProfile, Application

User = get_user_model()


class JobModelTest(TestCase):
    """Test cases for Job model"""
    
    def setUp(self):
        self.company = User.objects.create_user(
            username='company',
            email='company@example.com',
            password='testpass123',
            user_type='company',
            company_name='Test Company'
        )
        
        self.job_data = {
            'title': 'Software Engineer',
            'description': 'A software engineering position',
            'company': self.company,
            'location': 'New York',
            'job_type': 'full_time',
            'work_model': 'remote',
            'experience_level': 'mid'
        }
    
    def test_create_job(self):
        """Test creating a job"""
        job = Job.objects.create(**self.job_data)
        self.assertEqual(job.title, 'Software Engineer')
        self.assertEqual(job.company, self.company)
        self.assertTrue(job.is_active)
    
    def test_job_slug_generation(self):
        """Test job slug generation"""
        job = Job.objects.create(**self.job_data)
        self.assertTrue(job.slug)
        self.assertIn('software-engineer', job.slug)
    
    def test_job_can_accept_applications(self):
        """Test job application acceptance logic"""
        job = Job.objects.create(**self.job_data)
        job.status = 'active'
        job.save()
        
        self.assertTrue(job.can_accept_applications)
        
        # Test with max applications reached
        job.application_count = job.max_applications
        job.save()
        self.assertFalse(job.can_accept_applications)


class SkillModelTest(TestCase):
    """Test cases for Skill model"""
    
    def test_create_skill(self):
        """Test creating a skill"""
        skill = Skill.objects.create(
            name='Python',
            category='programming',
            description='Python programming language'
        )
        self.assertEqual(skill.name, 'python')  # Should be lowercased
        self.assertEqual(skill.category, 'programming')
        self.assertTrue(skill.is_active)


class CandidateProfileModelTest(TestCase):
    """Test cases for CandidateProfile model"""
    
    def setUp(self):
        self.candidate = User.objects.create_user(
            username='candidate',
            email='candidate@example.com',
            password='testpass123',
            user_type='candidate',
            first_name='John',
            last_name='Doe'
        )
    
    def test_create_candidate_profile(self):
        """Test creating a candidate profile"""
        profile = CandidateProfile.objects.create(
            user=self.candidate,
            experience_level='mid',
            education_level='bachelor',
            years_of_experience=3
        )
        self.assertEqual(profile.user, self.candidate)
        self.assertEqual(profile.experience_level, 'mid')
    
    def test_profile_completion_calculation(self):
        """Test profile completion calculation"""
        profile = CandidateProfile.objects.create(
            user=self.candidate,
            experience_level='mid',
            education_level='bachelor',
            years_of_experience=3,
            current_position='Software Engineer'
        )
        
        completion = profile.calculate_profile_completion()
        self.assertGreater(completion, 0)
        self.assertLessEqual(completion, 100)


class JobAPITest(APITestCase):
    """Test cases for Job API endpoints"""
    
    def setUp(self):
        self.company = User.objects.create_user(
            username='company',
            email='company@example.com',
            password='testpass123',
            user_type='company',
            company_name='Test Company'
        )
        
        self.job_data = {
            'title': 'Software Engineer',
            'description': 'A software engineering position',
            'location': 'New York',
            'job_type': 'full_time',
            'work_model': 'remote',
            'experience_level': 'mid'
        }
    
    def test_create_job_authenticated(self):
        """Test creating a job when authenticated"""
        self.client.force_authenticate(user=self.company)
        response = self.client.post(reverse('job-create'), self.job_data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['title'], 'Software Engineer')
    
    def test_create_job_unauthenticated(self):
        """Test creating a job when not authenticated"""
        response = self.client.post(reverse('job-create'), self.job_data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_list_jobs(self):
        """Test listing jobs"""
        Job.objects.create(company=self.company, **self.job_data)
        response = self.client.get(reverse('job-list'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)


class ApplicationAPITest(APITestCase):
    """Test cases for Application API endpoints"""
    
    def setUp(self):
        self.company = User.objects.create_user(
            username='company',
            email='company@example.com',
            password='testpass123',
            user_type='company',
            company_name='Test Company'
        )
        
        self.candidate = User.objects.create_user(
            username='candidate',
            email='candidate@example.com',
            password='testpass123',
            user_type='candidate',
            first_name='John',
            last_name='Doe'
        )
        
        self.job = Job.objects.create(
            title='Software Engineer',
            description='A software engineering position',
            company=self.company,
            location='New York',
            job_type='full_time',
            work_model='remote',
            experience_level='mid',
            status='active'
        )
    
    def test_apply_for_job(self):
        """Test applying for a job"""
        self.client.force_authenticate(user=self.candidate)
        
        application_data = {
            'cover_letter': 'I am interested in this position'
        }
        
        response = self.client.post(
            reverse('apply-for-job', kwargs={'job_slug': self.job.slug}),
            application_data
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('application_id', response.data)
    
    def test_apply_for_job_duplicate(self):
        """Test applying for the same job twice"""
        self.client.force_authenticate(user=self.candidate)
        
        # Create first application
        Application.objects.create(
            job=self.job,
            candidate=self.candidate,
            cover_letter='First application'
        )
        
        application_data = {
            'cover_letter': 'Second application'
        }
        
        response = self.client.post(
            reverse('apply-for-job', kwargs={'job_slug': self.job.slug}),
            application_data
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
