# paragraphs/tasks.py
import re
from collections import Counter
from datetime import datetime
from celery import shared_task
from django.db import transaction
from django.utils import timezone
from .models import ParagraphSubmission, Paragraph, WordFrequency
from users.models import User


@shared_task(bind=True, max_retries=3)
def process_word_frequencies(self, submission_id):
    """
    Background task to compute word frequencies for a paragraph submission.
    
    This task:
    1. Processes all paragraphs in the submission
    2. Extracts and normalizes words
    3. Updates user's word frequency index
    4. Marks submission as processed
    
    Args:
        submission_id (int): ID of the ParagraphSubmission to process
    
    Returns:
        dict: Processing results with statistics
    """
    try:
        # Get the submission with related data
        submission = ParagraphSubmission.objects.select_related('user').get(
            id=submission_id
        )
        
        print(f"Starting word frequency processing for submission {submission_id}")
        
        # Mark processing as started
        submission.processing_started_at = timezone.now()
        submission.save(update_fields=['processing_started_at'])
        
        # Get all paragraphs in this submission
        paragraphs = submission.paragraphs.all()
        
        if not paragraphs:
            print(f"No paragraphs found for submission {submission_id}")
            return {'error': 'No paragraphs found in submission'}
        
        # Process each paragraph and collect word frequencies
        total_words_processed = 0
        submission_word_frequencies = {}  # word -> {paragraph_id: frequency}
        
        for paragraph in paragraphs:
            print(f"Processing paragraph {paragraph.id}: {len(paragraph.text)} characters")
            
            # Extract and normalize words from paragraph
            word_frequencies = extract_word_frequencies(paragraph.text)
            
            # Update paragraph word count if needed
            calculated_word_count = sum(word_frequencies.values())
            if paragraph.word_count != calculated_word_count:
                paragraph.word_count = calculated_word_count
                paragraph.save(update_fields=['word_count'])
            
            total_words_processed += calculated_word_count
            
            # Aggregate word frequencies for this submission
            for word, frequency in word_frequencies.items():
                if word not in submission_word_frequencies:
                    submission_word_frequencies[word] = {}
                submission_word_frequencies[word][paragraph.id] = frequency
        
        # Update user's global word frequency index
        update_user_word_frequencies(
            user=submission.user,
            submission_word_data=submission_word_frequencies
        )
        
        # Update user statistics
        user = submission.user
        user.total_paragraphs_submitted += paragraphs.count()
        user.total_words_analyzed += total_words_processed
        user.save(update_fields=['total_paragraphs_submitted', 'total_words_analyzed'])
        
        # Mark submission as processed
        submission.is_processed = True
        submission.processing_completed_at = timezone.now()
        submission.save(update_fields=['is_processed', 'processing_completed_at'])
        
        print(f"Completed processing submission {submission_id}: "
              f"{len(submission_word_frequencies)} unique words, "
              f"{total_words_processed} total words")
        
        return {
            'submission_id': submission_id,
            'paragraphs_processed': paragraphs.count(),
            'unique_words': len(submission_word_frequencies),
            'total_words': total_words_processed,
            'processing_time': str(submission.processing_completed_at - submission.processing_started_at)
        }
        
    except ParagraphSubmission.DoesNotExist:
        error_msg = f"Submission {submission_id} not found"
        print(error_msg)
        return {'error': error_msg}
    
    except Exception as exc:
        error_msg = f"Error processing submission {submission_id}: {str(exc)}"
        print(error_msg)
        
        # Retry the task if we haven't exceeded max retries
        if self.request.retries < self.max_retries:
            print(f"Retrying task in 60 seconds (attempt {self.request.retries + 1})")
            raise self.retry(countdown=60, exc=exc)
        
        # Mark submission as failed if all retries exhausted
        try:
            submission = ParagraphSubmission.objects.get(id=submission_id)
            submission.processing_completed_at = timezone.now()
            submission.save(update_fields=['processing_completed_at'])
        except:
            pass
        
        return {'error': error_msg}

