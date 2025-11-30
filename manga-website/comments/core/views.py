from rest_framework import viewsets
from .models import Comment
from .serializers import CommentSerializer

class CommentViewSet(viewsets.ModelViewSet):
    queryset = Comment.objects.all()
    serializer_class = CommentSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        manga_id = self.request.query_params.get('manga_id')
        if manga_id:
            queryset = queryset.filter(manga_id=manga_id)
        return queryset
