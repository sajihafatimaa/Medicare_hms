"""
Serializers = data ko JSON <-> database object mein badalte hain aur validation karte hain.
"""
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.authtoken.models import Token

from accounts.models import AdminProfile
from accounts.serializers import (
    generate_unique_username,
    normalize_email,
    validate_phone_number,
    validate_strong_password,
)

from .models import (
    Admission, Appointment, Bill, BillItem, ContactMessage, Department, Doctor, Medicine, Nurse,
    Patient, Payment, Prescription, PrescriptionItem, Room, Staff, sync_room_status,
)



class DepartmentSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True)
    doctors_count = serializers.SerializerMethodField()
    nurses_count = serializers.SerializerMethodField()
    rooms_count = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = ['id', 'name', 'description', 'location', 'phone', 'is_active',
                  'doctors_count', 'nurses_count', 'rooms_count', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def get_doctors_count(self, obj):
        return obj.doctors.count()

    def get_nurses_count(self, obj):
        return obj.nurses.count()

    def get_rooms_count(self, obj):
        return obj.rooms.count()



class PatientSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    age = serializers.ReadOnlyField()
    has_account = serializers.SerializerMethodField()
    account_email = serializers.SerializerMethodField()
    account_active = serializers.SerializerMethodField()

    class Meta:
        model = Patient
        fields = ['id', 'code', 'first_name', 'last_name', 'full_name', 'gender', 'date_of_birth',
                  'age', 'phone', 'email', 'address', 'blood_group', 'emergency_contact_name',
                  'emergency_contact_phone', 'allergies', 'medical_history',
                  'has_account', 'account_email', 'account_active',
                  'created_at', 'updated_at']
        read_only_fields = ['code', 'has_account', 'account_email', 'account_active',
                            'created_at', 'updated_at']

    def get_has_account(self, obj):
        return obj.user_id is not None

    def get_account_email(self, obj):
        return obj.user.email if obj.user_id else None

    def get_account_active(self, obj):
        return obj.user.is_active if obj.user_id else None

    def validate_email(self, value):
        return normalize_email(value) if value else ''

    def validate_phone(self, value):
        return validate_phone_number(value, min_digits=1, required=True)

    def validate_date_of_birth(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError('Date of birth cannot be in the future.')
        return value


class PatientLinkAccountSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    confirm_password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    is_active = serializers.BooleanField(default=True)

    def validate_email(self, value):
        email = normalize_email(value)
        patient = self.context['patient']
        qs = User.objects.filter(email__iexact=email)
        if patient.user_id:
            qs = qs.exclude(pk=patient.user_id)
        if qs.exists():
            raise serializers.ValidationError('Another account with this email already exists.')
        return email

    def validate(self, attrs):
        patient = self.context['patient']
        password = attrs.get('password') or ''
        confirm_password = attrs.get('confirm_password') or ''
        if not patient.user_id and not password:
            raise serializers.ValidationError(
                {'password': 'Password is required when creating a patient login account.'}
            )
        if password or confirm_password:
            if password != confirm_password:
                raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
            temp_user = patient.user or User(
                username=attrs.get('email', ''),
                email=attrs.get('email', ''),
                first_name=patient.first_name,
                last_name=patient.last_name,
            )
            try:
                validate_strong_password(password, user=temp_user)
            except serializers.ValidationError as exc:
                raise serializers.ValidationError({'password': exc.detail})
        return attrs



class DoctorSerializer(serializers.ModelSerializer):

    username = serializers.CharField(source='user.username', max_length=150,
                                     required=False, allow_blank=True)
    email = serializers.EmailField(source='user.email')
    first_name = serializers.CharField(source='user.first_name', max_length=150)
    last_name = serializers.CharField(source='user.last_name', max_length=150,
                                      required=False, allow_blank=True)
    is_active = serializers.BooleanField(source='user.is_active', default=True)
    password = serializers.CharField(write_only=True, required=False, style={'input_type': 'password'})
    full_name = serializers.ReadOnlyField()
    department_name = serializers.CharField(source='department.name', read_only=True, allow_null=True)

    class Meta:
        model = Doctor
        fields = ['id', 'username', 'password', 'email', 'first_name', 'last_name', 'full_name',
                  'is_active', 'gender', 'phone', 'department', 'department_name',
                  'specialization', 'qualification', 'experience_years', 'consultation_fee', 'salary',
                  'available_days', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
        extra_kwargs = {'consultation_fee': {'min_value': 0}, 'salary': {'min_value': 0}}

    def validate_username(self, value):
        cleaned = (value or '').strip()
        if self.instance is not None:
            if cleaned and cleaned != self.instance.user.username:
                raise serializers.ValidationError('Username cannot be changed.')
            return self.instance.user.username
        if cleaned and User.objects.filter(username__iexact=cleaned).exists():
            raise serializers.ValidationError('Username already exists.')
        return cleaned

    def validate_email(self, value):
        email = normalize_email(value)
        qs = User.objects.filter(email__iexact=email)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.user_id)
        if qs.exists():
            raise serializers.ValidationError('Email already registered.')
        return email

    def validate_password(self, value):
        return validate_strong_password(value)

    def validate(self, attrs):
        if self.instance is None and not attrs.get('password'):
            raise serializers.ValidationError({'password': 'Password is required to create a doctor account.'})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        user_data = validated_data.pop('user')
        password = validated_data.pop('password')
        email = normalize_email(user_data['email'])
        username = (user_data.get('username') or '').strip() or generate_unique_username(email, prefix='dr')
        user = User.objects.create_user(
            username=username, email=email, password=password,
            first_name=user_data['first_name'], last_name=user_data.get('last_name', ''),
            is_active=user_data.get('is_active', True),
        )
        group, _ = Group.objects.get_or_create(name='Doctor')
        user.groups.add(group)
        return Doctor.objects.create(user=user, **validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        user_data = validated_data.pop('user', {})
        password = validated_data.pop('password', None)
        user = instance.user
        for field in ('email', 'first_name', 'last_name', 'is_active'):
            if field in user_data:
                val = normalize_email(user_data[field]) if field == 'email' else user_data[field]
                setattr(user, field, val)
        if password:
            user.set_password(password)
        user.save()
        if password or not user.is_active:
            Token.objects.filter(user=user).delete()
        return super().update(instance, validated_data)



class NurseSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True)
    full_name = serializers.ReadOnlyField()
    department_name = serializers.CharField(source='department.name', read_only=True, allow_null=True)

    class Meta:
        model = Nurse
        fields = ['id', 'first_name', 'last_name', 'full_name', 'gender', 'phone', 'email', 'address',
                  'department', 'department_name', 'shift', 'salary', 'joining_date', 'is_active',
                  'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
        extra_kwargs = {'salary': {'min_value': 0}}


class StaffSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True)
    full_name = serializers.ReadOnlyField()
    department_name = serializers.CharField(source='department.name', read_only=True, allow_null=True)

    class Meta:
        model = Staff
        fields = ['id', 'first_name', 'last_name', 'full_name', 'gender', 'phone', 'email', 'address',
                  'role', 'department', 'department_name', 'salary', 'joining_date', 'is_active',
                  'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
        extra_kwargs = {'salary': {'min_value': 0}}


class CashierSerializer(StaffSerializer):
    """Cashier = Staff jis ka role hamesha 'Cashier' hota hai."""

    class Meta(StaffSerializer.Meta):
        read_only_fields = StaffSerializer.Meta.read_only_fields + ['role']



class RoomSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source='department.name', read_only=True, allow_null=True)
    current_occupancy = serializers.ReadOnlyField()
    available_beds = serializers.SerializerMethodField()

    class Meta:
        model = Room
        fields = ['id', 'room_number', 'room_type', 'floor', 'capacity', 'price_per_day', 'status',
                  'department', 'department_name', 'description', 'current_occupancy',
                  'available_beds', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
        extra_kwargs = {'capacity': {'min_value': 1}, 'price_per_day': {'min_value': 0}}

    def get_available_beds(self, obj):
        return max(obj.capacity - obj.current_occupancy, 0)

    def validate(self, attrs):
        room = self.instance
        if room is not None:
            capacity = attrs.get('capacity', room.capacity)
            if capacity < room.current_occupancy:
                raise serializers.ValidationError(
                    {'capacity': f'Capacity cannot be less than current occupancy ({room.current_occupancy}).'})
            if attrs.get('status') == 'Maintenance' and room.current_occupancy > 0:
                raise serializers.ValidationError(
                    {'status': 'Room has admitted patients. Discharge or move them before Maintenance.'})
        return attrs

    def create(self, validated_data):
        requested = validated_data.pop('status', 'Available')
        validated_data['status'] = 'Maintenance' if requested == 'Maintenance' else 'Available'
        return sync_room_status(super().create(validated_data))

    def update(self, instance, validated_data):
        requested = validated_data.pop('status', None)
        if requested == 'Maintenance':
            instance.status = 'Maintenance'
        elif requested in ('Available', 'Occupied'):
            instance.status = 'Available'
        room = super().update(instance, validated_data)
        return sync_room_status(room)


class RoomStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=['Available', 'Maintenance'])



class AppointmentSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    doctor_name = serializers.CharField(source='doctor.full_name', read_only=True)
    department_id = serializers.IntegerField(source='doctor.department_id', read_only=True)
    department_name = serializers.CharField(source='doctor.department.name', read_only=True,
                                            allow_null=True)
    department = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.all(), required=False, allow_null=True, write_only=True
    )

    class Meta:
        model = Appointment
        fields = ['id', 'patient', 'patient_name', 'doctor', 'doctor_name',
                  'department', 'department_id', 'department_name',
                  'appointment_date', 'appointment_time', 'consultation_fee', 'reason', 'status', 'admin_remarks',
                  'created_at', 'updated_at']
        read_only_fields = ['consultation_fee', 'created_at', 'updated_at']

    def create(self, validated_data):
        fee = validated_data['doctor'].consultation_fee
        validated_data['consultation_fee'] = fee if fee and fee > 0 else None
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if 'doctor' in validated_data and validated_data['doctor'].pk != instance.doctor_id:
            fee = validated_data['doctor'].consultation_fee
            validated_data['consultation_fee'] = fee if fee and fee > 0 else None
        return super().update(instance, validated_data)

    def validate(self, attrs):
        inst = self.instance
        doctor = attrs.get('doctor', inst.doctor if inst else None)
        department = attrs.pop('department', None)
        if department is not None and doctor is not None and doctor.department_id != department.id:
            raise serializers.ValidationError(
                {'doctor': 'Selected doctor does not belong to the chosen department.'}
            )
        date = attrs.get('appointment_date', inst.appointment_date if inst else None)
        time = attrs.get('appointment_time', inst.appointment_time if inst else None)
        status = attrs.get('status', inst.status if inst else 'Pending')

        if inst is None:
            if status not in ('Pending', 'Approved'):
                raise serializers.ValidationError({'status': 'New appointment must be Pending or Approved.'})
            if date is not None and date < timezone.localdate():
                raise serializers.ValidationError({'appointment_date': 'Appointment date cannot be in the past.'})
        else:
            if 'appointment_date' in attrs and date != inst.appointment_date and date < timezone.localdate():
                raise serializers.ValidationError({'appointment_date': 'Appointment date cannot be in the past.'})
            if status != inst.status and status not in Appointment.TRANSITIONS[inst.status]:
                raise serializers.ValidationError(
                    {'status': f'Cannot change status from {inst.status} to {status}.'})

        if doctor is not None and not doctor.user.is_active:
            raise serializers.ValidationError({'doctor': 'This doctor is deactivated.'})

        if status in ('Pending', 'Approved'):
            clash = Appointment.objects.filter(doctor=doctor, appointment_date=date,
                                               appointment_time=time,
                                               status__in=['Pending', 'Approved'])
            if inst is not None:
                clash = clash.exclude(pk=inst.pk)
            if clash.exists():
                raise serializers.ValidationError(
                    'This doctor already has an appointment at that date and time.')
        return attrs


class AppointmentStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[s[0] for s in Appointment.STATUSES])
    remarks = serializers.CharField(required=False, allow_blank=True)


