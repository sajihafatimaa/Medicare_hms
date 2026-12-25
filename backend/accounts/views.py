import hashlib
import hmac
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.models import Group, User
from django.core.cache import cache
from django.core.mail import send_mail
from django.db import transaction
from django.contrib.auth.hashers import check_password, make_password
from django.utils import timezone

from rest_framework import serializers, status
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from hospital.models import Patient, log_activity
from .models import PasswordResetChallenge

from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    PatientRegisterSerializer,
    StaffRegisterSerializer,
    generate_unique_username,
    normalize_email,
    validate_strong_password,
)

ROLE_DESTINATIONS = {
    'Admin': '/portal/dashboard.html',
    'Doctor': '/doctor/dashboard.html',
    'Patient': '/patient/dashboard.html',
}


def get_user_role(user):
    """Determine authoritative backend role from the authenticated User."""
    if not user or not user.is_authenticated or not user.is_active:
        return None
    if user.is_superuser:
        return 'Admin'
    if user.groups.filter(name='Doctor').exists() and hasattr(user, 'doctor_profile'):
        return 'Doctor'
    if hasattr(user, 'patient_profile'):
        return 'Patient'
    return None


def build_user_payload(user, role):
    full_name = f'{user.first_name} {user.last_name}'.strip() or user.username
    payload = {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'full_name': full_name,
        'phone': getattr(getattr(user, 'admin_profile', None), 'phone', ''),
        'role': role,
        'destination': ROLE_DESTINATIONS.get(role),
    }
    if role == 'Doctor' and hasattr(user, 'doctor_profile'):
        doc = user.doctor_profile
        payload['doctor'] = {
            'id': doc.id,
            'full_name': doc.full_name,
            'specialization': doc.specialization,
            'department_name': doc.department.name if doc.department else '',
        }
    elif role == 'Patient' and hasattr(user, 'patient_profile'):
        pat = user.patient_profile
        payload['patient'] = {
            'id': pat.id,
            'code': pat.code,
            'full_name': pat.full_name,
            'phone': pat.phone,
            'gender': pat.gender,
        }
        payload['phone'] = pat.phone
    return payload


class LoginAPIView(APIView):
    """POST /api/auth/login/  -> email + password login with backend role detection."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']
        password = serializer.validated_data['password']

        ip = request.META.get('REMOTE_ADDR', 'unknown')
        ip_digest = hashlib.sha256(f'{ip}:{email}'.encode('utf-8')).hexdigest()
        throttle_key = f'login-fail:{ip_digest}'
        if not getattr(settings, 'IS_TESTING', False):
            failed_count = cache.get(throttle_key, 0)
            if failed_count >= 10:
                return Response(
                    {'error': 'Too many failed login attempts. Please try again in 5 minutes.'},
                    status=status.HTTP_429_TOO_MANY_REQUESTS,
                )

        user = authenticate(request=request, email=email, password=password)
        if user is None:
            if not getattr(settings, 'IS_TESTING', False):
                if cache.add(throttle_key, 1, timeout=300):
                    pass
                else:
                    try:
                        cache.incr(throttle_key)
                    except ValueError:
                        cache.set(throttle_key, 1, timeout=300)
            return Response(
                {'error': 'Invalid email or password.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not getattr(settings, 'IS_TESTING', False):
            cache.delete(throttle_key)

        role = get_user_role(user)
        if role is None:
            return Response(
                {'error': 'This account is not linked to an active Admin, Doctor, or Patient profile.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        token, _ = Token.objects.get_or_create(user=user)
        user_data = build_user_payload(user, role)
        return Response({
            'message': 'Login successful',
            'token': token.key,
            **user_data,
        })


class PatientRegisterAPIView(APIView):
    """POST /api/auth/register/ -> Public self-registration strictly for Patient accounts."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = PatientRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        email = data['email']
        username = generate_unique_username(email, prefix='patient')
        user = User.objects.create_user(
            username=username,
            email=email,
            password=data['password'],
            first_name=data['first_name'],
            last_name=data.get('last_name', ''),
            is_active=True,
            is_staff=False,
            is_superuser=False,
        )
        patient_group, _ = Group.objects.get_or_create(name='Patient')
        user.groups.add(patient_group)

        patient = Patient.objects.create(
            user=user,
            first_name=data['first_name'],
            last_name=data.get('last_name', ''),
            gender=data['gender'],
            date_of_birth=data.get('date_of_birth'),
            phone=data['phone'],
            email=email,
            address=data.get('address', ''),
            blood_group=data.get('blood_group', ''),
        )
        log_activity(user, 'Registered', 'Patient', patient.pk, f'Patient "{patient}" registered online')

        token = Token.objects.create(user=user)
        user_data = build_user_payload(user, 'Patient')
        return Response(
            {
                'message': 'Patient account created successfully.',
                'token': token.key,
                **user_data,
            },
            status=status.HTTP_201_CREATED,
        )


