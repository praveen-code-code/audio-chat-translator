from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('dashboard/', views.chat_dashboard, name='chat_dashboard'),
    path('room/<int:room_id>/', views.chat_room, name='chat_room'),
    path('profile/', views.profile, name='profile'),
    path('logout/', views.logout_view, name='logout'),
    
    # API endpoints
    path('api/upload-audio/', views.upload_audio, name='upload_audio'),
    path('api/messages/<int:user_id>/', views.get_messages, name='get_messages'),
    path('api/users/', views.get_users, name='get_users'),
    path('api/create-room/', views.create_chat_room, name='create_chat_room'),
]