class AppointmentRemarksSerializer(serializers.Serializer):
    remarks = serializers.CharField(required=False, allow_blank=True)



def check_room_available(room):
    if room.status == 'Maintenance':
        raise serializers.ValidationError({'room': f'{room} is under maintenance.'})
    if room.current_occupancy >= room.capacity:
        raise serializers.ValidationError({'room': f'{room} is full.'})


class AdmissionSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    room_number = serializers.CharField(source='room.room_number', read_only=True)
    doctor_name = serializers.CharField(source='doctor.full_name', read_only=True, allow_null=True)
    nurse_name = serializers.CharField(source='nurse.full_name', read_only=True, allow_null=True)

    class Meta:
        model = Admission
        fields = ['id', 'patient', 'patient_name', 'room', 'room_number', 'doctor', 'doctor_name',
                  'nurse', 'nurse_name',
                  'admission_date', 'discharge_date', 'reason', 'diagnosis', 'status', 'notes',
                  'created_at', 'updated_at']
        read_only_fields = ['discharge_date', 'status', 'created_at', 'updated_at']

    def validate(self, attrs):
        inst = self.instance
        if inst is None:
            patient = attrs['patient']
            if Admission.objects.filter(patient=patient, status='Admitted').exists():
                raise serializers.ValidationError({'patient': 'This patient is already admitted.'})
            check_room_available(attrs['room'])
        else:
            if 'patient' in attrs and attrs['patient'] != inst.patient:
                raise serializers.ValidationError({'patient': 'Patient cannot be changed.'})
            if inst.status == 'Discharged' and 'room' in attrs and attrs['room'] != inst.room:
                raise serializers.ValidationError({'room': 'Discharged admission cannot change room.'})
            if 'room' in attrs and attrs['room'] != inst.room:
                check_room_available(attrs['room'])
        if attrs.get('doctor') is not None and not attrs['doctor'].user.is_active:
            raise serializers.ValidationError({'doctor': 'This doctor is deactivated.'})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        admission = super().create(validated_data)
        sync_room_status(admission.room)
        return admission

    @transaction.atomic
    def update(self, instance, validated_data):
        old_room = instance.room
        admission = super().update(instance, validated_data)
        if admission.room_id != old_room.pk:
            sync_room_status(old_room)
            sync_room_status(admission.room)
        return admission


