from django.db import models
from django.contrib.auth.models import User
from django.db.models import F

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    is_custom = models.BooleanField(default=False) # <-- Add this field

    def __str__(self):
        return self.name
    
class Doubt(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    image = models.ImageField(upload_to='doubt_images/', blank=True, null=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def answer_count(self):
        return self.answers.count()

class Answer(models.Model):
    doubt = models.ForeignKey(Doubt, related_name="answers", on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    upvotes = models.IntegerField(default=0)
    downvotes = models.IntegerField(default=0) # <-- Added
    image = models.ImageField(upload_to='answer_images/', blank=True, null=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Answer to {self.doubt.title} by {self.created_by.username}"

    def score(self):
        """Net score (upvotes - downvotes)"""
        return self.upvotes - self.downvotes

class AnswerVote(models.Model):
    VOTE_CHOICES = (
        ("UP", "Upvote"),
        ("DOWN", "Downvote"),
    )
    answer = models.ForeignKey(Answer, related_name="votes", on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    vote_type = models.CharField(
        max_length=10,
        choices=VOTE_CHOICES,
        default="UP"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('answer', 'user')

    def __str__(self):
        return f"{self.user.username} {self.vote_type} {self.answer.id}"