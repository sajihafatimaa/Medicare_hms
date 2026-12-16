from django.conf import settings
from django.db import models


class AdminProfile(models.Model):
    """Extra details for an administrator (the 'Admin' table of the proposal).
    Login itself (username / password) stays in Django's built-in auth_user table."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name='admin_profile')
    phone = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f'Admin profile of {self.user}'


class PasswordResetChallenge(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='password_reset_challenge',
    )
    otp_hash = models.CharField(max_length=128, blank=True)
    otp_expires_at = models.DateTimeField(null=True, blank=True)
    resend_available_at = models.DateTimeField(null=True, blank=True)
    failed_attempts = models.PositiveSmallIntegerField(default=0)
    verified_at = models.DateTimeField(null=True, blank=True)
    reset_token_hash = models.CharField(max_length=64, blank=True)
    reset_token_expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
