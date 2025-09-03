# users/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    """
    Extended User model with additional fields for text analysis system.
    Inherits from Django's AbstractUser which provides:
    - username, email, password
    - first_name, last_name
    - is_active, is_staff, is_superuser
    - date_joined, last_login
    """
    
    # Add custom fields if needed
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Track user's total word analysis activity
    total_paragraphs_submitted = models.PositiveIntegerField(default=0)
    total_words_analyzed = models.PositiveIntegerField(default=0)
    
    def __str__(self):
        return self.username
    
    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'