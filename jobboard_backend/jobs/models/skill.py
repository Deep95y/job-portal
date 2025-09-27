from django.db import models
from django.core.validators import MinLengthValidator


class Skill(models.Model):
    """
    Model for skills that can be associated with jobs and candidates
    """
    SKILL_CATEGORIES = [
        ('programming', 'Programming Languages'),
        ('framework', 'Frameworks & Libraries'),
        ('database', 'Databases'),
        ('cloud', 'Cloud & DevOps'),
        ('design', 'Design & UI/UX'),
        ('marketing', 'Marketing & Sales'),
        ('management', 'Management & Leadership'),
        ('communication', 'Communication'),
        ('analytics', 'Analytics & Data Science'),
        ('other', 'Other'),
    ]
    
    name = models.CharField(
        max_length=100, 
        unique=True,
        validators=[MinLengthValidator(2)]
    )
    category = models.CharField(max_length=50, choices=SKILL_CATEGORIES, default='other')
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'skills'
        ordering = ['name']
        verbose_name = 'Skill'
        verbose_name_plural = 'Skills'
    
    def __str__(self):
        return f"{self.name} ({self.get_category_display()})"
    
    def save(self, *args, **kwargs):
        self.name = self.name.lower().strip()
        super().save(*args, **kwargs)
