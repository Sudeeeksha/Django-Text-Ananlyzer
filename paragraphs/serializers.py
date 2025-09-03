# paragraphs/serializers.py
from rest_framework import serializers
from .models import ParagraphSubmission, Paragraph, WordFrequency


class ParagraphSerializer(serializers.ModelSerializer):
    """
    Serializer for individual paragraphs within a submission.
    """
    word_count = serializers.ReadOnlyField()
    
    class Meta:
        model = Paragraph
        fields = ('id', 'text', 'order', 'word_count', 'created_at')
        read_only_fields = ('id', 'word_count', 'created_at')


class ParagraphSubmissionCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating new paragraph submissions.
    Accepts multiple paragraphs as a list of text strings.
    """
    paragraphs = serializers.ListField(
        child=serializers.CharField(min_length=10, max_length=10000),
        min_length=1,
        max_length=50,
        help_text="List of paragraph texts (1-50 paragraphs, 10-10000 chars each)"
    )

    class Meta:
        model = ParagraphSubmission
        fields = ('title', 'paragraphs')
        extra_kwargs = {
            'title': {'required': False, 'allow_blank': True}
        }

    def create(self, validated_data):
        """Create submission with multiple paragraphs"""
        paragraphs_data = validated_data.pop('paragraphs')
        user = self.context['request'].user
        
        # Create the submission
        submission = ParagraphSubmission.objects.create(
            user=user,
            **validated_data
        )
        
        # Create paragraphs
        paragraph_objects = []
        for order, text in enumerate(paragraphs_data, 1):
            paragraph_objects.append(
                Paragraph(
                    submission=submission,
                    text=text.strip(),
                    order=order
                )
            )
        
        # Bulk create paragraphs for efficiency
        Paragraph.objects.bulk_create(paragraph_objects)
        
        return submission


class ParagraphSubmissionListSerializer(serializers.ModelSerializer):
    """
    Serializer for listing paragraph submissions (summary view).
    """
    paragraph_count = serializers.ReadOnlyField()
    total_word_count = serializers.ReadOnlyField()
    user = serializers.StringRelatedField()

    class Meta:
        model = ParagraphSubmission
        fields = (
            'id', 'title', 'user', 'submitted_at', 'is_processed',
            'paragraph_count', 'total_word_count'
        )


class ParagraphSubmissionDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for detailed paragraph submission view.
    Includes all paragraphs within the submission.
    """
    paragraphs = ParagraphSerializer(many=True, read_only=True)
    paragraph_count = serializers.ReadOnlyField()
    total_word_count = serializers.ReadOnlyField()
    user = serializers.StringRelatedField()

    class Meta:
        model = ParagraphSubmission
        fields = (
            'id', 'title', 'user', 'submitted_at', 'updated_at',
            'is_processed', 'processing_started_at', 'processing_completed_at',
            'paragraph_count', 'total_word_count', 'paragraphs'
        )


class WordSearchSerializer(serializers.Serializer):
    """
    Serializer for word search requests.
    """
    word = serializers.CharField(
        max_length=100,
        help_text="Word to search for (case insensitive)"
    )

    def validate_word(self, value):
        """Normalize and validate search word"""
        # Convert to lowercase and strip whitespace
        word = value.lower().strip()
        
        # Basic validation - only letters and numbers allowed
        if not word.replace(' ', '').replace('-', '').replace('_', '').isalnum():
            raise serializers.ValidationError(
                "Search word can only contain letters, numbers, spaces, hyphens, and underscores."
            )
        
        if len(word) < 2:
            raise serializers.ValidationError(
                "Search word must be at least 2 characters long."
            )
            
        return word


class WordFrequencyResultSerializer(serializers.Serializer):
    """
    Serializer for word frequency search results.
    Returns top paragraphs where the search word appears most frequently.
    """
    paragraph_id = serializers.IntegerField()
    paragraph_text = serializers.CharField()
    word_frequency = serializers.IntegerField()
    total_words_in_paragraph = serializers.IntegerField()
    frequency_percentage = serializers.FloatField()
    submission_id = serializers.IntegerField()
    submission_title = serializers.CharField()
    submitted_at = serializers.DateTimeField()


class UserWordFrequencySerializer(serializers.ModelSerializer):
    """
    Serializer for user's word frequency data.
    Shows all words a user has analyzed.
    """
    paragraph_count = serializers.ReadOnlyField()

    class Meta:
        model = WordFrequency
        fields = (
            'word', 'frequency', 'paragraph_count', 'last_updated'
        )