from django.db import models

class Comment(models.Model):
    user_id = models.IntegerField()
    manga_id = models.IntegerField()
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

class Rating(models.Model):
    user_id = models.IntegerField()
    manga_id = models.IntegerField()
    score = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

