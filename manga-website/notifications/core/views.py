from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.decorators import action
from .models import Notification
from .serializers import NotificationSerializer

class NotificationViewSet(viewsets.ModelViewSet):
    queryset = Notification.objects.all().order_by('-created_at')
    serializer_class = NotificationSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        user_id = self.request.query_params.get('user_id')
        read = self.request.query_params.get('read')
        if user_id:
            qs = qs.filter(user_id=user_id)
        if read in ['true', 'false']:
            qs = qs.filter(read=(read == 'true'))
        return qs

    @action(detail=False, methods=['post'])
    def bulk_mark_read(self, request):
        user_id = request.data.get('user_id')
        if not user_id:
            return Response({'detail': 'user_id required'}, status=400)
        Notification.objects.filter(user_id=user_id, read=False).update(read=True)
        return Response({'status': 'ok'})
