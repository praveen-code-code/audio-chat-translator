from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, get_user_model, logout as auth_logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.files.storage import default_storage
from django.db.models import Q
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from .models import UserProfile, AudioMessage, ChatRoom
from .forms import UserRegistrationForm, UserProfileForm
from .services import audio_service
import json

User = get_user_model()

def index(request):
    if request.user.is_authenticated:
        return redirect('chat_dashboard')
    return render(request, 'chat/index.html')

def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            
            # Get the preferred language from form
            preferred_language = form.cleaned_data.get('preferred_language', 'en')
            print(f"Registration: Setting language to {preferred_language} for user {user.username}")
            
            # Create or update user profile
            profile, created = UserProfile.objects.get_or_create(
                user=user, 
                defaults={'preferred_language': preferred_language}
            )
            
            if not created:
                profile.preferred_language = preferred_language
                profile.save()
                print(f"Updated existing profile for user {user.username}")
            else:
                print(f"Created new profile for user {user.username}")
            
            username = form.cleaned_data.get('username')
            messages.success(request, f'Account created for {username}!')
            login(request, user)
            return redirect('chat_dashboard')
    else:
        form = UserRegistrationForm()
    return render(request, 'chat/register.html', {'form': form})

def login_view(request):
    if request.user.is_authenticated:
        return redirect('chat_dashboard')
    
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            
            user = authenticate(username=username, password=password)
            
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {username}!')
                
                # Get next URL or default to dashboard
                next_url = request.GET.get('next', 'chat_dashboard')
                return redirect(next_url)
            else:
                messages.error(request, 'Invalid username or password.')
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = AuthenticationForm()
    
    return render(request, 'chat/login.html', {'form': form})

@login_required
def chat_dashboard(request):
    user_profile = request.user.userprofile
    chat_rooms = ChatRoom.objects.filter(participants=request.user, is_active=True)
    recent_messages = AudioMessage.objects.filter(
        Q(sender=request.user) | Q(receiver=request.user)
    ).order_by('-created_at')[:10]
    
    context = {
        'user_profile': user_profile,
        'chat_rooms': chat_rooms,
        'recent_messages': recent_messages,
    }
    return render(request, 'chat/dashboard.html', context)

@login_required
def chat_room(request, room_id):
    room = get_object_or_404(ChatRoom, id=room_id, participants=request.user)
    other_participant = room.get_other_participant(request.user)
    
    if not other_participant:
        messages.error(request, 'No other participant in this chat room.')
        return redirect('chat_dashboard')
    
    messages = AudioMessage.objects.filter(
        Q(sender=request.user, receiver=other_participant) |
        Q(sender=other_participant, receiver=request.user)
    ).order_by('created_at')
    
    context = {
        'room': room,
        'other_participant': other_participant,
        'messages': messages,
    }
    return render(request, 'chat/room.html', context)

@login_required
def profile(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=request.user.userprofile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated!')
            return redirect('chat_dashboard')
    else:
        form = UserProfileForm(instance=request.user.userprofile)
    
    return render(request, 'chat/profile.html', {'form': form})

def logout_view(request):
    auth_logout(request)
    messages.success(request, 'You have been logged out successfully!')
    return redirect('index')

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def upload_audio(request):
    if 'audio' not in request.FILES:
        return Response({'error': 'No audio file provided'}, status=status.HTTP_400_BAD_REQUEST)
    
    audio_file = request.FILES['audio']
    receiver_id = request.data.get('receiver_id')
    
    if not receiver_id:
        return Response({'error': 'Receiver ID is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        receiver = User.objects.get(id=receiver_id)
        sender_profile = request.user.userprofile
        receiver_profile = receiver.userprofile
        
        audio_message = AudioMessage.objects.create(
            sender=request.user,
            receiver=receiver,
            original_audio=audio_file,
            source_language=sender_profile.preferred_language,
            target_language=receiver_profile.preferred_language
        )
        
        audio_service.process_audio_message(audio_message)
        
        return Response({
            'message_id': audio_message.id,
            'status': 'processed' if audio_message.is_processed else 'pending',
            'transcribed_text': audio_message.transcribed_text,
            'translated_text': audio_message.translated_text,
            'translated_audio_url': audio_message.translated_audio.url if audio_message.translated_audio else None
        }, status=status.HTTP_201_CREATED)
        
    except User.DoesNotExist:
        return Response({'error': 'Receiver not found'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_messages(request, user_id):
    try:
        other_user = User.objects.get(id=user_id)
        messages = AudioMessage.objects.filter(
            Q(sender=request.user, receiver=other_user) |
            Q(sender=other_user, receiver=request.user)
        ).order_by('created_at')
        
        message_data = []
        for msg in messages:
            message_data.append({
                'id': msg.id,
                'sender': msg.sender.username,
                'receiver': msg.receiver.username,
                'transcribed_text': msg.transcribed_text,
                'translated_text': msg.translated_text,
                'original_audio_url': msg.original_audio.url,
                'translated_audio_url': msg.translated_audio.url if msg.translated_audio else None,
                'is_processed': msg.is_processed,
                'created_at': msg.created_at.isoformat(),
            })
        
        return Response(message_data)
        
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_users(request):
    users = User.objects.exclude(id=request.user.id)
    user_data = []
    
    for user in users:
        try:
            profile = user.userprofile
            user_data.append({
                'id': user.id,
                'username': user.username,
                'preferred_language': profile.preferred_language,
                'language_display': profile.get_preferred_language_display(),
            })
        except UserProfile.DoesNotExist:
            continue
    
    return Response(user_data)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_chat_room(request):
    user_id = request.data.get('user_id')
    
    if not user_id:
        return Response({'error': 'User ID is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        other_user = User.objects.get(id=user_id)
        
        existing_room = ChatRoom.objects.filter(
            participants=request.user
        ).filter(participants=other_user).first()
        
        if existing_room:
            return Response({'room_id': existing_room.id}, status=status.HTTP_200_OK)
        
        room = ChatRoom.objects.create()
        room.participants.add(request.user, other_user)
        
        return Response({'room_id': room.id}, status=status.HTTP_201_CREATED)
        
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
