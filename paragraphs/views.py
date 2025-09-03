# paragraphs/views.py
from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.shortcuts import get_object_or_404
from django.db.models import Q
from .models import ParagraphSubmission, Paragraph, WordFrequency
from .serializers import (
    ParagraphSubmissionCreateSerializer,
    ParagraphSubmissionListSerializer, 
    ParagraphSubmissionDetailSerializer,
    WordSearchSerializer,
    WordFrequencyResultSerializer,
    UserWordFrequencySerializer
)
from .tasks import process_word_frequencies  # We'll create this next


class StandardResultsSetPagination(PageNumberPagination):
    """Custom pagination class"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def submit_paragraphs(request):
    """
    Submit multiple paragraphs for text analysis.
    Triggers background word frequency computation.
    
    POST /api/paragraphs/submit/
    {
        "title": "Optional submission title",
        "paragraphs": [
            "First paragraph text here...",
            "Second paragraph text here...",
            "Third paragraph text here..."
        ]
    }
    """
    serializer = ParagraphSubmissionCreateSerializer(
        data=request.data,
        context={'request': request}
    )
    
    if serializer.is_valid():
        # Create submission and paragraphs
        submission = serializer.save()
        
        # Trigger background task for word frequency analysis
        process_word_frequencies.delay(submission.id)
        
        # Return submission details
        response_serializer = ParagraphSubmissionDetailSerializer(submission)
        
        return Response({
            'message': 'Paragraphs submitted successfully. Word frequency analysis started.',
            'submission': response_serializer.data
        }, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def list_submissions(request):
    """
    List user's paragraph submissions with pagination.
    
    GET /api/paragraphs/submissions/
    Query params:
    - page: Page number (default: 1)
    - page_size: Items per page (default: 20, max: 100)
    """
    submissions = ParagraphSubmission.objects.filter(
        user=request.user
    ).order_by('-submitted_at')
    
    # Apply pagination
    paginator = StandardResultsSetPagination()
    paginated_submissions = paginator.paginate_queryset(submissions, request)
    
    serializer = ParagraphSubmissionListSerializer(paginated_submissions, many=True)
    
    return paginator.get_paginated_response(serializer.data)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def submission_detail(request, submission_id):
    """
    Get detailed view of a specific submission with all paragraphs.
    
    GET /api/paragraphs/submissions/{id}/
    """
    submission = get_object_or_404(
        ParagraphSubmission,
        id=submission_id,
        user=request.user
    )
    
    serializer = ParagraphSubmissionDetailSerializer(submission)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['DELETE'])
@permission_classes([permissions.IsAuthenticated])
def delete_submission(request, submission_id):
    """
    Delete a paragraph submission and all associated data.
    
    DELETE /api/paragraphs/submissions/{id}/
    """
    submission = get_object_or_404(
        ParagraphSubmission,
        id=submission_id,
        user=request.user
    )
    
    submission.delete()
    
    return Response({
        'message': 'Submission deleted successfully'
    }, status=status.HTTP_204_NO_CONTENT)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def search_word(request):
    """
    Search for a word and return top 10 paragraphs where it appears most frequently.
    
    POST /api/paragraphs/search/
    {
        "word": "example"
    }
    """
    serializer = WordSearchSerializer(data=request.data)
    
    if serializer.is_valid():
        search_word = serializer.validated_data['word']
        
        # Get word frequency data for this user and word
        try:
            word_freq = WordFrequency.objects.get(
                user=request.user,
                word=search_word
            )
        except WordFrequency.DoesNotExist:
            return Response({
                'message': f'Word "{search_word}" not found in your submissions.',
                'results': []
            }, status=status.HTTP_200_OK)
        
        # Get top 10 paragraphs
        top_paragraph_data = word_freq.get_top_paragraphs(limit=10)
        
        # Build response data
        results = []
        for paragraph_id, frequency in top_paragraph_data:
            try:
                paragraph = Paragraph.objects.select_related(
                    'submission'
                ).get(id=paragraph_id)
                
                frequency_percentage = (frequency / paragraph.word_count) * 100
                
                results.append({
                    'paragraph_id': paragraph.id,
                    'paragraph_text': paragraph.text,
                    'word_frequency': frequency,
                    'total_words_in_paragraph': paragraph.word_count,
                    'frequency_percentage': round(frequency_percentage, 2),
                    'submission_id': paragraph.submission.id,
                    'submission_title': paragraph.submission.title or f'Submission {paragraph.submission.id}',
                    'submitted_at': paragraph.submission.submitted_at
                })
            except Paragraph.DoesNotExist:
                continue  # Skip if paragraph was deleted
        
        return Response({
            'word': search_word,
            'total_frequency': word_freq.frequency,
            'found_in_paragraphs': len(results),
            'results': results
        }, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def user_word_frequencies(request):
    """
    Get all words analyzed for the current user with their frequencies.
    
    GET /api/paragraphs/words/
    Query params:
    - search: Filter words containing this text
    - min_frequency: Minimum frequency threshold
    """
    word_frequencies = WordFrequency.objects.filter(user=request.user)
    
    # Apply filters
    search = request.GET.get('search')
    if search:
        word_frequencies = word_frequencies.filter(word__icontains=search.lower())
    
    min_frequency = request.GET.get('min_frequency')
    if min_frequency:
        try:
            min_freq = int(min_frequency)
            word_frequencies = word_frequencies.filter(frequency__gte=min_freq)
        except ValueError:
            pass
    
    # Order by frequency (most common first)
    word_frequencies = word_frequencies.order_by('-frequency', 'word')
    
    # Apply pagination
    paginator = StandardResultsSetPagination()
    paginated_words = paginator.paginate_queryset(word_frequencies, request)
    
    serializer = UserWordFrequencySerializer(paginated_words, many=True)
    
    return paginator.get_paginated_response(serializer.data)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def processing_status(request, submission_id):
    """
    Check processing status of a specific submission.
    
    GET /api/paragraphs/submissions/{id}/status/
    """
    submission = get_object_or_404(
        ParagraphSubmission,
        id=submission_id,
        user=request.user
    )
    
    return Response({
        'submission_id': submission.id,
        'is_processed': submission.is_processed,
        'processing_started_at': submission.processing_started_at,
        'processing_completed_at': submission.processing_completed_at,
        'paragraph_count': submission.paragraph_count,
        'total_word_count': submission.total_word_count
    }, status=status.HTTP_200_OK)