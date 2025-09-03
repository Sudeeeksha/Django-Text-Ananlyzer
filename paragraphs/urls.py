# paragraphs/urls.py
from django.urls import path
from . import views

app_name = 'paragraphs'

urlpatterns = [
    # Paragraph submission endpoints
    path('submit/', views.submit_paragraphs, name='submit_paragraphs'),
    path('submissions/', views.list_submissions, name='list_submissions'),
    path('submissions/<int:submission_id>/', views.submission_detail, name='submission_detail'),
    path('submissions/<int:submission_id>/delete/', views.delete_submission, name='delete_submission'),
    path('submissions/<int:submission_id>/status/', views.processing_status, name='processing_status'),
    
    # Word search and analysis endpoints
    path('search/', views.search_word, name='search_word'),
    path('words/', views.user_word_frequencies, name='user_word_frequencies'),
]