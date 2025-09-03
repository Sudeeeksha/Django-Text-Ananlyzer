# paragraphs/models.py
from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinLengthValidator

User = get_user_model()

class ParagraphSubmission(models.Model):
    """
    Stores a user's text submission containing multiple paragraphs.
    Each submission can contain multiple paragraphs of text.
    """
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='paragraph_submissions'
    )
    title = models.CharField(
        max_length=200, 
        blank=True, 
        help_text="Optional title for this text submission"
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Track processing status
    is_processed = models.BooleanField(
        default=False,
        help_text="Whether word frequency analysis is complete"
    )
    processing_started_at = models.DateTimeField(null=True, blank=True)
    processing_completed_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        title_display = self.title if self.title else f"Submission {self.id}"
        return f"{self.user.username} - {title_display}"
    
    @property
    def total_word_count(self):
        """Calculate total words across all paragraphs in this submission"""
        return sum(p.word_count for p in self.paragraphs.all())
    
    @property
    def paragraph_count(self):
        """Number of paragraphs in this submission"""
        return self.paragraphs.count()
    
    class Meta:
        db_table = 'paragraph_submissions'
        ordering = ['-submitted_at']
        verbose_name = 'Paragraph Submission'
        verbose_name_plural = 'Paragraph Submissions'


class Paragraph(models.Model):
    """
    Individual paragraph within a submission.
    Stores the actual text content and metadata.
    """
    submission = models.ForeignKey(
        ParagraphSubmission,
        on_delete=models.CASCADE,
        related_name='paragraphs'
    )
    text = models.TextField(
        validators=[MinLengthValidator(10)],
        help_text="Paragraph text content (minimum 10 characters)"
    )
    order = models.PositiveIntegerField(
        help_text="Order of this paragraph within the submission"
    )
    word_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of words in this paragraph"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        preview = self.text[:50] + "..." if len(self.text) > 50 else self.text
        return f"Paragraph {self.order}: {preview}"
    
    def save(self, *args, **kwargs):
        """Override save to automatically calculate word count"""
        if self.text:
            # Simple word count - split by whitespace
            self.word_count = len(self.text.split())
        super().save(*args, **kwargs)
    
    class Meta:
        db_table = 'paragraphs'
        ordering = ['submission', 'order']
        unique_together = ['submission', 'order']
        verbose_name = 'Paragraph'
        verbose_name_plural = 'Paragraphs'


class WordFrequency(models.Model):
    """
    Stores word frequency data for efficient searching.
    One record per user per word, aggregated across all their submissions.
    """
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='word_frequencies'
    )
    word = models.CharField(
        max_length=100,
        db_index=True,
        help_text="The word (normalized to lowercase)"
    )
    frequency = models.PositiveIntegerField(
        default=0,
        help_text="Total count of this word across user's paragraphs"
    )
    
    # Track which paragraphs contain this word and their frequencies
    paragraph_frequencies = models.JSONField(
        default=dict,
        help_text="Dict mapping paragraph_id to frequency count in that paragraph"
    )
    
    last_updated = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - '{self.word}' ({self.frequency}x)"
    
    @property
    def paragraph_count(self):
        """Number of paragraphs containing this word"""
        return len(self.paragraph_frequencies)
    
    def get_top_paragraphs(self, limit=10):
        """
        Get top paragraphs where this word appears most frequently.
        Returns list of (paragraph_id, frequency) tuples.
        """
        sorted_paragraphs = sorted(
            self.paragraph_frequencies.items(),
            key=lambda x: x[1],
            reverse=True
        )
        return sorted_paragraphs[:limit]
    
    class Meta:
        db_table = 'word_frequencies'
        unique_together = ['user', 'word']
        indexes = [
            models.Index(fields=['user', 'word']),
            models.Index(fields=['user', 'frequency']),
        ]
        verbose_name = 'Word Frequency'
        verbose_name_plural = 'Word Frequencies'