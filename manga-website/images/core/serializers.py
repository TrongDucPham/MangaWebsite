from rest_framework import serializers
from .models import MangaImage

class MangaImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = MangaImage
        fields = ['id', 'title', 'image', 'user_id']
