import os
from celery import Celery

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'textanalyzer.settings')

# Create Celery app instance
app = Celery('textanalyzer')

# Configure Celery using settings from Django settings.py
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks in all installed Django apps
app.autodiscover_tasks()

# # Optional: Add a test task to verify Celery is working
# @app.task(bind=True)
# def debug_task(self):
#     """Test task to verify Celery is working"""
#     print(f'Request: {self.request!r}')