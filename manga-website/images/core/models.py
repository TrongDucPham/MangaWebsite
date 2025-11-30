from django.db import models

class MangaImage(models.Model):
    user_id = models.IntegerField()
    title = models.CharField(max_length=200)
    image = models.ImageField(upload_to='manga/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