class StaffRegisterAPIView(APIView):
    """Admin-only staff account helper (Doctors must be created via /api/admin/doctors/)."""

    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = StaffRegisterSerializer(data=request.data)
        if serializer.is_valid():
            username = serializer.validated_data['username']
            email = serializer.validated_data['email']
            password = serializer.validated_data['password']
            role = serializer.validated_data['role']

            user = User.objects.create_user(username=username, email=email, password=password)
            group, _ = Group.objects.get_or_create(name=role)
            user.groups.add(group)

            return Response(
                {
                    'message': 'Staff account created successfully',
                    'username': user.username,
                    'email': user.email,
                    'role': role,
                },
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LogoutAPIView(APIView):
    """POST /api/auth/logout/ -> revoke current token."""

    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.auth:
            request.auth.delete()
        return Response({'message': 'Logged out successfully. Token revoked.'})


class RefreshTokenAPIView(APIView):
    """POST /api/auth/refresh/ -> rotate auth token."""

    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.auth:
            request.auth.delete()
        token = Token.objects.create(user=request.user)
        return Response({'message': 'Token refreshed', 'token': token.key})


class ChangePasswordAPIView(APIView):
    """POST /api/auth/change-password/ -> authenticated user updates own password."""

    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save(update_fields=['password'])
        Token.objects.filter(user=user).delete()
        new_token = Token.objects.create(user=user)
        return Response({
            'message': 'Password updated successfully.',
            'token': new_token.key,
        })


def _allow_password_reset_attempt(key, limit, window=3600):
    if cache.add(key, 1, timeout=window):
        return True
    try:
        return cache.incr(key) <= limit
    except ValueError:
        cache.set(key, 1, timeout=window)
        return True


def _reset_throttle_keys(request, email=''):
    ip = request.META.get('REMOTE_ADDR', 'unknown')
    keys = [f'password-reset:ip:{ip}']
    if email:
        digest = hashlib.sha256(email.encode('utf-8')).hexdigest()
        keys.append(f'password-reset:email:{digest}')
    return keys


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        return normalize_email(value)


class PasswordResetOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.RegexField(regex=r'^\d{6}$')

    def validate_email(self, value):
        return normalize_email(value)


class PasswordResetConfirmSerializer(serializers.Serializer):
    reset_token = serializers.CharField()
    new_password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
        return attrs


class PasswordResetRequestAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']
        generic_message = 'If an account with that email exists, a verification code will be sent.'

        allowed = True
        for key in _reset_throttle_keys(request, email):
            limit = 20 if ':ip:' in key else 10
            if not _allow_password_reset_attempt(key, limit):
                allowed = False
        if not allowed:
            return Response({'message': generic_message})

        now = timezone.now()
        otp = f'{secrets.randbelow(1_000_000):06d}'
        email_to_send = None
        with transaction.atomic():
            user = User.objects.select_for_update().filter(email__iexact=email, is_active=True).first()
            if user:
                challenge, _ = PasswordResetChallenge.objects.get_or_create(user=user)
                challenge = PasswordResetChallenge.objects.select_for_update().get(pk=challenge.pk)
                if not challenge.resend_available_at or challenge.resend_available_at <= now:
                    challenge.otp_hash = make_password(otp)
                    challenge.otp_expires_at = now + timedelta(minutes=5)
                    challenge.resend_available_at = now + timedelta(seconds=60)
                    challenge.failed_attempts = 0
                    challenge.verified_at = None
                    challenge.reset_token_hash = ''
                    challenge.reset_token_expires_at = None
                    challenge.save()
                    email_to_send = user.email

        if email_to_send:
            logger = logging.getLogger(__name__)
            if settings.EMAIL_BACKEND == 'django.core.mail.backends.console.EmailBackend':
                logger.warning(
                    'SMTP is not configured in backend/.env. Printing password reset OTP email to server console.'
                )
            try:
                send_mail(
                    'Your MediCare password reset code',
                    f'Your 6-digit verification code is {otp}. It expires in 5 minutes. '
                    'You can request another code after 60 seconds. If you did not request this, ignore this email.',
                    None,
                    [email_to_send],
                    fail_silently=False,
                )
            except Exception:
                logger.exception('Password reset OTP email could not be sent.')
                PasswordResetChallenge.objects.filter(user__email__iexact=email_to_send).update(
                    otp_hash='',
                    otp_expires_at=None,
                    resend_available_at=None,
                )
                return Response(
                    {'error': 'Could not send verification email right now. Check SMTP settings in backend/.env and try again.'},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

        return Response({'message': generic_message})


class PasswordResetOTPVerifyAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']
        otp = serializer.validated_data['otp']
        ip = request.META.get('REMOTE_ADDR', 'unknown')
        if not _allow_password_reset_attempt(f'password-reset-verify:ip:{ip}', 30):
            return Response({'error': 'Too many verification attempts. Request a new code later.'}, status=429)

        now = timezone.now()
        invalid_response = Response({'error': 'The code is invalid or expired. Request a new code and try again.'}, status=400)
        with transaction.atomic():
            user = User.objects.filter(email__iexact=email, is_active=True).first()
            challenge = None
            if user:
                challenge = PasswordResetChallenge.objects.select_for_update().filter(user=user).first()
            if not challenge or not challenge.otp_hash or challenge.failed_attempts >= 5:
                return invalid_response
            if not challenge.otp_expires_at or challenge.otp_expires_at <= now:
                challenge.otp_hash = ''
                challenge.save(update_fields=['otp_hash', 'updated_at'])
                return invalid_response
            if not check_password(otp, challenge.otp_hash):
                challenge.failed_attempts += 1
                if challenge.failed_attempts >= 5:
                    challenge.otp_hash = ''
                challenge.save(update_fields=['failed_attempts', 'otp_hash', 'updated_at'])
                return invalid_response

            reset_token = secrets.token_urlsafe(32)
            challenge.otp_hash = ''
            challenge.verified_at = now
            challenge.reset_token_hash = hashlib.sha256(reset_token.encode('utf-8')).hexdigest()
            challenge.reset_token_expires_at = now + timedelta(minutes=10)
            challenge.save(update_fields=[
                'otp_hash', 'verified_at', 'reset_token_hash', 'reset_token_expires_at', 'updated_at',
            ])

        return Response({'message': 'Code verified.', 'reset_token': reset_token})


class PasswordResetConfirmAPIView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        ip = request.META.get('REMOTE_ADDR', 'unknown')
        if not _allow_password_reset_attempt(f'password-reset-confirm:ip:{ip}', 10):
            return Response({'error': 'Too many attempts. Please try again later.'}, status=429)

        serializer = PasswordResetConfirmSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        reset_token = serializer.validated_data['reset_token']
        password = serializer.validated_data['new_password']
        supplied_hash = hashlib.sha256(reset_token.encode('utf-8')).hexdigest()
        now = timezone.now()
        with transaction.atomic():
            challenge = PasswordResetChallenge.objects.select_for_update().filter(
                reset_token_hash=supplied_hash,
                verified_at__isnull=False,
                reset_token_expires_at__gt=now,
            ).select_related('user').first()
            if not challenge or not hmac.compare_digest(challenge.reset_token_hash, supplied_hash):
                return Response({'error': 'Reset authorization is invalid, expired, or already used.'}, status=400)
            try:
                validate_strong_password(password, user=challenge.user)
            except serializers.ValidationError as exc:
                return Response({'new_password': exc.detail}, status=400)
            challenge.user.set_password(password)
            challenge.user.save(update_fields=['password'])
            Token.objects.filter(user=challenge.user).delete()
            challenge.delete()
        return Response({'message': 'Password reset successfully. You can now sign in.'})


class MeAPIView(APIView):
    """GET /api/auth/me/ -> logged-in user profile and authoritative role."""

    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        role = get_user_role(request.user)
        if role is None:
            return Response(
                {'error': 'Account has no valid portal role.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response(build_user_payload(request.user, role))
