"""Doctor terminal APIs: scoped strictly to the logged-in doctor (/api/doctor/...)."""
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import mixins, viewsets
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response
from rest_framework.views import APIView

from .exceptions import api_exception_handler
from .models import (
    Admission, Appointment, Medicine, Patient, Prescription,
    log_activity, sync_room_status,
)
from .pagination import StandardPagination
from .permissions import IsDoctorRole
from .renderers import EnvelopeJSONRenderer
from .serializers import (
    AdmissionSerializer, AppointmentRemarksSerializer, AppointmentSerializer,
    AppointmentStatusSerializer, DischargeSerializer,
    DoctorAdmissionClinicalSerializer, DoctorPatientClinicalSerializer,
    DoctorPrescriptionSerializer, DoctorSerializer, MedicineSerializer,
    PatientSerializer, PrescriptionSerializer,
)
from .views_base import apply_param_filters


class DoctorAPIMixin:
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsDoctorRole]
    renderer_classes = [EnvelopeJSONRenderer]

    def get_exception_handler(self):
        return api_exception_handler

    @property
    def doctor(self):
        return self.request.user.doctor_profile


class DoctorDashboardView(DoctorAPIMixin, APIView):
    def get(self, request):
        doctor = self.doctor
        today = timezone.localdate()
        appts = Appointment.objects.filter(doctor=doctor)
        patient_ids = (
            set(appts.values_list('patient_id', flat=True))
            | set(Admission.objects.filter(doctor=doctor).values_list('patient_id', flat=True))
            | set(Prescription.objects.filter(doctor=doctor).values_list('patient_id', flat=True))
        )
        data = {
            'doctor': DoctorSerializer(doctor).data,
            'summary': {
                'total_appointments': appts.count(),
                'upcoming_appointments': appts.filter(
                    appointment_date__gte=today, status__in=['Pending', 'Approved']).count(),
                'todays_appointments': appts.filter(appointment_date=today).count(),
                'pending_appointments': appts.filter(status='Pending').count(),
                'total_patients': len(patient_ids),
                'active_admissions': Admission.objects.filter(doctor=doctor, status='Admitted').count(),
                'total_prescriptions': Prescription.objects.filter(doctor=doctor).count(),
            },
        }
        return Response(data)


class DoctorAppointmentViewSet(DoctorAPIMixin,
                               mixins.ListModelMixin,
                               mixins.RetrieveModelMixin,
                               viewsets.GenericViewSet):
    serializer_class = AppointmentSerializer
    pagination_class = StandardPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ['patient__first_name', 'patient__last_name', 'patient__code', 'reason']
    ordering_fields = ['id', 'appointment_date', 'appointment_time']
    filter_params = {'status': 'status', 'date': 'appointment_date', 'patient': 'patient_id'}

    def get_queryset(self):
        qs = Appointment.objects.filter(doctor=self.doctor).select_related(
            'patient', 'doctor__user', 'doctor__department'
        )
        return apply_param_filters(self.request, qs, self.filter_params)

    def _change_status(self, appointment, new_status, remarks=None):
        if new_status not in Appointment.TRANSITIONS[appointment.status]:
            raise ValidationError(
                {'status': f'Cannot change status from {appointment.status} to {new_status}.'}
            )
        appointment.status = new_status
        if remarks:
            appointment.admin_remarks = remarks
        appointment.save(update_fields=['status', 'admin_remarks', 'updated_at'])
        log_activity(self.request.user, 'Updated', 'Appointment', appointment.pk,
                     f'Dr. {self.doctor.full_name} set Appointment #{appointment.pk} to {new_status}')
        return Response(self.get_serializer(appointment).data)

    def _quick_action(self, request, new_status):
        serializer = AppointmentRemarksSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self._change_status(self.get_object(), new_status, serializer.validated_data.get('remarks'))

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        return self._quick_action(request, 'Approved')

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        return self._quick_action(request, 'Rejected')

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        return self._quick_action(request, 'Cancelled')

    @action(detail=True, methods=['post', 'patch'], url_path='status')
    def set_status(self, request, pk=None):
        serializer = AppointmentStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self._change_status(
            self.get_object(),
            serializer.validated_data['status'],
            serializer.validated_data.get('remarks'),
        )


