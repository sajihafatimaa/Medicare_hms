from rest_framework.permissions import BasePermission


class IsAdminRole(BasePermission):
    """Only active Admin (superuser) accounts."""
    message = 'Only Admin can access this resource.'

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_superuser)


class IsDoctorRole(BasePermission):
    """Only active Doctor (group 'Doctor' + doctor_profile) accounts."""
    message = 'Only a doctor account can access this resource.'

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated and user.is_active):
            return False
        return user.groups.filter(name='Doctor').exists() and hasattr(user, 'doctor_profile')


class IsPatientRole(BasePermission):
    """Only active Patient accounts linked to a Patient profile."""
    message = 'Only a patient account can access this resource.'

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated and user.is_active):
            return False
        if user.is_superuser or user.groups.filter(name='Doctor').exists():
            return False
        return hasattr(user, 'patient_profile')
