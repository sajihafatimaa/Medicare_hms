"""Phase 2: Patients, Doctors, Nurses, Staff, Cashiers."""
from django.contrib.auth.models import Group, User
from django.db import transaction
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.authtoken.models import Token

from accounts.serializers import generate_unique_username

from .models import Doctor, Nurse, Patient, Staff, log_activity
from .serializers import (AdminUserSerializer, CashierSerializer, DoctorSerializer,
                          NurseSerializer, PatientLinkAccountSerializer, PatientSerializer,
                          StaffSerializer)
from .views_base import HospitalModelViewSet


class PatientViewSet(HospitalModelViewSet):
    queryset = Patient.objects.select_related('user').all()
    serializer_class = PatientSerializer
    entity_name = 'Patient'
    search_fields = ['code', 'first_name', 'last_name', 'phone', 'email', 'user__email']
    ordering_fields = ['id', 'first_name', 'created_at']
    filter_params = {'gender': 'gender', 'blood_group': 'blood_group'}

    @action(detail=True, methods=['post'], url_path='link-account')
    @transaction.atomic
    def link_account(self, request, pk=None):
        """Admin creates or updates a Patient's portal login account."""
        patient = self.get_object()
        serializer = PatientLinkAccountSerializer(data=request.data, context={'patient': patient})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        email = data['email']
        password = data.get('password') or ''
        is_active = data.get('is_active', True)

        if patient.user_id is None:
            user = User.objects.create_user(
                username=generate_unique_username(email, prefix='patient'),
                email=email,
                password=password,
                first_name=patient.first_name,
                last_name=patient.last_name,
                is_active=is_active,
                is_staff=False,
                is_superuser=False,
            )
            group, _ = Group.objects.get_or_create(name='Patient')
            user.groups.add(group)
            patient.user = user
            action_label = 'Linked account'
        else:
            user = patient.user
            if user.is_superuser or user.groups.filter(name='Doctor').exists():
                raise ValidationError({'email': 'Cannot modify an Admin or Doctor account via patient linking.'})
            user.email = email
            user.is_active = is_active
            if password:
                user.set_password(password)
            user.save()
            if password or not is_active:
                Token.objects.filter(user=user).delete()
            action_label = 'Updated login'

        if patient.email != email:
            patient.email = email
            patient.save(update_fields=['user', 'email', 'updated_at'])
        else:
            patient.save(update_fields=['user', 'updated_at'])

        self.log('Updated', patient, f' ({action_label}: {email})')
        return Response(self.get_serializer(patient).data)

    @transaction.atomic
    def perform_destroy(self, instance):
        linked_user = instance.user
        label, pk = str(instance), instance.pk
        instance.delete()
        if (
            linked_user is not None
            and not linked_user.is_superuser
            and not linked_user.groups.filter(name='Doctor').exists()
        ):
            Token.objects.filter(user=linked_user).delete()
            linked_user.delete()
        log_activity(self.request.user, 'Deleted', 'Patient', pk, f'Patient "{label}" deleted')

    @action(detail=True, methods=['post'], url_path='toggle-account')
    @transaction.atomic
    def toggle_account(self, request, pk=None):
        patient = self.get_object()
        if not patient.user_id:
            raise ValidationError({'account': 'This patient does not have a linked login account yet.'})
        user = patient.user
        user.is_active = not user.is_active
        user.save(update_fields=['is_active'])
        if not user.is_active:
            Token.objects.filter(user=user).delete()
        self.log('Activated' if user.is_active else 'Deactivated', patient, ' (portal login)')
        return Response(self.get_serializer(patient).data)


class DoctorViewSet(HospitalModelViewSet):
    queryset = Doctor.objects.select_related('user', 'department')
    serializer_class = DoctorSerializer
    entity_name = 'Doctor'
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'specialization',
                     'phone', 'user__email']
    ordering_fields = ['id', 'user__first_name', 'experience_years', 'created_at']
    filter_params = {'department': 'department_id', 'specialization': 'specialization__icontains',
                     'gender': 'gender', 'is_active': 'user__is_active'}

    @transaction.atomic
    def perform_destroy(self, instance):
        label, pk, user = str(instance), instance.pk, instance.user
        user.delete()
        log_activity(self.request.user, 'Deleted', 'Doctor', pk, f'Doctor "{label}" deleted')

    def _set_active(self, request, doctor, value):
        doctor.user.is_active = value
        doctor.user.save(update_fields=['is_active'])
        if not value:
            Token.objects.filter(user=doctor.user).delete()
        self.log('Activated' if value else 'Deactivated', doctor)
        return Response(self.get_serializer(doctor).data)

    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        return self._set_active(request, self.get_object(), False)

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        return self._set_active(request, self.get_object(), True)


class NurseViewSet(HospitalModelViewSet):
    queryset = Nurse.objects.select_related('department')
    serializer_class = NurseSerializer
    entity_name = 'Nurse'
    search_fields = ['first_name', 'last_name', 'phone', 'email']
    ordering_fields = ['id', 'first_name', 'joining_date']
    filter_params = {'department': 'department_id', 'shift': 'shift', 'gender': 'gender',
                     'is_active': 'is_active'}


class StaffViewSet(HospitalModelViewSet):
    queryset = Staff.objects.select_related('department')
    serializer_class = StaffSerializer
    entity_name = 'Staff'
    search_fields = ['first_name', 'last_name', 'phone', 'email', 'role']
    ordering_fields = ['id', 'first_name', 'joining_date']
    filter_params = {'role': 'role', 'department': 'department_id', 'gender': 'gender',
                     'is_active': 'is_active'}


class CashierViewSet(HospitalModelViewSet):
    """Cashiers = Staff records jin ka role 'Cashier' hai."""
    queryset = Staff.objects.filter(role='Cashier').select_related('department')
    serializer_class = CashierSerializer
    entity_name = 'Cashier'
    search_fields = ['first_name', 'last_name', 'phone', 'email']
    ordering_fields = ['id', 'first_name', 'joining_date']
    filter_params = {'department': 'department_id', 'gender': 'gender', 'is_active': 'is_active'}

    def perform_create(self, serializer):
        obj = serializer.save(role='Cashier')
        self.log('Created', obj)


class AdminUserViewSet(HospitalModelViewSet):
    """Manage administrator (superuser) accounts."""
    queryset = User.objects.filter(is_superuser=True).select_related('admin_profile').order_by('id')
    serializer_class = AdminUserSerializer
    entity_name = 'Admin'
    search_fields = ['username', 'first_name', 'last_name', 'email', 'admin_profile__phone']
    ordering_fields = ['id', 'first_name', 'email']
    filter_params = {'is_active': 'is_active'}

    @transaction.atomic
    def perform_destroy(self, instance):
        if instance.pk == self.request.user.pk:
            raise ValidationError({'detail': 'You cannot delete your own administrator account.'})
        if instance.is_active and User.objects.filter(is_superuser=True, is_active=True).exclude(pk=instance.pk).count() == 0:
            raise ValidationError({'detail': 'Cannot delete the last active administrator account.'})
        label, pk = str(instance), instance.pk
        Token.objects.filter(user=instance).delete()
        instance.delete()
        log_activity(self.request.user, 'Deleted', 'Admin', pk, f'Admin "{label}" deleted')
