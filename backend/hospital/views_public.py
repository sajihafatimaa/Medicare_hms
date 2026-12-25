"""Public website endpoints (/api/public/...)."""
import datetime

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.serializers import normalize_email, validate_phone_number

from .exceptions import api_exception_handler
from .models import Appointment, ContactMessage, Department, Doctor, Patient, Room, log_activity
from .renderers import EnvelopeJSONRenderer

CLINIC_SLOTS = ['09:00', '10:00', '11:00', '12:00', '14:30', '15:30', '16:00', '17:00']
WEEKDAY_MAP = {
    'mon': 0, 'monday': 0,
    'tue': 1, 'tues': 1, 'tuesday': 1,
    'wed': 2, 'wednesday': 2,
    'thu': 3, 'thur': 3, 'thurs': 3, 'thursday': 3,
    'fri': 4, 'friday': 4,
    'sat': 5, 'saturday': 5,
    'sun': 6, 'sunday': 6,
}


def doctor_available_on_date(doctor, appt_date):
    """Return True if doctor's available_days is blank or includes appt_date's weekday."""
    raw = (doctor.available_days or '').strip()
    if not raw:
        return True
    tokens = [t.strip().lower().rstrip('.') for t in raw.replace('/', ',').replace(';', ',').split(',') if t.strip()]
    allowed = set()
    for tok in tokens:
        if '-' in tok:
            parts = [p.strip().rstrip('.') for p in tok.split('-', 1)]
            if parts[0] in WEEKDAY_MAP and parts[1] in WEEKDAY_MAP:
                start, end = WEEKDAY_MAP[parts[0]], WEEKDAY_MAP[parts[1]]
                if start <= end:
                    allowed.update(range(start, end + 1))
                else:
                    allowed.update(range(start, 7))
                    allowed.update(range(0, end + 1))
        elif tok in WEEKDAY_MAP:
            allowed.add(WEEKDAY_MAP[tok])
    if not allowed:
        return True
    return appt_date.weekday() in allowed


def validate_booking_datetime(doctor, appt_date, appt_time, enforce_clinic_slot=True):
    """Validate booking date, time, clinic slot, and doctor weekday availability."""
    today = timezone.localdate()
    if appt_date < today:
        raise serializers.ValidationError({'appointment_date': 'Appointment date cannot be in the past.'})
    if appt_date == today and appt_time <= timezone.localtime().time():
        raise serializers.ValidationError({'appointment_time': 'Selected time slot has already passed for today.'})
    slot_str = appt_time.strftime('%H:%M')
    if enforce_clinic_slot and slot_str not in CLINIC_SLOTS:
        raise serializers.ValidationError({'appointment_time': 'Please choose one of the available clinic time slots.'})
    if not doctor_available_on_date(doctor, appt_date):
        raise serializers.ValidationError(
            {'appointment_date': f'Dr. {doctor.full_name} is not available on {appt_date.strftime("%A")}. '
                                 f'Available days: {doctor.available_days}.'}
        )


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
                'gender': d.gender,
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

        day_ok = doctor_available_on_date(doctor, appt_date)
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
            if not day_ok:
                reason = 'Unavailable'
                avail = False
            elif slot in booked:
                reason = 'Booked'
                avail = False
            elif is_past_today:
                reason = 'Passed'
                avail = False
            else:
                reason = 'Available'
                avail = True
            slots.append({
                'time': slot,
                'available': avail,
                'reason': reason,
            })
        return Response({
            'doctor': doctor.id,
            'doctor_name': f'Dr. {doctor.full_name}',
            'department': doctor.department_id,
            'department_name': doctor.department.name if doctor.department else '',
            'consultation_fee': str(doctor.consultation_fee),
            'available_days': doctor.available_days,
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

        validate_booking_datetime(doctor, attrs['appointment_date'], attrs['appointment_time'], enforce_clinic_slot=True)

        if Appointment.objects.filter(
            doctor=doctor,
            appointment_date=attrs['appointment_date'],
            appointment_time=attrs['appointment_time'],
            status__in=['Pending', 'Approved'],
        ).exists():
            raise serializers.ValidationError('That time slot is already booked. Please choose another.')

        request = self.context.get('request')
        auth_patient = None
        if (
            request
            and getattr(request.user, 'is_authenticated', False)
            and getattr(request.user, 'is_active', False)
            and not request.user.is_superuser
            and not request.user.groups.filter(name='Doctor').exists()
            and hasattr(request.user, 'patient_profile')
        ):
            auth_patient = request.user.patient_profile
        else:
            if not (attrs.get('patient_name') or '').strip():
                raise serializers.ValidationError({'patient_name': 'Patient name is required.'})
            cleaned_phone = validate_phone_number(attrs.get('phone', ''), min_digits=7, required=True)
            attrs['phone'] = cleaned_phone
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

        # Lock doctor row to serialize concurrent bookings for the same doctor
        doctor = Doctor.objects.select_for_update().select_related('user', 'department').get(pk=d['doctor_obj'].pk)
        patient = d.get('auth_patient')
        if patient is None:
            raw_name = d['patient_name'].strip()
            first, _, last = raw_name.partition(' ')
            last = last.strip()
            phone = d['phone'].strip()
            email = normalize_email(d.get('email', ''))

            # Security: NEVER attach anonymous guest bookings to an existing portal-linked patient account.
            patient = Patient.objects.filter(
                user__isnull=True,
                phone=phone,
                first_name__iexact=first,
                last_name__iexact=last,
            ).first()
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
            doctor=doctor,
            appointment_date=d['appointment_date'],
            appointment_time=d['appointment_time'],
            status__in=['Pending', 'Approved'],
        ).exists():
            raise serializers.ValidationError('You already have an appointment booked for this slot.')

        if Appointment.objects.filter(
            doctor=doctor,
            appointment_date=d['appointment_date'],
            appointment_time=d['appointment_time'],
            status__in=['Pending', 'Approved'],
        ).exists():
            raise serializers.ValidationError('That time slot is already booked. Please choose another.')

        try:
            appt = Appointment.objects.create(
                patient=patient,
                doctor=doctor,
                appointment_date=d['appointment_date'],
                appointment_time=d['appointment_time'],
                consultation_fee=(doctor.consultation_fee
                                  if doctor.consultation_fee and doctor.consultation_fee > 0
                                  else None),
                status='Pending',
                reason=(d.get('reason') or '').strip() or 'Booked from the public website',
            )
        except IntegrityError:
            raise serializers.ValidationError('That time slot was just booked by another patient. Please choose another.')

        log_activity(
            request.user if getattr(request.user, 'is_authenticated', False) else None,
            'Created', 'Appointment', appt.pk,
            f'Appointment AP-{appt.pk:05d} booked for {patient.full_name} with Dr. {doctor.full_name}',
        )
        return Response(
            {
                'id': appt.id,
                'reference': f'AP-{appt.id:05d}',
                'status': appt.status,
                'doctor_name': f'Dr. {doctor.full_name}',
                'department_name': doctor.department.name if doctor.department else '',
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

    def validate_phone(self, value):
        return validate_phone_number(value, min_digits=7, required=False)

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
