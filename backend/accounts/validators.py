import re
from django.core.exceptions import ValidationError


class ComplexPasswordValidator:
    """Enforce uppercase, lowercase, digit, and special character in passwords."""

    def validate(self, password, user=None):
        errors = []
        if not re.search(r'[A-Z]', password):
            errors.append('Password must contain at least one uppercase letter.')
        if not re.search(r'[a-z]', password):
            errors.append('Password must contain at least one lowercase letter.')
        if not re.search(r'\d', password):
            errors.append('Password must contain at least one digit.')
        if not re.search(r'[^A-Za-z0-9]', password):
            errors.append('Password must contain at least one special character (e.g. !@#$%^&*).')
        if errors:
            raise ValidationError(errors)

    def get_help_text(self):
        return (
            'Your password must be at least 8 characters long and contain at least one '
            'uppercase letter, one lowercase letter, one digit, and one special character.'
        )