class DischargeSerializer(serializers.Serializer):
    discharge_date = serializers.DateTimeField(required=False)
    notes = serializers.CharField(required=False, allow_blank=True)


class AssignRoomSerializer(serializers.Serializer):
    room = serializers.PrimaryKeyRelatedField(queryset=Room.objects.all())



class MedicineSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True)
    is_low_stock = serializers.ReadOnlyField()

    class Meta:
        model = Medicine
        fields = ['id', 'name', 'generic_name', 'category', 'manufacturer', 'description', 'price',
                  'quantity', 'low_stock_threshold', 'is_low_stock', 'expiry_date', 'is_active',
                  'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
        extra_kwargs = {'price': {'min_value': 0}}


class StockAdjustSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=['add', 'remove', 'set'])
    quantity = serializers.IntegerField(min_value=0)

    def validate(self, attrs):
        if attrs['action'] in ('add', 'remove') and attrs['quantity'] < 1:
            raise serializers.ValidationError({'quantity': 'Quantity must be at least 1.'})
        return attrs



class PrescriptionItemSerializer(serializers.ModelSerializer):
    medicine_name = serializers.CharField(source='medicine.name', read_only=True)

    class Meta:
        model = PrescriptionItem
        fields = ['id', 'medicine', 'medicine_name', 'dosage', 'frequency', 'duration_days',
                  'quantity', 'instructions']
        extra_kwargs = {'duration_days': {'min_value': 1}, 'quantity': {'min_value': 1}}

    def validate_medicine(self, value):
        if not value.is_active:
            raise serializers.ValidationError(f'{value.name} is not active.')
        return value


