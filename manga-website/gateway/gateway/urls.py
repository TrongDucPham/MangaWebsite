"""
URL configuration for gateway project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, re_path
from api import views
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

urlpatterns = [
    path('home/', views.home),
    path('register/', views.register),
    path('profile/', views.user_profile),
    path('logout/', views.logout_view),
    path("login/", views.login_view, name="login"),
    path('admin/', admin.site.urls),
    path("dashboard/", views.dashboard, name="dashboard"),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('manga/', views.manga_page),
    path('manga/<int:manga_id>/', views.manga_detail, name="manga_detail"),
    path('manga/upload/', views.upload_manga),
    path('manga/delete/<int:manga_id>/', views.delete_manga),
    path('manga/comment/<int:manga_id>/', views.add_comment),
    path('notifications/<path:path>/', views.notifications_proxy),
    path('notifications/', views.notifications_proxy),

    # Proxy routes
    re_path(r'^api/users/(?P<path>.*)$', views.users_proxy),
    re_path(r'^api/comments/(?P<path>.*)$', views.comments_proxy),
    re_path(r'^api/notifications/(?P<path>.*)$', views.notifications_proxy),
    re_path(r'^api/images/(?P<path>.*)$', views.images_proxy),
]
