# textanalyzer/urls.py
from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse


def api_root(request):
    """API root endpoint with available endpoints"""
    return JsonResponse({
        'message': 'Text Analyzer API',
        'version': '1.0',
        'endpoints': {
            'authentication': {
                'register': '/api/users/auth/register/',
                'login': '/api/users/auth/login/',
                'logout': '/api/users/auth/logout/',
                'profile': '/api/users/auth/profile/',
                'update_profile': '/api/users/auth/profile/update/',
            },
            'paragraphs': {
                'submit': '/api/paragraphs/submit/',
                'list_submissions': '/api/paragraphs/submissions/',
                'submission_detail': '/api/paragraphs/submissions/{id}/',
                'delete_submission': '/api/paragraphs/submissions/{id}/delete/',
                'processing_status': '/api/paragraphs/submissions/{id}/status/',
                'search_word': '/api/paragraphs/search/',
                'user_words': '/api/paragraphs/words/',
            }
        },
        'documentation': {
            'admin_panel': '/admin/',
            'api_root': '/api/',
        }
    })


urlpatterns = [
    # Django admin
    path('admin/', admin.site.urls),
    
    # API root
    path('api/', api_root, name='api_root'),
    
    # API endpoints
    path('api/users/', include('users.urls', namespace='users')),
    path('api/paragraphs/', include('paragraphs.urls', namespace='paragraphs')),
    
    # Root redirect to API
    path('', api_root, name='root'),
]