class PrescriptionSerializer(serializers.ModelSerializer):
    items = PrescriptionItemSerializer(many=True, allow_empty=False)
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    doctor_name = serializers.CharField(source='doctor.full_name', read_only=True)

    class Meta:
        model = Prescription
        fields = ['id', 'patient', 'patient_name', 'doctor', 'doctor_name', 'appointment',
                  'diagnosis', 'notes', 'items', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def validate(self, attrs):
        inst = self.instance
        patient = attrs.get('patient', inst.patient if inst else None)
        doctor = attrs.get('doctor', inst.doctor if inst else None)
        appointment = attrs.get('appointment', inst.appointment if inst else None)
        if appointment is not None and (appointment.patient_id != patient.pk
                                        or appointment.doctor_id != doctor.pk):
            raise serializers.ValidationError(
                {'appointment': 'Appointment must belong to the same patient and doctor.'})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        items = validated_data.pop('items')
        prescription = Prescription.objects.create(**validated_data)
        PrescriptionItem.objects.bulk_create(
            [PrescriptionItem(prescription=prescription, **i) for i in items])
        return prescription

    @transaction.atomic
    def update(self, instance, validated_data):
        items = validated_data.pop('items', None)
        instance = super().update(instance, validated_data)
        if items is not None:
            instance.items.all().delete()
            PrescriptionItem.objects.bulk_create(
                [PrescriptionItem(prescription=instance, **i) for i in items])
        return instance



class BillItemSerializer(serializers.ModelSerializer):
    line_total = serializers.ReadOnlyField()

    class Meta:
        model = BillItem
        fields = ['id', 'description', 'quantity', 'unit_price', 'line_total']
        extra_kwargs = {'quantity': {'min_value': 1}, 'unit_price': {'min_value': 0}}


class BillPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['id', 'amount', 'method', 'payment_date', 'reference']


class BillSerializer(serializers.ModelSerializer):
    items = BillItemSerializer(many=True, allow_empty=False)
    payments = BillPaymentSerializer(many=True, read_only=True)
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    balance = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = Bill
        fields = ['id', 'bill_number', 'patient', 'patient_name', 'appointment', 'admission',
                  'description', 'items', 'subtotal', 'discount', 'tax', 'total_amount',
                  'paid_amount', 'balance', 'status', 'due_date', 'payments',
                  'created_at', 'updated_at']
        read_only_fields = ['bill_number', 'subtotal', 'total_amount', 'paid_amount', 'status',
                            'created_at', 'updated_at']
        extra_kwargs = {'discount': {'min_value': 0}, 'tax': {'min_value': 0}}

    def validate(self, attrs):
        inst = self.instance
        patient = attrs.get('patient', inst.patient if inst else None)
        if inst is not None and 'patient' in attrs and attrs['patient'] != inst.patient:
            raise serializers.ValidationError({'patient': 'Patient cannot be changed on a bill.'})
        for key in ('appointment', 'admission'):
            obj = attrs.get(key)
            if obj is not None and obj.patient_id != patient.pk:
                raise serializers.ValidationError({key: f'This {key} belongs to another patient.'})

        items = attrs.get('items')
        if items is not None:
            subtotal = sum((i['quantity'] * i['unit_price'] for i in items), Decimal('0.00'))
        else:
            subtotal = inst.subtotal
        discount = attrs.get('discount', inst.discount if inst else Decimal('0.00'))
        tax = attrs.get('tax', inst.tax if inst else Decimal('0.00'))
        if discount > subtotal:
            raise serializers.ValidationError({'discount': f'Discount cannot exceed subtotal ({subtotal}).'})
        total = subtotal - discount + tax
        if inst is not None and total < inst.paid_amount:
            raise serializers.ValidationError(
                f'New total ({total}) cannot be less than the amount already paid ({inst.paid_amount}).')
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        items = validated_data.pop('items')
        bill = Bill.objects.create(**validated_data)
        BillItem.objects.bulk_create([BillItem(bill=bill, **i) for i in items])
        bill.recalculate_totals()
        return bill

    @transaction.atomic
    def update(self, instance, validated_data):
        items = validated_data.pop('items', None)
        instance = super().update(instance, validated_data)
        if items is not None:
            instance.items.all().delete()
            BillItem.objects.bulk_create([BillItem(bill=instance, **i) for i in items])
        instance.recalculate_totals()
        return instance


class PaymentSerializer(serializers.ModelSerializer):
    bill_number = serializers.CharField(source='bill.bill_number', read_only=True)
    patient_name = serializers.CharField(source='bill.patient.full_name', read_only=True)
    received_by_name = serializers.CharField(source='received_by.username', read_only=True,
                                             allow_null=True)
    cashier_name = serializers.CharField(source='cashier.full_name', read_only=True, allow_null=True)

    class Meta:
        model = Payment
        fields = ['id', 'bill', 'bill_number', 'patient_name', 'amount', 'method', 'payment_date',
                  'reference', 'notes', 'cashier', 'cashier_name', 'received_by', 'received_by_name',
                  'created_at', 'updated_at']
        read_only_fields = ['received_by', 'created_at', 'updated_at']
        extra_kwargs = {'amount': {'min_value': Decimal('0.01')}}

    def validate(self, attrs):
        inst = self.instance
        if inst is not None:
            if 'bill' in attrs and attrs['bill'] != inst.bill:
                raise serializers.ValidationError({'bill': 'Bill cannot be changed on a payment.'})
            bill = inst.bill
            allowed = bill.balance + inst.amount
        else:
            bill = attrs['bill']
            allowed = bill.balance
        if 'amount' in attrs or inst is None:
            if allowed <= 0:
                raise serializers.ValidationError({'bill': 'This bill is already fully paid.'})
            if attrs['amount'] > allowed:
                raise serializers.ValidationError(
                    {'amount': f'Amount exceeds the pending balance ({allowed}).'})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        bill = Bill.objects.select_for_update().get(pk=validated_data['bill'].pk)
        if bill.balance <= 0:
            raise serializers.ValidationError({'bill': 'This bill is already fully paid.'})
        if validated_data['amount'] > bill.balance:
            raise serializers.ValidationError(
                {'amount': f'Amount exceeds the pending balance ({bill.balance}).'})
        validated_data['bill'] = bill
        payment = super().create(validated_data)
        bill.refresh_payments()
        return payment

    @transaction.atomic
    def update(self, instance, validated_data):
        bill = Bill.objects.select_for_update().get(pk=instance.bill_id)
        if 'amount' in validated_data:
            allowed = bill.balance + instance.amount
            if validated_data['amount'] > allowed:
                raise serializers.ValidationError(
                    {'amount': f'Amount exceeds the pending balance ({allowed}).'})
        payment = super().update(instance, validated_data)
        bill.refresh_payments()
        return payment



class DoctorPatientClinicalSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = Patient
        fields = ['id', 'code', 'full_name', 'allergies', 'medical_history']
        read_only_fields = ['id', 'code', 'full_name']


class DoctorAdmissionClinicalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Admission
        fields = ['id', 'diagnosis', 'notes']


class DoctorPrescriptionSerializer(PrescriptionSerializer):
    class Meta(PrescriptionSerializer.Meta):
        read_only_fields = ['doctor', 'doctor_name', 'created_at', 'updated_at']

    def validate(self, attrs):
        doctor = self.context['doctor']
        inst = self.instance
        patient = attrs.get('patient', inst.patient if inst else None)
        appointment = attrs.get('appointment', inst.appointment if inst else None)

        if patient is not None:
            authorized = (
                Appointment.objects.filter(doctor=doctor, patient=patient).exists()
                or Admission.objects.filter(doctor=doctor, patient=patient).exists()
                or Prescription.objects.filter(doctor=doctor, patient=patient).exists()
            )
            if not authorized:
                raise serializers.ValidationError(
                    {'patient': 'You can only prescribe for patients assigned to you.'}
                )
        if appointment is not None and (
            appointment.doctor_id != doctor.pk
            or (patient is not None and appointment.patient_id != patient.pk)
        ):
            raise serializers.ValidationError(
                {'appointment': 'Appointment must belong to this patient and to you.'}
            )
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        validated_data['doctor'] = self.context['doctor']
        return super().create(validated_data)



class PatientAppointmentSerializer(serializers.ModelSerializer):
    reference = serializers.SerializerMethodField()
    doctor_name = serializers.SerializerMethodField()
    department_name = serializers.CharField(source='doctor.department.name', read_only=True, allow_null=True)
    doctor_specialization = serializers.CharField(source='doctor.specialization', read_only=True)

    class Meta:
        model = Appointment
        fields = ['id', 'reference', 'doctor', 'doctor_name', 'doctor_specialization', 'department_name',
                  'appointment_date', 'appointment_time', 'consultation_fee', 'reason', 'status',
                  'admin_remarks', 'created_at']

    def get_reference(self, obj):
        return f'AP-{obj.pk:05d}'

    def get_doctor_name(self, obj):
        return f'Dr. {obj.doctor.full_name}'


class PatientBillSerializer(serializers.ModelSerializer):
    items = BillItemSerializer(many=True, read_only=True)
    payments = BillPaymentSerializer(many=True, read_only=True)
    balance = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    appointment_reference = serializers.SerializerMethodField()
    admission_reference = serializers.SerializerMethodField()

    class Meta:
        model = Bill
        fields = ['id', 'bill_number', 'created_at', 'description',
                  'appointment', 'appointment_reference', 'admission', 'admission_reference',
                  'subtotal', 'discount', 'tax', 'total_amount', 'paid_amount',
                  'balance', 'due_date', 'status', 'items', 'payments']

    def get_appointment_reference(self, obj):
        if not obj.appointment_id:
            return None
        appt = obj.appointment
        return f'AP-{appt.pk:05d} ({appt.appointment_date})'

    def get_admission_reference(self, obj):
        if not obj.admission_id:
            return None
        adm = obj.admission
        room_no = adm.room.room_number if adm.room_id else ''
        return f'ADM-{adm.pk:05d} (Room {room_no})'


class PatientPrescriptionSerializer(serializers.ModelSerializer):
    reference = serializers.SerializerMethodField()
    doctor_name = serializers.SerializerMethodField()
    items = PrescriptionItemSerializer(many=True, read_only=True)

    class Meta:
        model = Prescription
        fields = ['id', 'reference', 'doctor', 'doctor_name', 'appointment',
                  'diagnosis', 'notes', 'items', 'created_at']

    def get_reference(self, obj):
        return f'RX-{obj.pk:05d}'

    def get_doctor_name(self, obj):
        return f'Dr. {obj.doctor.full_name}'



class AdminUserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, default='')
    password = serializers.CharField(write_only=True, required=False, allow_blank=True, style={'input_type': 'password'})
    confirm_password = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'full_name', 'email', 'phone',
                  'is_active', 'password', 'confirm_password', 'date_joined', 'last_login']
        read_only_fields = ['id', 'username', 'full_name', 'date_joined', 'last_login']

    def get_full_name(self, obj):
        return f'{obj.first_name} {obj.last_name}'.strip() or obj.username

    def to_representation(self, instance):
        data = super().to_representation(instance)
        profile = getattr(instance, 'admin_profile', None)
        data['phone'] = profile.phone if profile else ''
        return data

    def validate_email(self, value):
        email = normalize_email(value)
        qs = User.objects.filter(email__iexact=email)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Another account with this email already exists.')
        return email

    def validate_phone(self, value):
        return validate_phone_number(value, min_digits=1, required=False)

    def validate(self, attrs):
        pwd = attrs.get('password') or ''
        conf = attrs.get('confirm_password') or ''
        if self.instance is None and not pwd:
            raise serializers.ValidationError({'password': 'Password is required to create an admin account.'})
        if pwd or conf:
            if pwd != conf:
                raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
            temp_user = self.instance or User(
                username=attrs.get('email', ''),
                email=attrs.get('email', ''),
                first_name=attrs.get('first_name', ''),
                last_name=attrs.get('last_name', ''),
            )
            try:
                validate_strong_password(pwd, user=temp_user)
            except serializers.ValidationError as exc:
                raise serializers.ValidationError({'password': exc.detail})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        phone = validated_data.pop('phone', '')
        password = validated_data.pop('password')
        validated_data.pop('confirm_password', None)
        email = normalize_email(validated_data['email'])
        username = generate_unique_username(email, prefix='admin')
        user = User.objects.create_superuser(
            username=username,
            email=email,
            password=password,
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
        )
        user.is_active = validated_data.get('is_active', True)
        user.save(update_fields=['is_active'])
        AdminProfile.objects.create(user=user, phone=phone)
        return user

    @transaction.atomic
    def update(self, instance, validated_data):
        phone = validated_data.pop('phone', None)
        password = validated_data.pop('password', None)
        validated_data.pop('confirm_password', None)
        request = self.context.get('request')
        new_active = validated_data.get('is_active', instance.is_active)
        if not new_active:
            if request and request.user.pk == instance.pk:
                raise serializers.ValidationError({'is_active': 'You cannot deactivate your own admin account.'})
            if instance.is_active and User.objects.filter(is_superuser=True, is_active=True).exclude(pk=instance.pk).count() == 0:
                raise serializers.ValidationError({'is_active': 'Cannot deactivate the last active administrator.'})
        for field in ('first_name', 'last_name', 'email', 'is_active'):
            if field in validated_data:
                val = normalize_email(validated_data[field]) if field == 'email' else validated_data[field]
                setattr(instance, field, val)
        if password:
            instance.set_password(password)
        instance.save()
        if password or not instance.is_active:
            Token.objects.filter(user=instance).delete()
        if phone is not None:
            AdminProfile.objects.update_or_create(user=instance, defaults={'phone': phone})
        return instance


class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = ['id', 'name', 'email', 'phone', 'subject', 'message', 'is_resolved', 'created_at']
        read_only_fields = ['id', 'created_at']
