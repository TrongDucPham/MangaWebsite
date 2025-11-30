from django.db import models

class Notification(models.Model):
    user_id = models.IntegerField()  # from Users microservice
    message = models.TextField()
    level = models.CharField(max_length=20, default='info')  # info|success|warning|error
    created_at = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)

    def __str__(self):
        return f"[{self.level}] {self.message} (user_id={self.user_id})"