class DoctorPatientViewSet(DoctorAPIMixin,
                           mixins.ListModelMixin,
                           mixins.RetrieveModelMixin,
                           mixins.UpdateModelMixin,
                           viewsets.GenericViewSet):
    pagination_class = StandardPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ['code', 'first_name', 'last_name', 'phone']

    def get_serializer_class(self):
        if self.action in ('update', 'partial_update'):
            return DoctorPatientClinicalSerializer
        return PatientSerializer

    def get_queryset(self):
        d = self.doctor
        return Patient.objects.filter(
            Q(appointments__doctor=d) | Q(admissions__doctor=d) | Q(prescriptions__doctor=d)
        ).distinct().order_by('-id')

    def perform_update(self, serializer):
        patient = serializer.save()
        log_activity(self.request.user, 'Updated', 'Patient', patient.pk,
                     f'Dr. {self.doctor.full_name} updated clinical notes for {patient}')


class DoctorAdmissionViewSet(DoctorAPIMixin,
                             mixins.ListModelMixin,
                             mixins.RetrieveModelMixin,
                             mixins.UpdateModelMixin,
                             viewsets.GenericViewSet):
    pagination_class = StandardPagination

    def get_serializer_class(self):
        if self.action in ('update', 'partial_update'):
            return DoctorAdmissionClinicalSerializer
        return AdmissionSerializer

    def get_queryset(self):
        return Admission.objects.filter(doctor=self.doctor).select_related(
            'patient', 'room', 'doctor__user', 'nurse'
        )

    def perform_update(self, serializer):
        admission = serializer.save()
        log_activity(self.request.user, 'Updated', 'Admission', admission.pk,
                     f'Dr. {self.doctor.full_name} updated admission #{admission.pk}')

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def discharge(self, request, pk=None):
        admission = self.get_object()
        if admission.status == 'Discharged':
            raise ValidationError({'status': 'Patient is already discharged.'})
        serializer = DischargeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        when = serializer.validated_data.get('discharge_date') or timezone.now()
        if when < admission.admission_date:
            raise ValidationError({'discharge_date': 'Discharge date cannot be before admission date.'})
        admission.discharge_date = when
        admission.status = 'Discharged'
        if serializer.validated_data.get('notes'):
            admission.notes = serializer.validated_data['notes']
        admission.save()
        sync_room_status(admission.room)
        log_activity(self.request.user, 'Discharged', 'Admission', admission.pk,
                     f'Dr. {self.doctor.full_name} discharged {admission.patient}')
        return Response(AdmissionSerializer(admission).data)


class DoctorPrescriptionViewSet(DoctorAPIMixin,
                                mixins.ListModelMixin,
                                mixins.RetrieveModelMixin,
                                mixins.CreateModelMixin,
                                mixins.UpdateModelMixin,
                                viewsets.GenericViewSet):
    pagination_class = StandardPagination

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return DoctorPrescriptionSerializer
        return PrescriptionSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['doctor'] = self.doctor
        return ctx

    def get_queryset(self):
        return Prescription.objects.filter(doctor=self.doctor).select_related(
            'patient', 'doctor__user'
        ).prefetch_related('items__medicine')

    def perform_create(self, serializer):
        rx = serializer.save()
        log_activity(self.request.user, 'Created', 'Prescription', rx.pk,
                     f'Dr. {self.doctor.full_name} created Prescription #{rx.pk}')

    def perform_update(self, serializer):
        rx = serializer.save()
        log_activity(self.request.user, 'Updated', 'Prescription', rx.pk,
                     f'Dr. {self.doctor.full_name} updated Prescription #{rx.pk}')


class DoctorMedicineViewSet(DoctorAPIMixin, viewsets.ReadOnlyModelViewSet):
    """Read-only active medicines list so Doctors can write prescriptions."""
    serializer_class = MedicineSerializer
    pagination_class = StandardPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ['name', 'generic_name', 'category']

    def get_queryset(self):
        return Medicine.objects.filter(is_active=True).order_by('name')
