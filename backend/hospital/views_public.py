"""Public website endpoints (/api/public/...)."""
import datetime

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.serializers import normalize_email

from .exceptions import api_exception_handler
from .models import Appointment, ContactMessage, Department, Doctor, Patient, Room
from .renderers import EnvelopeJSONRenderer

CLINIC_SLOTS = ['09:00', '10:00', '11:00', '12:00', '14:30', '15:30', '16:00', '17:00']


class OptionalTokenAuthentication(TokenAuthentication):
    """Attach user if a valid Token is present; otherwise proceed anonymously."""

    def authenticate(self, request):
        try:
            return super().authenticate(request)
        except Exception:
            return None


class PublicAPIMixin:
    authentication_classes = []
    permission_classes = [AllowAny]
    renderer_classes = [EnvelopeJSONRenderer]

    def get_exception_handler(self):
        return api_exception_handler


class PublicSummaryView(PublicAPIMixin, APIView):
    def get(self, request):
        return Response({
            'doctors_count': Doctor.objects.filter(user__is_active=True).count(),
            'departments_count': Department.objects.filter(is_active=True).count(),
            'rooms_count': Room.objects.count(),
            'patients_count': Patient.objects.count(),
        })


class PublicDepartmentsView(PublicAPIMixin, APIView):
    def get(self, request):
        rows = Department.objects.filter(is_active=True).order_by('name')
        return Response([
            {
                'id': d.id,
                'name': d.name,
                'description': d.description,
                'location': d.location,
                'phone': d.phone,
                'doctors_count': d.doctors.filter(user__is_active=True).count(),
            }
            for d in rows
        ])


class PublicDoctorsView(PublicAPIMixin, APIView):
    def get(self, request):
        rows = Doctor.objects.filter(user__is_active=True).select_related('user', 'department')
        dept_id = request.query_params.get('department')
        if dept_id:
            try:
                rows = rows.filter(department_id=int(dept_id))
            except ValueError:
                raise serializers.ValidationError({'department': 'Invalid department ID.'})
        return Response([
            {
                'id': d.id,
                'full_name': d.full_name,
                'specialization': d.specialization,
                'qualification': d.qualification,
                'experience_years': d.experience_years,
                'consultation_fee': str(d.consultation_fee),
                'available_days': d.available_days,
                'department': d.department_id,
                'department_name': d.department.name if d.department else '',
            }
            for d in rows
        ])


class PublicAppointmentSlotsView(PublicAPIMixin, APIView):
    """GET /api/public/appointments/slots/?doctor=<id>&date=YYYY-MM-DD"""

    def get(self, request):
        raw_doc = request.query_params.get('doctor')
        raw_date = request.query_params.get('date')
        if not raw_doc or not raw_date:
            raise serializers.ValidationError('Both doctor and date query parameters are required.')
        try:
            doctor = Doctor.objects.select_related('user', 'department').get(pk=int(raw_doc))
        except (ValueError, Doctor.DoesNotExist):
            raise serializers.ValidationError({'doctor': 'Doctor not found.'})
        if not doctor.user.is_active:
            raise serializers.ValidationError({'doctor': 'This doctor is currently unavailable.'})
        try:
            appt_date = datetime.date.fromisoformat(raw_date)
        except ValueError:
            raise serializers.ValidationError({'date': 'Date must be in YYYY-MM-DD format.'})

        today = timezone.localdate()
        if appt_date < today:
            raise serializers.ValidationError({'date': 'Appointment date cannot be in the past.'})

        booked = {
            t.strftime('%H:%M')
            for t in Appointment.objects.filter(
                doctor=doctor,
                appointment_date=appt_date,
                status__in=['Pending', 'Approved'],
            ).values_list('appointment_time', flat=True)
        }
        now_time = timezone.localtime().time() if appt_date == today else None
        slots = []
        for slot in CLINIC_SLOTS:
            slot_time = datetime.time.fromisoformat(slot)
            is_past_today = now_time is not None and slot_time <= now_time
            slots.append({
                'time': slot,
                'available': (slot not in booked) and (not is_past_today),
                'reason': 'Booked' if slot in booked else ('Passed' if is_past_today else 'Available'),
            })
        return Response({
            'doctor': doctor.id,
            'doctor_name': f'Dr. {doctor.full_name}',
            'department': doctor.department_id,
            'department_name': doctor.department.name if doctor.department else '',
            'date': str(appt_date),
            'slots': slots,
        })


