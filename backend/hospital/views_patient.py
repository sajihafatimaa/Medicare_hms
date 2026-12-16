from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.authentication import TokenAuthentication
from rest_framework.response import Response
from rest_framework.views import APIView

from .exceptions import api_exception_handler
from .models import Appointment, Bill, Prescription
from .pagination import StandardPagination
from .permissions import IsPatientRole
from .renderers import EnvelopeJSONRenderer
from .serializers import (
    PatientAppointmentSerializer,
    PatientBillSerializer,
    PatientPrescriptionSerializer,
)


class PatientAPIMixin:
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsPatientRole]
    renderer_classes = [EnvelopeJSONRenderer]

    def get_exception_handler(self):
        return api_exception_handler

    @property
    def patient(self):
        return self.request.user.patient_profile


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
                'full_name': p.full_name,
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


class PatientAppointmentViewSet(PatientAPIMixin, mixins.ListModelMixin,
                                mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = PatientAppointmentSerializer
    pagination_class = StandardPagination

    def get_queryset(self):
        return Appointment.objects.filter(patient=self.patient).select_related(
            'doctor__user', 'doctor__department'
        ).order_by('-appointment_date', '-appointment_time', '-id')

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        appointment = self.get_object()
        if appointment.status not in ('Pending', 'Approved'):
            raise ValidationError({'status': f'{appointment.status} appointments cannot be cancelled.'})
        appointment.status = 'Cancelled'
        appointment.save(update_fields=['status', 'updated_at'])
        return Response(self.get_serializer(appointment).data, status=status.HTTP_200_OK)


class PatientBillViewSet(_PatientReadOnly):
    serializer_class = PatientBillSerializer

    def get_queryset(self):
        return Bill.objects.filter(patient=self.patient).select_related(
            'appointment', 'admission__room'
        ).prefetch_related('items').order_by('-id')


class PatientPrescriptionViewSet(_PatientReadOnly):
    serializer_class = PatientPrescriptionSerializer

    def get_queryset(self):
        return Prescription.objects.filter(patient=self.patient).select_related(
            'doctor__user'
        ).prefetch_related('items__medicine').order_by('-id')
