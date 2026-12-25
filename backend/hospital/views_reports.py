"""Phase 11: Dashboard, reports aur analytics."""
from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import (ActivityLog, Appointment, Bill, Department, Doctor, Nurse, Patient, Payment,
                     Room, Staff)
from .views_base import HospitalAPIView

ZERO = Decimal('0.00')


def _money(value):
    """Hamesha 2 decimal wali string, e.g. '400.00'."""
    return str(Decimal(value if value is not None else 0).quantize(Decimal('0.01')))


def _date_range(request, default_days):
    """?date_from=YYYY-MM-DD&date_to=YYYY-MM-DD (default: pichle default_days din)."""
    from django.utils.dateparse import parse_date
    today = timezone.localdate()
    raw_from, raw_to = request.query_params.get('date_from'), request.query_params.get('date_to')
    date_to = parse_date(raw_to) if raw_to else today
    date_from = parse_date(raw_from) if raw_from else today - timedelta(days=default_days)
    if date_from is None or date_to is None:
        raise ValidationError('Dates must be in YYYY-MM-DD format.')
    if date_from > date_to:
        raise ValidationError('date_from cannot be after date_to.')
    return date_from, date_to


def _recent_activities(limit):
    return [{
        'id': a.id, 'action': a.action, 'entity': a.entity, 'entity_id': a.entity_id,
        'description': a.description, 'user': a.user.username if a.user else None,
        'created_at': a.created_at,
    } for a in ActivityLog.objects.select_related('user')[:limit]]


def _pending_amount_expr():
    return ExpressionWrapper(F('total_amount') - F('paid_amount'),
                             output_field=DecimalField(max_digits=14, decimal_places=2))


class DashboardView(HospitalAPIView):
    """GET /api/admin/dashboard/"""

    def get(self, request):
        today = timezone.localdate()
        pending = Bill.objects.filter(status__in=['Unpaid', 'Partial'])
        data = {
            'total_patients': Patient.objects.count(),
            'total_doctors': Doctor.objects.count(),
            'total_nurses': Nurse.objects.count(),
            'total_staff': Staff.objects.count(),
            'total_appointments': Appointment.objects.count(),
            'todays_appointments': Appointment.objects.filter(appointment_date=today).count(),
            'pending_appointments': Appointment.objects.filter(status='Pending').count(),
            'total_revenue': _money(Payment.objects.aggregate(s=Sum('amount'))['s']),
            'pending_bills': pending.count(),
            'pending_amount': _money(pending.aggregate(s=Sum(_pending_amount_expr()))['s']),
            'available_rooms': Room.objects.filter(status='Available').count(),
            'occupied_rooms': Room.objects.filter(status='Occupied').count(),
            'recent_activities': _recent_activities(10),
        }
        return Response(data)


class AppointmentReportView(HospitalAPIView):
    """GET /api/admin/reports/appointments/?period=daily|monthly&date_from=&date_to="""

    def get(self, request):
        period = request.query_params.get('period', 'daily')
        if period not in ('daily', 'monthly'):
            raise ValidationError({'period': 'Use "daily" or "monthly".'})
        date_from, date_to = _date_range(request, 30 if period == 'daily' else 365)
        qs = Appointment.objects.filter(appointment_date__range=(date_from, date_to))
        if period == 'daily':
            rows = qs.values('appointment_date').annotate(total=Count('id')).order_by('appointment_date')
            series = [{'date': r['appointment_date'], 'total': r['total']} for r in rows]
        else:
            rows = qs.annotate(month=TruncMonth('appointment_date')).values('month').annotate(
                total=Count('id')).order_by('month')
            series = [{'month': r['month'].strftime('%Y-%m'), 'total': r['total']} for r in rows]
        by_status = {r['status']: r['total'] for r in qs.values('status').annotate(total=Count('id'))}
        return Response({'period': period, 'date_from': date_from, 'date_to': date_to,
                         'total': qs.count(), 'by_status': by_status, 'series': series})