class PublicAppointmentSerializer(serializers.Serializer):
    patient_name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    gender = serializers.ChoiceField(choices=['Male', 'Female', 'Other'], required=False)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    doctor = serializers.IntegerField()
    department = serializers.CharField(required=False, allow_blank=True)
    appointment_date = serializers.DateField()
    appointment_time = serializers.TimeField()
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True)

    def validate(self, attrs):
        try:
            doctor = Doctor.objects.select_related('user', 'department').get(pk=attrs['doctor'])
        except Doctor.DoesNotExist:
            raise serializers.ValidationError({'doctor': 'Doctor not found.'})
        if not doctor.user.is_active:
            raise serializers.ValidationError({'doctor': 'This doctor is not available.'})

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

        if attrs['appointment_date'] < timezone.localdate():
            raise serializers.ValidationError({'appointment_date': 'Appointment date cannot be in the past.'})

        if Appointment.objects.filter(
            doctor=doctor,
            appointment_date=attrs['appointment_date'],
            appointment_time=attrs['appointment_time'],
            status__in=['Pending', 'Approved'],
        ).exists():
            raise serializers.ValidationError('That time slot is already booked. Please choose another.')

        request = self.context.get('request')
        auth_patient = None
        if request and getattr(request.user, 'is_authenticated', False) and hasattr(request.user, 'patient_profile'):
            auth_patient = request.user.patient_profile
        else:
            if not (attrs.get('patient_name') or '').strip():
                raise serializers.ValidationError({'patient_name': 'Patient name is required.'})
            if not (attrs.get('phone') or '').strip():
                raise serializers.ValidationError({'phone': 'Phone number is required.'})
            if not attrs.get('gender'):
                raise serializers.ValidationError({'gender': 'Gender is required.'})

        attrs['auth_patient'] = auth_patient
        attrs['doctor_obj'] = doctor
        return attrs


class PublicAppointmentView(PublicAPIMixin, APIView):
    authentication_classes = [OptionalTokenAuthentication]

    @transaction.atomic
    def post(self, request):
        s = PublicAppointmentSerializer(data=request.data, context={'request': request})
        s.is_valid(raise_exception=True)
        d = s.validated_data

        patient = d.get('auth_patient')
        if patient is None:
            raw_name = d['patient_name'].strip()
            first, _, last = raw_name.partition(' ')
            last = last.strip()
            phone = d['phone'].strip()
            email = normalize_email(d.get('email', ''))



            patient = Patient.objects.filter(
                phone=phone,
                first_name__iexact=first,
                last_name__iexact=last,
            ).first()
            if patient is None and email:
                patient = Patient.objects.filter(email__iexact=email, user__isnull=True).first()
            if patient is None:
                patient = Patient.objects.create(
                    first_name=first,
                    last_name=last,
                    gender=d['gender'],
                    phone=phone,
                    email=email,
                )

        if Appointment.objects.filter(
            patient=patient,
            doctor=d['doctor_obj'],
            appointment_date=d['appointment_date'],
            appointment_time=d['appointment_time'],
            status__in=['Pending', 'Approved'],
        ).exists():
            raise serializers.ValidationError('You already have an appointment booked for this slot.')

        appt = Appointment.objects.create(
            patient=patient,
            doctor=d['doctor_obj'],
            appointment_date=d['appointment_date'],
            appointment_time=d['appointment_time'],
            consultation_fee=(d['doctor_obj'].consultation_fee
                              if d['doctor_obj'].consultation_fee and d['doctor_obj'].consultation_fee > 0
                              else None),
            status='Pending',
            reason=(d.get('reason') or '').strip() or 'Booked from the public website',
        )
        return Response(
            {
                'id': appt.id,
                'reference': f'AP-{appt.id:05d}',
                'status': appt.status,
                'doctor_name': f'Dr. {d["doctor_obj"].full_name}',
                'department_name': d['doctor_obj'].department.name if d['doctor_obj'].department else '',
                'appointment_date': str(appt.appointment_date),
                'appointment_time': str(appt.appointment_time)[:5],
                'consultation_fee': str(appt.consultation_fee) if appt.consultation_fee is not None else None,
            },
            status=201,
        )


class PublicContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = ['id', 'name', 'email', 'phone', 'subject', 'message', 'created_at']
        read_only_fields = ['id', 'created_at']

    def validate_email(self, value):
        return normalize_email(value)

    def validate_name(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError('Name is required.')
        return cleaned

    def validate_message(self, value):
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise serializers.ValidationError('Please enter a message of at least 5 characters.')
        return cleaned


class PublicContactView(PublicAPIMixin, APIView):
    def post(self, request):
        serializer = PublicContactSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        msg = serializer.save()
        return Response(
            {
                'id': msg.id,
                'message': 'Thank you for contacting MediCare. Your message has been saved.',
            },
            status=201,
        )
