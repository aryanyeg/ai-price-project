# ai_price/models.py
from django.db import models


class AnalysisFeedback(models.Model):
    """
    Stores user feedback (1-5 stars) for a specific AI analysis result.
    """
    score = models.IntegerField(help_text="User score from 1 to 5")

    # Changed to TextField to ensure we can force UTF-8 storage (readable Persian)
    ai_data = models.TextField(help_text="Subset of the AI output in JSON format")

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Score: {self.score} - {self.created_at}"