# Main Logic
def extract_word_frequencies(text):
    """
    Extract word frequencies from a text string.
    
    Args:
        text (str): Input text to analyze
    
    Returns:
        dict: Dictionary mapping normalized words to their frequencies
    """
    # convert to lowercase and strip whitespace
    text = text.lower().strip()
    
    # Extract words using regex (letters, numbers, hyphens, underscores)
    # This regex matches words that:
    # - Start and end with alphanumeric characters
    # - Can contain hyphens and underscores in the middle
    # - Are at least 2 characters long
    word_pattern = r'\b[a-zA-Z0-9](?:[a-zA-Z0-9_-]*[a-zA-Z0-9])?\b'
    words = re.findall(word_pattern, text)
    
    # Filter words that are at least 2 characters
    words = [word for word in words if len(word) >= 2]
    
    # Count word frequencies
    word_frequencies = Counter(words)
    
    return dict(word_frequencies)


def update_user_word_frequencies(user, submission_word_data):
    """
    Update user's global word frequency index with new submission data.
    
    Args:
        user (User): User object
        submission_word_data (dict): {word: {paragraph_id: frequency}}
    """
    print(f"Updating word frequencies for user {user.username}")
    
    # Use database transaction for consistency
    with transaction.atomic():
        for word, paragraph_frequencies in submission_word_data.items():
            # Get or create word frequency record for this user/word
            word_freq, created = WordFrequency.objects.get_or_create(
                user=user,
                word=word,
                defaults={
                    'frequency': 0,
                    'paragraph_frequencies': {}
                }
            )
            
            # Update frequency and paragraph mapping
            total_frequency_for_word = sum(paragraph_frequencies.values())
            word_freq.frequency += total_frequency_for_word
            
            # Update paragraph frequencies (merge with existing)
            current_paragraph_freqs = word_freq.paragraph_frequencies or {}
            current_paragraph_freqs.update(paragraph_frequencies)
            word_freq.paragraph_frequencies = current_paragraph_freqs
            
            # Save the updated record
            word_freq.save()
            
            if created:
                print(f"Created new word frequency record for '{word}' (frequency: {word_freq.frequency})")
            else:
                print(f"Updated word frequency record for '{word}' (new frequency: {word_freq.frequency})")


@shared_task
def cleanup_old_word_frequencies(days_old=30):
    """
    Optional maintenance task to clean up old or orphaned word frequency data.
    This could be run periodically as a scheduled task.
    
    Args:
        days_old (int): Remove word frequencies older than this many days
    """
    from django.utils import timezone
    from datetime import timedelta
    
    cutoff_date = timezone.now() - timedelta(days=days_old)
    
    # Find word frequencies with no associated paragraphs
    orphaned_frequencies = WordFrequency.objects.filter(
        last_updated__lt=cutoff_date
    )
    
    deleted_count = 0
    for word_freq in orphaned_frequencies:
        # Check if any of the referenced paragraphs still exist
        paragraph_ids = list(word_freq.paragraph_frequencies.keys())
        existing_paragraphs = Paragraph.objects.filter(
            id__in=paragraph_ids
        ).values_list('id', flat=True)
        
        if not existing_paragraphs:
            # No paragraphs exist, safe to delete
            word_freq.delete()
            deleted_count += 1
        else:
            # Some paragraphs still exist, update the frequency data
            existing_ids = set(str(pid) for pid in existing_paragraphs)
            updated_frequencies = {
                pid: freq for pid, freq in word_freq.paragraph_frequencies.items()
                if pid in existing_ids
            }
            word_freq.paragraph_frequencies = updated_frequencies
            word_freq.frequency = sum(updated_frequencies.values())
            word_freq.save()
    
    print(f"Cleaned up {deleted_count} orphaned word frequency records")
    return {'deleted_count': deleted_count}


@shared_task
def recompute_user_word_frequencies(user_id):
    """
    Recompute all word frequencies for a specific user.
    Useful if data gets corrupted or you need to rebuild the index.
    
    Args:
        user_id (int): ID of the user to recompute frequencies for
    """
    try:
        user = User.objects.get(id=user_id)
        
        # Delete existing word frequencies for this user
        WordFrequency.objects.filter(user=user).delete()
        
        # Get all processed submissions for this user
        submissions = ParagraphSubmission.objects.filter(
            user=user,
            is_processed=True
        ).prefetch_related('paragraphs')
        
        total_reprocessed = 0
        
        for submission in submissions:
            # Reset processing status
            submission.is_processed = False
            submission.save(update_fields=['is_processed'])
            
            # Trigger reprocessing
            process_word_frequencies.delay(submission.id)
            total_reprocessed += 1
        
        print(f"Triggered reprocessing of {total_reprocessed} submissions for user {user.username}")
        return {'reprocessed_submissions': total_reprocessed}
        
    except User.DoesNotExist:
        return {'error': f'User {user_id} not found'}