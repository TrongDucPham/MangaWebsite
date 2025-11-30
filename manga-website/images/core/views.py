from rest_framework import viewsets
from .models import MangaImage
from .serializers import MangaImageSerializer

class MangaImageViewSet(viewsets.ModelViewSet):
    queryset = MangaImage.objects.all()
    serializer_class = MangaImageSerializer
