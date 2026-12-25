from django.contrib import admin

from .models import AdminProfile, PasswordResetChallenge


@admin.register(PasswordResetChallenge)
class PasswordResetChallengeAdmin(admin.ModelAdmin):
    list_display = ('user', 'failed_attempts', 'otp_expires_at', 'verified_at', 'updated_at')
    readonly_fields = ('otp_hash', 'reset_token_hash', 'created_at', 'updated_at')


admin.site.register(AdminProfile)
