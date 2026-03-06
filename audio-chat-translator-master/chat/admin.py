from django.contrib import admin
from .models import UserProfile, AudioMessage, ChatRoom

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'preferred_language', 'created_at', 'updated_at')
    list_filter = ('preferred_language', 'created_at')
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('created_at', 'updated_at')

@admin.register(AudioMessage)
class AudioMessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'receiver', 'source_language', 'target_language', 'is_processed', 'created_at')
    list_filter = ('source_language', 'target_language', 'is_processed', 'created_at')
    search_fields = ('sender__username', 'receiver__username', 'transcribed_text', 'translated_text')
    readonly_fields = ('created_at', 'processed_at')
    
    fieldsets = (
        ('Message Info', {
            'fields': ('sender', 'receiver', 'created_at')
        }),
        ('Content', {
            'fields': ('original_audio', 'transcribed_text', 'translated_text', 'translated_audio')
        }),
        ('Language Settings', {
            'fields': ('source_language', 'target_language')
        }),
        ('Processing', {
            'fields': ('is_processed', 'processed_at')
        }),
    )

@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):
    list_display = ('get_participants', 'name', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('participants__username', 'name')
    readonly_fields = ('created_at',)
    
    def get_participants(self, obj):
        return ", ".join([user.username for user in obj.participants.all()])
    get_participants.short_description = 'Participants'
