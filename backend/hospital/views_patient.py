from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import SearchFilter
from rest_framework.response import Response
from rest_framework.views import APIView

from .exceptions import api_exception_handler
from .models import Appointment, Bill, Department, Doctor, Prescription, log_activity
from .pagination import StandardPagination
from .permissions import IsPatientRole
from .renderers import EnvelopeJSONRenderer
from .serializers import (
    PatientAppointmentSerializer,
    PatientBillSerializer,
    PatientPrescriptionSerializer,
)
from .views_base import apply_param_filters
from .views_public import validate_booking_datetime


class PatientAPIMixin:
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsPatientRole]
    renderer_classes = [EnvelopeJSONRenderer]

    def get_exception_handler(self):
        return api_exception_handler

    @property
    def patient(self):
        return self.request.user.patient_profile


class PatientAppointmentCreateSerializer(serializers.Serializer):
    """Authenticated patient booking serializer. Patient ownership comes ONLY from request.user."""
    department = serializers.CharField(required=False, allow_blank=True)
    doctor = serializers.IntegerField()
    appointment_date = serializers.DateField()
    appointment_time = serializers.TimeField()
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True)

    def validate(self, attrs):
        try:
            doctor = Doctor.objects.select_related('user', 'department').get(pk=attrs['doctor'])
        except Doctor.DoesNotExist:
            raise serializers.ValidationError({'doctor': 'Doctor not found.'})
        if not doctor.user.is_active:
            raise serializers.ValidationError({'doctor': 'This doctor is currently unavailable.'})

        raw_dept = (attrs.get('department') or '').strip()
        if raw_dept:
            dept = None
            if raw_dept.isdigit():
                dept = Department.objects.filter(pk=int(raw_dept), is_active=True).first()
            else:
                dept = Department.objects.filter(name__iexact=raw_dept, is_active=True).first()
            if dept is None:
                raise serializers.ValidationError({'department': 'Selected department was not found.'})
            if doctor.department_id != dept.id:
                raise serializers.ValidationError(
                    {'doctor': 'Selected doctor does not belong to the chosen department.'}
                )

        validate_booking_datetime(doctor, attrs['appointment_date'], attrs['appointment_time'], enforce_clinic_slot=True)

        if Appointment.objects.filter(
            doctor=doctor,
            appointment_date=attrs['appointment_date'],
            appointment_time=attrs['appointment_time'],
            status__in=['Pending', 'Approved'],
        ).exists():
            raise serializers.ValidationError('That time slot is already booked. Please choose another.')

        attrs['doctor_obj'] = doctor
        return attrs


class PatientDashboardView(PatientAPIMixin, APIView):
    def get(self, request):
        p = self.patient
        appts = Appointment.objects.filter(patient=p)
        bills = Bill.objects.filter(patient=p)
        rxs = Prescription.objects.filter(patient=p)
        return Response({
            'patient': {
                'id': p.id,
                'code': p.code,
                'first_name': p.first_name,
                'last_name': p.last_name,
                'full_name': p.full_name,
                'gender': p.gender,
                'email': request.user.email or p.email,
                'phone': p.phone,
            },
            'summary': {
                'total_appointments': appts.count(),
                'pending_appointments': appts.filter(status='Pending').count(),
                'approved_appointments': appts.filter(status='Approved').count(),
                'total_bills': bills.count(),
                'unpaid_bills': bills.filter(status__in=['Unpaid', 'Partial']).count(),
                'total_prescriptions': rxs.count(),
            },
        })


class _PatientReadOnly(PatientAPIMixin, viewsets.ReadOnlyModelViewSet):
    pagination_class = StandardPagination


class PatientAppointmentViewSet(PatientAPIMixin,
                                mixins.ListModelMixin,
                                mixins.RetrieveModelMixin,
                                mixins.CreateModelMixin,
                                viewsets.GenericViewSet):
    serializer_class = PatientAppointmentSerializer
    pagination_class = StandardPagination
    filter_backends = [SearchFilter]
    search_fields = ['doctor__user__first_name', 'doctor__user__last_name', 'doctor__department__name', 'reason']
    filter_params = {'status': 'status'}

    def get_queryset(self):
        qs = Appointment.objects.filter(patient=self.patient).select_related(
            'doctor__user', 'doctor__department'
        ).order_by('-appointment_date', '-appointment_time', '-id')
        return apply_param_filters(self.request, qs, self.filter_params)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = PatientAppointmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        # Lock doctor row to serialize concurrent bookings for the same slot
        doctor = Doctor.objects.select_for_update().select_related('user', 'department').get(pk=d['doctor_obj'].pk)
        patient = self.patient

        if Appointment.objects.filter(
            patient=patient,
            doctor=doctor,
            appointment_date=d['appointment_date'],
            appointment_time=d['appointment_time'],
            status__in=['Pending', 'Approved'],
        ).exists():
            raise ValidationError('You already have an appointment booked for this slot.')

        if Appointment.objects.filter(
            doctor=doctor,
            appointment_date=d['appointment_date'],
            appointment_time=d['appointment_time'],
            status__in=['Pending', 'Approved'],
        ).exists():
            raise ValidationError('That time slot is already booked. Please choose another.')

        try:
            appt = Appointment.objects.create(
                patient=patient,
                doctor=doctor,
                appointment_date=d['appointment_date'],
                appointment_time=d['appointment_time'],
                consultation_fee=(
                    doctor.consultation_fee
                    if doctor.consultation_fee and doctor.consultation_fee > 0
                    else None
                ),
                status='Pending',
                reason=(d.get('reason') or '').strip() or 'Booked via Patient Portal',
            )
        except IntegrityError:
            raise ValidationError('That time slot was just booked by another patient. Please choose another.')

        log_activity(
            request.user, 'Created', 'Appointment', appt.pk,
            f'Patient "{patient.full_name}" booked AP-{appt.pk:05d} with Dr. {doctor.full_name}',
        )
        out = PatientAppointmentSerializer(appt).data
        return Response(out, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def cancel(self, request, pk=None):
        appointment = Appointment.objects.select_for_update().filter(
            pk=pk, patient=self.patient
        ).select_related('doctor__user', 'doctor__department').first()
        if appointment is None:
            from rest_framework.exceptions import NotFound
            raise NotFound('Requested appointment was not found.')
        if appointment.status not in ('Pending', 'Approved'):
            raise ValidationError({'status': f'{appointment.status} appointments cannot be cancelled.'})
        if appointment.appointment_date < timezone.localdate():
            raise ValidationError({'appointment_date': 'Past appointments cannot be cancelled.'})
        appointment.status = 'Cancelled'
        appointment.save(update_fields=['status', 'updated_at'])
        log_activity(
            request.user, 'Cancelled', 'Appointment', appointment.pk,
            f'Patient "{self.patient.full_name}" cancelled AP-{appointment.pk:05d}',
        )
        return Response(self.get_serializer(appointment).data, status=status.HTTP_200_OK)


class PatientBillViewSet(_PatientReadOnly):
    serializer_class = PatientBillSerializer

    def get_queryset(self):
        return Bill.objects.filter(patient=self.patient).select_related(
            'appointment', 'admission__room'
        ).prefetch_related('items', 'payments').order_by('-id')


class PatientPrescriptionViewSet(_PatientReadOnly):
    serializer_class = PatientPrescriptionSerializer

    def get_queryset(self):
        return Prescription.objects.filter(patient=self.patient).select_related(
            'doctor__user'
        ).prefetch_related('items__medicine').order_by('-id')
