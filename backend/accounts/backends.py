from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class EmailBackend(ModelBackend):
    """Authenticate users by normalized case-insensitive email address."""

    def authenticate(self, request, username=None, password=None, email=None, **kwargs):
        login_email = (email or username or '').strip().lower()
        if not login_email or not password:
            return None

        UserModel = get_user_model()
        users = UserModel.objects.filter(email__iexact=login_email).order_by('id')
        for user in users:
            if user.check_password(password) and self.user_can_authenticate(user):
                return user
        return None
