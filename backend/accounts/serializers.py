import re
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers


def normalize_email(value):
    return (value or '').strip().lower()


def validate_phone_number(value, min_digits=7, required=True):
    """Validate phone numbers allowing digits, +, -, spaces, and parentheses."""
    cleaned = (value or '').strip()
    if not cleaned:
        if required:
            raise serializers.ValidationError('Phone number is required.')
        return ''
    if not re.match(r'^[\d\s+\-()]+$', cleaned):
        raise serializers.ValidationError('Enter a valid phone number using digits and +, -, spaces, or parentheses.')
    digits = re.sub(r'\D', '', cleaned)
    if len(digits) < min_digits or len(digits) > 15:
        if min_digits == 1:
            raise serializers.ValidationError('Enter a valid phone number (up to 15 digits).')
        raise serializers.ValidationError(f'Phone number must contain between {min_digits} and 15 digits.')
    return cleaned


def generate_unique_username(email, prefix='user'):
    """Generate a unique internal auth_user.username from an email address."""
    local = (email or '').split('@')[0]
    base = re.sub(r'[^a-zA-Z0-9._-]', '', local).lower() or prefix
    base = base[:120]
    candidate = base
    counter = 1
    while User.objects.filter(username__iexact=candidate).exists():
        candidate = f'{base}_{counter}'
        counter += 1
    return candidate


def validate_strong_password(password, user=None):
    try:
        validate_password(password, user=user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError(list(exc.messages))
    return password


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        return normalize_email(value)


class PatientRegisterSerializer(serializers.Serializer):
    GENDER_CHOICES = [('Male', 'Male'), ('Female', 'Female'), ('Other', 'Other')]
    BLOOD_GROUPS = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']

    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True, default='')
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=20)
    gender = serializers.ChoiceField(choices=GENDER_CHOICES)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    address = serializers.CharField(required=False, allow_blank=True, default='')
    blood_group = serializers.ChoiceField(
        choices=[(b, b) for b in BLOOD_GROUPS], required=False, allow_blank=True, default=''
    )
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        email = normalize_email(value)
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError('An account with this email already exists.')
        from hospital.models import Patient
        existing_patient = Patient.objects.filter(email__iexact=email).first()
        if existing_patient is not None:
            if existing_patient.user_id is not None:
                raise serializers.ValidationError('An account with this email already exists.')
            raise serializers.ValidationError(
                'A hospital patient record with this email already exists. '
                'Please contact hospital administration to link your portal account.'
            )
        return email

    def validate_first_name(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError('First name is required.')
        return cleaned

    def validate_phone(self, value):
        return validate_phone_number(value, min_digits=7, required=True)

    def validate_date_of_birth(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError('Date of birth cannot be in the future.')
        return value

    def validate(self, attrs):
        password = attrs.get('password', '')
        confirm_password = attrs.get('confirm_password', '')
        if password != confirm_password:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})

        temp_user = User(
            username=attrs.get('email', ''),
            email=attrs.get('email', ''),
            first_name=attrs.get('first_name', ''),
            last_name=attrs.get('last_name', ''),
        )
        try:
            validate_strong_password(password, user=temp_user)
        except serializers.ValidationError as exc:
            raise serializers.ValidationError({'password': exc.detail})
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = self.context['request'].user
        if not user.check_password(attrs['current_password']):
            raise serializers.ValidationError({'current_password': 'Current password is incorrect.'})
        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'New passwords do not match.'})
        try:
            validate_strong_password(attrs['new_password'], user=user)
        except serializers.ValidationError as exc:
            raise serializers.ValidationError({'new_password': exc.detail})
        return attrs


class StaffRegisterSerializer(serializers.Serializer):
    ROLE_CHOICES = [
        ('Nurse', 'Nurse'),
        ('Cashier', 'Cashier'),
        ('Staff', 'Staff'),
    ]

    username = serializers.CharField()
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    role = serializers.ChoiceField(choices=ROLE_CHOICES)

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError('Username already exists.')
        return value

    def validate_email(self, value):
        email = normalize_email(value)
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError('Email already registered.')
        return email

    def validate_password(self, value):
        return validate_strong_password(value)
