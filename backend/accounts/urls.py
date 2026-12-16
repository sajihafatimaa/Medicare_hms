from django.urls import path

from .views import (
    ChangePasswordAPIView,
    LoginAPIView,
    LogoutAPIView,
    MeAPIView,
    PasswordResetConfirmAPIView,
    PasswordResetOTPVerifyAPIView,
    PasswordResetRequestAPIView,
    PatientRegisterAPIView,
    RefreshTokenAPIView,
    StaffRegisterAPIView,
)

urlpatterns = [
    path('login/', LoginAPIView.as_view(), name='login'),
    path('staff/register/', StaffRegisterAPIView.as_view(), name='staff-register'),

    path('auth/login/', LoginAPIView.as_view(), name='auth-login'),
    path('auth/register/', PatientRegisterAPIView.as_view(), name='auth-register'),
    path('auth/logout/', LogoutAPIView.as_view(), name='auth-logout'),
    path('auth/refresh/', RefreshTokenAPIView.as_view(), name='auth-refresh'),
    path('auth/change-password/', ChangePasswordAPIView.as_view(), name='auth-change-password'),
    path('auth/password-reset/', PasswordResetRequestAPIView.as_view(), name='auth-password-reset'),
    path('auth/password-reset/verify/', PasswordResetOTPVerifyAPIView.as_view(), name='auth-password-reset-verify'),
    path('auth/password-reset/confirm/', PasswordResetConfirmAPIView.as_view(), name='auth-password-reset-confirm'),
    path('auth/me/', MeAPIView.as_view(), name='auth-me'),
]