class RevenueReportView(HospitalAPIView):
    """GET /api/admin/reports/revenue/?period=daily|monthly&date_from=&date_to="""

    def get(self, request):
        period = request.query_params.get('period', 'daily')
        if period not in ('daily', 'monthly'):
            raise ValidationError({'period': 'Use "daily" or "monthly".'})
        date_from, date_to = _date_range(request, 30 if period == 'daily' else 365)
        qs = Payment.objects.filter(payment_date__range=(date_from, date_to))
        if period == 'daily':
            rows = qs.values('payment_date').annotate(revenue=Sum('amount')).order_by('payment_date')
            series = [{'date': r['payment_date'], 'revenue': _money(r['revenue'])} for r in rows]
        else:
            rows = qs.annotate(month=TruncMonth('payment_date')).values('month').annotate(
                revenue=Sum('amount')).order_by('month')
            series = [{'month': r['month'].strftime('%Y-%m'), 'revenue': _money(r['revenue'])} for r in rows]
        return Response({'period': period, 'date_from': date_from, 'date_to': date_to,
                         'total_revenue': _money(qs.aggregate(s=Sum('amount'))['s']), 'series': series})


class PaymentReportView(HospitalAPIView):
    """GET /api/admin/reports/payments/?date_from=&date_to="""

    def get(self, request):
        date_from, date_to = _date_range(request, 30)
        qs = Payment.objects.filter(payment_date__range=(date_from, date_to))
        by_method = [{'method': r['method'], 'count': r['count'], 'total': _money(r['total'])}
                     for r in qs.values('method').annotate(count=Count('id'), total=Sum('amount'))
                     .order_by('-total')]
        pending = Bill.objects.filter(status__in=['Unpaid', 'Partial'])
        return Response({
            'date_from': date_from, 'date_to': date_to,
            'payments_count': qs.count(),
            'total_received': _money(qs.aggregate(s=Sum('amount'))['s']),
            'by_method': by_method,
            'pending_bills': pending.count(),
            'pending_amount': _money(pending.aggregate(s=Sum(_pending_amount_expr()))['s']),
            'bills_by_status': {r['status']: r['total'] for r in
                                Bill.objects.values('status').annotate(total=Count('id'))},
        })


class RoomOccupancyReportView(HospitalAPIView):
    """GET /api/admin/reports/rooms/"""

    def get(self, request):
        rooms = list(Room.objects.annotate(
            occ=Count('admissions', filter=Q(admissions__status='Admitted'))
        ))
        total_beds = sum(r.capacity for r in rooms)
        occupied_beds = sum(r.occ for r in rooms)
        by_type = []
        for t, _label in Room.TYPES:
            group = [r for r in rooms if r.room_type == t]
            if group:
                by_type.append({'room_type': t, 'rooms': len(group),
                                'beds': sum(r.capacity for r in group),
                                'occupied_beds': sum(r.occ for r in group)})
        by_status = {s: 0 for s, _l in Room.STATUSES}
        for r in rooms:
            if r.status in by_status:
                by_status[r.status] += 1
        return Response({
            'total_rooms': len(rooms),
            'by_status': by_status,
            'total_beds': total_beds, 'occupied_beds': occupied_beds,
            'occupancy_rate_percent': round(occupied_beds * 100 / total_beds, 1) if total_beds else 0,
            'by_type': by_type,
        })


class DepartmentStatsView(HospitalAPIView):
    """GET /api/admin/reports/departments/"""

    def get(self, request):
        depts = Department.objects.annotate(
            doctors_cnt=Count('doctors', distinct=True),
            nurses_cnt=Count('nurses', distinct=True),
            staff_cnt=Count('staff_members', distinct=True),
            rooms_cnt=Count('rooms', distinct=True),
            appts_cnt=Count('doctors__appointments', distinct=True),
        )
        data = [{
            'id': d.id, 'name': d.name, 'is_active': d.is_active,
            'doctors': d.doctors_cnt, 'nurses': d.nurses_cnt,
            'staff': d.staff_cnt, 'rooms': d.rooms_cnt,
            'appointments': d.appts_cnt,
        } for d in depts]
        return Response(data)


class RecentActivitiesView(HospitalAPIView):
    """GET /api/admin/reports/recent-activities/?limit=20"""

    def get(self, request):
        try:
            limit = min(max(int(request.query_params.get('limit', 20)), 1), 100)
        except ValueError:
            raise ValidationError({'limit': 'Must be a number.'})
        return Response(_recent_activities(limit))
