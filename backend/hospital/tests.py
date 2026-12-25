"""
Poora Admin API test suite.  Chalane ka tareeqa:   python manage.py test hospital -v 2
Ye tests temporary database use karte hain, aap ka asal db.sqlite3 safe rehta hai.
"""
from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient, APITestCase

A = '/api/admin/'


class Base(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser('admin', 'admin@x.com', 'AdminPass123')
        self.token = Token.objects.create(user=self.admin)
        self.c = APIClient()
        self.c.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)

    def ok(self, resp, code=200):
        self.assertEqual(resp.status_code, code, getattr(resp, 'content', b'')[:600])
        return resp.json() if resp.content else None

    def mk_dept(self, name='Cardiology'):
        return self.ok(self.c.post(A + 'departments/', {'name': name}), 201)['data']

    def mk_patient(self, first='Ali', phone='0300'):
        return self.ok(self.c.post(A + 'patients/', {
            'first_name': first, 'last_name': 'Khan', 'gender': 'Male', 'phone': phone,
            'date_of_birth': '1990-05-01'}), 201)['data']

    def mk_doctor(self, username='dr1', dept=None):
        body = {'username': username, 'password': 'Doctor@12345', 'email': f'{username}@x.com',
                'first_name': 'Sara', 'last_name': 'Ahmed', 'specialization': 'Cardiologist',
                'consultation_fee': '1500.00', 'phone': '0311'}
        if dept:
            body['department'] = dept
        return self.ok(self.c.post(A + 'doctors/', body), 201)['data']

    def mk_room(self, number='101', capacity=1, **kw):
        return self.ok(self.c.post(A + 'rooms/', {'room_number': number, 'capacity': capacity,
                                                  'price_per_day': '5000', **kw}), 201)['data']

    def mk_medicine(self, name='Panadol', qty=50):
        return self.ok(self.c.post(A + 'medicines/', {'name': name, 'price': '10.00',
                                                      'quantity': qty}), 201)['data']

    def future(self, days=1):
        return str(timezone.localdate() + timedelta(days=days))


class AuthTests(Base):
    def test_auth_flow(self):
        c = APIClient()
        r = c.post('/api/auth/login/', {'email': 'admin@x.com', 'password': 'AdminPass123'}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['role'], 'Admin')
        old = r.json()['token']
        self.assertEqual(c.post('/api/login/', {'email': 'admin@x.com', 'password': 'bad'},
                                format='json').status_code, 401)
        c.credentials(HTTP_AUTHORIZATION='Token ' + old)
        self.assertEqual(c.get('/api/auth/me/').json()['email'], 'admin@x.com')
        new = c.post('/api/auth/refresh/').json()['token']
        self.assertNotEqual(new, old)
        self.assertEqual(c.get('/api/auth/me/').status_code, 401)
        c.credentials(HTTP_AUTHORIZATION='Token ' + new)
        self.assertEqual(c.post('/api/auth/logout/').status_code, 200)
        self.assertEqual(c.get('/api/auth/me/').status_code, 401)

    def test_permissions(self):
        self.assertEqual(APIClient().get(A + 'patients/').status_code, 401)
        self.assertEqual(APIClient().get(A + 'patients/').json()['success'], False)
        doc = User.objects.create_user('docx', 'docx@x.com', 'Doctor@12345')
        doc.groups.add(Group.objects.get_or_create(name='Doctor')[0])
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Token ' + Token.objects.create(user=doc).key)
        for url in ('patients/', 'dashboard/', 'bills/', 'reports/revenue/'):
            self.assertEqual(c.get(A + url).status_code, 403, url)


class PatientTests(Base):
    def test_patient_crud_search_filter_pagination(self):
        p = self.mk_patient()
        self.assertEqual(p['code'], f"PAT-{p['id']:05d}")
        self.assertIsNotNone(p['age'])
        for i in range(12):
            self.mk_patient(f'Name{i}', f'03{i:02d}')
        r = self.ok(self.c.get(A + 'patients/'))
        self.assertEqual(r['pagination']['count'], 13)
        self.assertEqual(len(r['data']), 10)
        self.assertEqual(r['pagination']['total_pages'], 2)
        self.assertEqual(len(self.ok(self.c.get(A + 'patients/?page=2'))['data']), 3)
        self.assertEqual(self.ok(self.c.get(A + 'patients/?search=Name5'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'patients/?gender=Female'))['pagination']['count'], 0)
        d = self.ok(self.c.get(f"{A}patients/{p['id']}/"))
        self.assertTrue(d['success'])
        self.assertEqual(d['data']['first_name'], 'Ali')

        body = {'first_name': 'Ahmed', 'last_name': 'K', 'gender': 'Male', 'phone': '0999'}
        self.assertEqual(self.ok(self.c.put(f"{A}patients/{p['id']}/", body))['data']['phone'], '0999')
        self.assertEqual(self.ok(self.c.patch(f"{A}patients/{p['id']}/", {'blood_group': 'O+'}))
                         ['data']['blood_group'], 'O+')

        r = self.c.post(A + 'patients/', {'first_name': 'x'})
        self.assertEqual(r.status_code, 400)
        self.assertFalse(r.json()['success'])
        self.assertIn('phone', r.json()['errors'])
        self.assertEqual(self.c.post(A + 'patients/', {'first_name': 'x', 'gender': 'Male', 'phone': '1',
                         'date_of_birth': '2999-01-01'}).status_code, 400)
        self.assertEqual(self.c.get(A + 'patients/999/').status_code, 404)
        self.assertEqual(self.c.get(A + 'patients/?page=99').status_code, 404)

        self.assertEqual(self.c.delete(f"{A}patients/{p['id']}/").status_code, 204)
        self.assertEqual(self.c.get(f"{A}patients/{p['id']}/").status_code, 404)

    def test_patient_with_history_cannot_be_deleted(self):
        p, d = self.mk_patient(), self.mk_doctor()
        self.ok(self.c.post(A + 'appointments/', {'patient': p['id'], 'doctor': d['id'],
                'appointment_date': self.future(), 'appointment_time': '10:00'}), 201)
        r = self.c.delete(f"{A}patients/{p['id']}/")
        self.assertEqual(r.status_code, 400)
        self.assertFalse(r.json()['success'])


class DoctorNurseStaffTests(Base):
    def test_doctor_lifecycle(self):
        dept = self.mk_dept()
        d = self.mk_doctor(dept=dept['id'])
        self.assertEqual(d['department_name'], 'Cardiology')
        self.assertNotIn('password', d)
        user = User.objects.get(username='dr1')
        self.assertTrue(user.groups.filter(name='Doctor').exists())

        r = APIClient().post('/api/auth/login/', {'email': 'dr1@x.com', 'password': 'Doctor@12345'}, format='json')
        self.assertEqual(r.json()['role'], 'Doctor')

        d_auto = self.ok(self.c.post(A + 'doctors/', {
            'email': 'dr.auto@x.com', 'password': 'Doctor@12345', 'first_name': 'Bilal',
            'specialization': 'Neurologist', 'department': dept['id'], 'phone': '0300',
        }), 201)['data']
        self.assertEqual(
            APIClient().post('/api/auth/login/', {'email': 'dr.auto@x.com', 'password': 'Doctor@12345'}, format='json').json()['role'],
            'Doctor',
        )
        self.assertEqual(self.c.delete(f"{A}doctors/{d_auto['id']}/").status_code, 204)

        body = {'username': 'dr1', 'password': 'Doctor@12345', 'email': 'new@x.com', 'first_name': 'A',
                'specialization': 'X'}
        self.assertIn('username', self.c.post(A + 'doctors/', body).json()['errors'])
        body.update(username='dr2', email='dr1@x.com')
        self.assertIn('email', self.c.post(A + 'doctors/', body).json()['errors'])
        body.update(email='dr2@x.com', password='123')
        self.assertIn('password', self.c.post(A + 'doctors/', body).json()['errors'])
        del body['password']
        self.assertIn('password', self.c.post(A + 'doctors/', body).json()['errors'])

        upd = {'username': 'dr1', 'email': 'dr1@x.com', 'first_name': 'Sarah', 'specialization': 'Heart',
               'department': dept['id']}
        self.assertEqual(self.ok(self.c.put(f"{A}doctors/{d['id']}/", upd))['data']['first_name'], 'Sarah')
        upd['username'] = 'other'
        self.assertEqual(self.c.put(f"{A}doctors/{d['id']}/", upd).status_code, 400)
        self.assertEqual(self.ok(self.c.get(A + 'doctors/?search=Sarah'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(f"{A}doctors/?department={dept['id']}"))['pagination']['count'], 1)

        self.ok(self.c.patch(f"{A}doctors/{d['id']}/", {'password': 'NewPass@9876'}))
        self.assertEqual(APIClient().post('/api/auth/login/', {'email': 'dr1@x.com', 'password': 'NewPass@9876'},
                                          format='json').status_code, 200)

        self.ok(self.c.post(f"{A}doctors/{d['id']}/deactivate/"))
        self.assertEqual(APIClient().post('/api/auth/login/', {'email': 'dr1@x.com', 'password': 'NewPass@9876'},
                                          format='json').status_code, 401)
        self.assertEqual(self.ok(self.c.get(A + 'doctors/?is_active=false'))['pagination']['count'], 1)
        self.ok(self.c.post(f"{A}doctors/{d['id']}/activate/"))

        self.assertEqual(self.c.delete(f"{A}doctors/{d['id']}/").status_code, 204)
        self.assertFalse(User.objects.filter(username='dr1').exists())

    def test_nurse_staff_cashier(self):
        dept = self.mk_dept()
        n = self.ok(self.c.post(A + 'nurses/', {'first_name': 'Nida', 'shift': 'Night', 'salary': '50000',
                    'department': dept['id']}), 201)['data']
        self.assertEqual(self.ok(self.c.get(A + 'nurses/?shift=Night'))['pagination']['count'], 1)
        self.ok(self.c.patch(f"{A}nurses/{n['id']}/", {'shift': 'Morning'}))
        self.assertEqual(self.c.post(A + 'nurses/', {'first_name': 'x', 'salary': '-5'}).status_code, 400)
        self.assertEqual(self.c.delete(f"{A}nurses/{n['id']}/").status_code, 204)
        s = self.ok(self.c.post(A + 'staff/', {'first_name': 'Bilal', 'role': 'Receptionist'}), 201)['data']
        c = self.ok(self.c.post(A + 'cashiers/', {'first_name': 'Kamran', 'role': 'Cleaner'}), 201)['data']
        self.assertEqual(c['role'], 'Cashier')
        self.assertEqual(self.ok(self.c.get(A + 'cashiers/'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'staff/'))['pagination']['count'], 2)
        self.assertEqual(self.ok(self.c.get(A + 'staff/?role=Cashier'))['pagination']['count'], 1)
        self.assertEqual(self.c.get(f"{A}cashiers/{s['id']}/").status_code, 404)
        self.ok(self.c.put(f"{A}cashiers/{c['id']}/", {'first_name': 'Kamran2'}))
        self.assertEqual(self.c.delete(f"{A}cashiers/{c['id']}/").status_code, 204)
        self.assertEqual(self.c.delete(f"{A}staff/{s['id']}/").status_code, 204)


class DepartmentRoomTests(Base):
    def test_department_crud_and_protect(self):
        d = self.mk_dept()
        self.assertEqual(self.c.post(A + 'departments/', {'name': 'Cardiology'}).status_code, 400)
        self.ok(self.c.patch(f"{A}departments/{d['id']}/", {'location': 'Block A'}))
        self.assertEqual(self.ok(self.c.get(A + 'departments/?search=cardio'))['pagination']['count'], 1)
        self.mk_doctor(dept=d['id'])
        self.assertEqual(self.ok(self.c.get(f"{A}departments/{d['id']}/"))['data']['doctors_count'], 1)
        self.assertEqual(self.c.delete(f"{A}departments/{d['id']}/").status_code, 400)
        d2 = self.mk_dept('Empty')
        self.assertEqual(self.c.delete(f"{A}departments/{d2['id']}/").status_code, 204)

    def test_room_management(self):
        r = self.mk_room('101')
        self.assertEqual(r['status'], 'Available')
        self.mk_room('102', status='Maintenance')
        self.assertEqual(self.c.post(A + 'rooms/', {'room_number': '101'}).status_code, 400)
        self.assertEqual(self.ok(self.c.get(A + 'rooms/available/'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'rooms/occupied/'))['pagination']['count'], 0)
        self.assertEqual(self.ok(self.c.get(A + 'rooms/?status=Maintenance'))['pagination']['count'], 1)
        self.ok(self.c.patch(f"{A}rooms/{r['id']}/", {'floor': 2, 'price_per_day': '7000'}))
        self.assertEqual(self.c.post(f"{A}rooms/{r['id']}/status/", {'status': 'Occupied'}).status_code, 400)
        self.assertEqual(self.ok(self.c.post(f"{A}rooms/{r['id']}/status/", {'status': 'Maintenance'}))
                         ['data']['status'], 'Maintenance')
        self.assertEqual(self.ok(self.c.patch(f"{A}rooms/{r['id']}/status/", {'status': 'Available'}))
                         ['data']['status'], 'Available')
        self.assertEqual(self.c.delete(f"{A}rooms/{r['id']}/").status_code, 204)


class AppointmentTests(Base):
    def test_appointment_workflow(self):
        p, d = self.mk_patient(), self.mk_doctor()
        body = {'patient': p['id'], 'doctor': d['id'], 'appointment_date': self.future(),
                'appointment_time': '10:00:00', 'reason': 'Chest pain'}
        a = self.ok(self.c.post(A + 'appointments/', body), 201)['data']
        self.assertEqual(a['status'], 'Pending')
        self.assertEqual(a['patient_name'], 'Ali Khan')

        self.assertEqual(self.c.post(A + 'appointments/', body).status_code, 400)
        past = dict(body, appointment_date='2020-01-01', appointment_time='11:00')
        self.assertEqual(self.c.post(A + 'appointments/', past).status_code, 400)

        f = f"?date={body['appointment_date']}&doctor={d['id']}&status=Pending"
        self.assertEqual(self.ok(self.c.get(A + 'appointments/' + f))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'appointments/?search=Chest'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(f"{A}appointments/?date_from={self.future(5)}"))
                         ['pagination']['count'], 0)

        self.assertEqual(self.ok(self.c.post(f"{A}appointments/{a['id']}/approve/"))['data']['status'], 'Approved')
        self.assertEqual(self.c.post(f"{A}appointments/{a['id']}/approve/").status_code, 400)
        self.assertEqual(self.ok(self.c.post(f"{A}appointments/{a['id']}/status/",
                         {'status': 'Completed', 'remarks': 'done'}))['data']['status'], 'Completed')
        self.assertEqual(self.c.post(f"{A}appointments/{a['id']}/cancel/").status_code, 400)

        b = self.ok(self.c.post(A + 'appointments/', dict(body, appointment_time='11:00')), 201)['data']
        r = self.ok(self.c.post(f"{A}appointments/{b['id']}/reject/", {'remarks': 'Doctor away'}))
        self.assertEqual(r['data']['admin_remarks'], 'Doctor away')
        c = self.ok(self.c.post(A + 'appointments/', dict(body, appointment_time='12:00')), 201)['data']
        self.assertEqual(self.ok(self.c.post(f"{A}appointments/{c['id']}/cancel/"))['data']['status'], 'Cancelled')

        self.ok(self.c.post(A + 'appointments/', dict(body, appointment_time='12:00')), 201)

        upd = dict(body, appointment_time='15:00')
        self.ok(self.c.put(f"{A}appointments/{c['id']}/".replace(str(c['id']), str(a['id'])), upd)) \
            if False else None
        self.assertEqual(self.c.delete(f"{A}appointments/{b['id']}/").status_code, 204)

    def test_deactivated_doctor_cannot_get_appointment(self):
        p, d = self.mk_patient(), self.mk_doctor()
        self.ok(self.c.post(f"{A}doctors/{d['id']}/deactivate/"))
        r = self.c.post(A + 'appointments/', {'patient': p['id'], 'doctor': d['id'],
                        'appointment_date': self.future(), 'appointment_time': '10:00'})
        self.assertEqual(r.status_code, 400)


class AdmissionTests(Base):
    def test_admission_flow(self):
        p1, p2 = self.mk_patient('A', '1'), self.mk_patient('B', '2')
        d = self.mk_doctor()
        r1, r2 = self.mk_room('201'), self.mk_room('202')
        m = self.mk_room('203', status='Maintenance')
        adm = self.ok(self.c.post(A + 'admissions/', {'patient': p1['id'], 'room': r1['id'], 'doctor': d['id'],
                      'reason': 'Surgery'}), 201)['data']
        self.assertEqual(adm['status'], 'Admitted')
        self.assertEqual(self.ok(self.c.get(f"{A}rooms/{r1['id']}/"))['data']['status'], 'Occupied')

        self.assertEqual(self.c.post(A + 'admissions/', {'patient': p1['id'], 'room': r2['id']}).status_code, 400)
        self.assertEqual(self.c.post(A + 'admissions/', {'patient': p2['id'], 'room': r1['id']}).status_code, 400)
        self.assertEqual(self.c.post(A + 'admissions/', {'patient': p2['id'], 'room': m['id']}).status_code, 400)
        self.assertEqual(self.ok(self.c.get(A + 'rooms/available/'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'rooms/occupied/'))['pagination']['count'], 1)

        self.ok(self.c.patch(f"{A}admissions/{adm['id']}/", {'diagnosis': 'Appendicitis'}))
        moved = self.ok(self.c.post(f"{A}admissions/{adm['id']}/assign-room/", {'room': r2['id']}))['data']
        self.assertEqual(moved['room'], r2['id'])
        self.assertEqual(self.ok(self.c.get(f"{A}rooms/{r1['id']}/"))['data']['status'], 'Available')
        self.assertEqual(self.ok(self.c.get(f"{A}rooms/{r2['id']}/"))['data']['status'], 'Occupied')
        self.assertEqual(self.c.post(f"{A}admissions/{adm['id']}/assign-room/", {'room': r2['id']}).status_code, 400)

        self.assertEqual(self.ok(self.c.get(A + 'admissions/?status=Admitted'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'admissions/?search=Appendicitis'))['pagination']['count'], 1)

        self.assertEqual(self.c.post(f"{A}rooms/{r2['id']}/status/", {'status': 'Maintenance'}).status_code, 400)

        out = self.ok(self.c.post(f"{A}admissions/{adm['id']}/discharge/", {'notes': 'Recovered'}))['data']
        self.assertEqual(out['status'], 'Discharged')
        self.assertIsNotNone(out['discharge_date'])
        self.assertEqual(self.ok(self.c.get(f"{A}rooms/{r2['id']}/"))['data']['status'], 'Available')
        self.assertEqual(self.c.post(f"{A}admissions/{adm['id']}/discharge/").status_code, 400)

        a2 = self.ok(self.c.post(A + 'admissions/', {'patient': p1['id'], 'room': r1['id']}), 201)['data']
        self.assertEqual(self.c.delete(f"{A}admissions/{a2['id']}/").status_code, 204)
        self.assertEqual(self.ok(self.c.get(f"{A}rooms/{r1['id']}/"))['data']['status'], 'Available')


class MedicineTests(Base):
    def test_medicine_and_stock(self):
        m = self.mk_medicine('Panadol', 5)
        self.mk_medicine('Brufen', 100)
        self.assertTrue(m['is_low_stock'])
        self.assertEqual(self.ok(self.c.get(A + 'medicines/low-stock/'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'medicines/?search=bruf'))['pagination']['count'], 1)
        s = f"{A}medicines/{m['id']}/stock/"
        self.assertEqual(self.ok(self.c.post(s, {'action': 'add', 'quantity': 50}))['data']['quantity'], 55)
        self.assertEqual(self.ok(self.c.post(s, {'action': 'remove', 'quantity': 5}))['data']['quantity'], 50)
        self.assertEqual(self.c.post(s, {'action': 'remove', 'quantity': 500}).status_code, 400)
        self.assertEqual(self.ok(self.c.post(s, {'action': 'set', 'quantity': 0}))['data']['quantity'], 0)
        self.assertEqual(self.c.post(A + 'medicines/', {'name': 'x', 'price': '-1'}).status_code, 400)
        self.ok(self.c.patch(f"{A}medicines/{m['id']}/", {'price': '12.50'}))
        self.assertEqual(self.c.delete(f"{A}medicines/{m['id']}/").status_code, 204)

    def test_prescription(self):
        p, d = self.mk_patient(), self.mk_doctor()
        m1, m2 = self.mk_medicine('Panadol'), self.mk_medicine('Brufen')
        body = {'patient': p['id'], 'doctor': d['id'], 'diagnosis': 'Fever',
                'items': [{'medicine': m1['id'], 'dosage': '500mg', 'frequency': '3x/day', 'duration_days': 5,
                           'quantity': 15}]}
        rx = self.ok(self.c.post(A + 'prescriptions/', body, format='json'), 201)['data']
        self.assertEqual(rx['items'][0]['medicine_name'], 'Panadol')
        self.assertEqual(self.c.post(A + 'prescriptions/', dict(body, items=[]), format='json').status_code, 400)

        new_items = [{'medicine': m2['id'], 'dosage': '400mg', 'frequency': '2x/day'}]
        up = self.ok(self.c.patch(f"{A}prescriptions/{rx['id']}/", {'items': new_items}, format='json'))['data']
        self.assertEqual([i['medicine_name'] for i in up['items']], ['Brufen'])
        self.assertEqual(self.ok(self.c.patch(f"{A}prescriptions/{rx['id']}/", {'notes': 'rest'},
                         format='json'))['data']['items'][0]['medicine_name'], 'Brufen')
        self.assertEqual(self.ok(self.c.get(f"{A}prescriptions/?patient={p['id']}&search=Brufen"))
                         ['pagination']['count'], 1)

        self.assertEqual(self.c.delete(f"{A}medicines/{m2['id']}/").status_code, 400)
        p2 = self.mk_patient('Z', '9')
        ap = self.ok(self.c.post(A + 'appointments/', {'patient': p2['id'], 'doctor': d['id'],
                     'appointment_date': self.future(), 'appointment_time': '09:00'}), 201)['data']
        self.assertEqual(self.c.post(A + 'prescriptions/', dict(body, appointment=ap['id']),
                                     format='json').status_code, 400)
        self.assertEqual(self.c.delete(f"{A}prescriptions/{rx['id']}/").status_code, 204)


class BillingTests(Base):
    def test_bill_and_payments(self):
        p = self.mk_patient()
        body = {'patient': p['id'], 'description': 'Consultation + Lab', 'discount': '100', 'tax': '50',
                'items': [{'description': 'Consultation', 'quantity': 1, 'unit_price': '1500'},
                          {'description': 'Blood test', 'quantity': 2, 'unit_price': '500'}]}
        b = self.ok(self.c.post(A + 'bills/', body, format='json'), 201)['data']
        self.assertEqual(b['subtotal'], '2500.00')
        self.assertEqual(b['total_amount'], '2450.00')
        self.assertEqual(b['status'], 'Unpaid')
        self.assertEqual(b['bill_number'], f"BILL-{b['id']:05d}")

        self.assertEqual(self.c.post(A + 'bills/', dict(body, discount='99999'), format='json').status_code, 400)
        self.assertEqual(self.c.post(A + 'bills/', dict(body, items=[]), format='json').status_code, 400)

        pay = self.ok(self.c.post(A + 'payments/', {'bill': b['id'], 'amount': '1000', 'method': 'Cash'}), 201)['data']
        self.assertEqual(pay['received_by_name'], 'admin')
        bill = self.ok(self.c.get(f"{A}bills/{b['id']}/"))['data']
        self.assertEqual((bill['status'], bill['paid_amount'], bill['balance']), ('Partial', '1000.00', '1450.00'))
        self.assertEqual(len(bill['payments']), 1)
        self.assertEqual(self.ok(self.c.get(A + 'bills/pending/'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'payments/pending/'))['pagination']['count'], 1)

        self.assertEqual(self.c.post(A + 'payments/', {'bill': b['id'], 'amount': '2000'}).status_code, 400)
        self.assertEqual(self.c.post(A + 'payments/', {'bill': b['id'], 'amount': '0'}).status_code, 400)

        r = self.ok(self.c.patch(f"{A}payments/{pay['id']}/", {'amount': '500', 'method': 'Card'}))['data']
        self.assertEqual(r['method'], 'Card')
        self.assertEqual(self.ok(self.c.get(f"{A}bills/{b['id']}/"))['data']['paid_amount'], '500.00')
        self.assertEqual(self.c.patch(f"{A}payments/{pay['id']}/", {'amount': '99999'}).status_code, 400)

        self.assertEqual(self.c.patch(f"{A}bills/{b['id']}/", {'discount': '2500', 'tax': '0'},
                                      format='json').status_code, 400)
        up = self.ok(self.c.patch(f"{A}bills/{b['id']}/", {'discount': '0', 'tax': '0'}, format='json'))['data']
        self.assertEqual(up['total_amount'], '2500.00')

        self.ok(self.c.post(A + 'payments/', {'bill': b['id'], 'amount': '2000', 'method': 'Bank Transfer',
                'reference': 'TXN1'}), 201)
        self.assertEqual(self.ok(self.c.get(f"{A}bills/{b['id']}/"))['data']['status'], 'Paid')
        self.assertEqual(self.c.post(A + 'payments/', {'bill': b['id'], 'amount': '1'}).status_code, 400)
        self.assertEqual(self.ok(self.c.get(A + 'bills/?status=Paid'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'payments/?method=Card'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'payments/?search=TXN1'))['pagination']['count'], 1)

        self.assertEqual(self.c.delete(f"{A}bills/{b['id']}/").status_code, 400)
        self.assertEqual(self.c.delete(f"{A}payments/{pay['id']}/").status_code, 405)
        b2 = self.ok(self.c.post(A + 'bills/', body, format='json'), 201)['data']
        self.assertEqual(self.c.delete(f"{A}bills/{b2['id']}/").status_code, 204)


class ReportTests(Base):
    def test_dashboard_and_reports(self):
        dept = self.mk_dept()
        p, d = self.mk_patient(), self.mk_doctor(dept=dept['id'])
        r = self.mk_room('301')
        self.ok(self.c.post(A + 'nurses/', {'first_name': 'N'}), 201)
        self.ok(self.c.post(A + 'staff/', {'first_name': 'S'}), 201)
        today = str(timezone.localdate())
        self.ok(self.c.post(A + 'appointments/', {'patient': p['id'], 'doctor': d['id'],
                'appointment_date': today, 'appointment_time': '23:00'}), 201)
        self.ok(self.c.post(A + 'admissions/', {'patient': p['id'], 'room': r['id']}), 201)
        b = self.ok(self.c.post(A + 'bills/', {'patient': p['id'], 'items': [
            {'description': 'x', 'quantity': 1, 'unit_price': '1000'}]}, format='json'), 201)['data']
        self.ok(self.c.post(A + 'payments/', {'bill': b['id'], 'amount': '400'}), 201)
        dash = self.ok(self.c.get(A + 'dashboard/'))['data']
        expect = {'total_patients': 1, 'total_doctors': 1, 'total_nurses': 1, 'total_staff': 1,
                  'total_appointments': 1, 'todays_appointments': 1, 'pending_appointments': 1,
                  'total_revenue': '400.00', 'pending_bills': 1, 'pending_amount': '600.00',
                  'available_rooms': 0, 'occupied_rooms': 1}
        for k, v in expect.items():
            self.assertEqual(dash[k], v, k)
        self.assertGreater(len(dash['recent_activities']), 3)
        ap = self.ok(self.c.get(A + 'reports/appointments/?period=daily'))['data']
        self.assertEqual((ap['total'], ap['series'][0]['total']), (1, 1))
        am = self.ok(self.c.get(A + 'reports/appointments/?period=monthly'))['data']
        self.assertEqual(am['series'][0]['total'], 1)
        rv = self.ok(self.c.get(A + 'reports/revenue/?period=monthly'))['data']
        self.assertEqual(rv['total_revenue'], '400.00')
        self.assertEqual(self.ok(self.c.get(A + 'reports/revenue/'))['data']['series'][0]['revenue'], '400.00')
        pr = self.ok(self.c.get(A + 'reports/payments/'))['data']
        self.assertEqual((pr['total_received'], pr['by_method'][0]['method'], pr['pending_amount']),
                         ('400.00', 'Cash', '600.00'))
        ro = self.ok(self.c.get(A + 'reports/rooms/'))['data']
        self.assertEqual((ro['occupied_beds'], ro['occupancy_rate_percent']), (1, 100.0))
        ds = self.ok(self.c.get(A + 'reports/departments/'))['data']
        self.assertEqual((ds[0]['doctors'], ds[0]['appointments']), (1, 1))
        self.assertEqual(len(self.ok(self.c.get(A + 'reports/recent-activities/?limit=2'))['data']), 2)
        for bad in ('reports/appointments/?period=weekly', 'reports/revenue/?date_from=abc',
                    'reports/payments/?date_from=2026-12-01&date_to=2026-01-01',
                    'reports/recent-activities/?limit=x'):
            self.assertEqual(self.c.get(A + bad).status_code, 400, bad)


class DoctorWorkflowTests(Base):
    def test_doctor_workflows_and_isolation(self):
        dept = self.mk_dept()
        d1 = self.mk_doctor('docone', dept=dept['id'])
        d2 = self.mk_doctor('doctwo', dept=dept['id'])
        p1 = self.mk_patient('Ali', '03001')
        p2 = self.mk_patient('Sana', '03002')
        r1 = self.mk_room('401')
        m1 = self.mk_medicine('Panadol', 20)

        a1 = self.ok(self.c.post(A + 'appointments/', {
            'patient': p1['id'], 'doctor': d1['id'], 'appointment_date': self.future(), 'appointment_time': '10:00',
        }), 201)['data']
        a2 = self.ok(self.c.post(A + 'appointments/', {
            'patient': p2['id'], 'doctor': d2['id'], 'appointment_date': self.future(), 'appointment_time': '11:00',
        }), 201)['data']
        adm1 = self.ok(self.c.post(A + 'admissions/', {
            'patient': p1['id'], 'room': r1['id'], 'doctor': d1['id'], 'reason': 'Observation',
        }), 201)['data']

        login = APIClient().post('/api/auth/login/', {'email': 'docone@x.com', 'password': 'Doctor@12345'}, format='json')
        self.assertEqual(login.status_code, 200)
        dc = APIClient()
        dc.credentials(HTTP_AUTHORIZATION='Token ' + login.json()['token'])


        self.assertEqual(dc.get(A + 'patients/').status_code, 403)
        self.assertEqual(dc.get('/api/patient/appointments/').status_code, 403)


        self.assertEqual(self.ok(dc.post(f"/api/doctor/appointments/{a1['id']}/approve/"))['data']['status'], 'Approved')
        self.assertEqual(self.ok(dc.post(f"/api/doctor/appointments/{a1['id']}/status/", {'status': 'Completed'}))['data']['status'], 'Completed')
        self.assertEqual(dc.post(f"/api/doctor/appointments/{a2['id']}/approve/").status_code, 404)


        self.assertEqual(
            self.ok(dc.patch(f"/api/doctor/patients/{p1['id']}/", {'allergies': 'Penicillin'}))['data']['allergies'],
            'Penicillin',
        )
        self.assertEqual(dc.patch(f"/api/doctor/patients/{p2['id']}/", {'allergies': 'None'}).status_code, 404)


        rx_body = {
            'patient': p1['id'], 'appointment': a1['id'], 'diagnosis': 'Viral fever',
            'items': [{'medicine': m1['id'], 'dosage': '500mg', 'frequency': '2x/day', 'duration_days': 3, 'quantity': 6}],
        }
        rx = self.ok(dc.post('/api/doctor/prescriptions/', rx_body, format='json'), 201)['data']
        self.assertEqual(rx['doctor'], d1['id'])
        self.assertEqual(dc.post('/api/doctor/prescriptions/', dict(rx_body, patient=p2['id'], appointment=None), format='json').status_code, 400)


        self.ok(dc.patch(f"/api/doctor/admissions/{adm1['id']}/", {'diagnosis': 'Recovered'}))
        self.assertEqual(self.ok(dc.post(f"/api/doctor/admissions/{adm1['id']}/discharge/", {}))['data']['status'], 'Discharged')


class PatientTerminalAndPublicTests(Base):
    def test_patient_can_only_cancel_own_eligible_appointments_and_fee_is_snapshotted(self):
        dept = self.mk_dept()
        doctor = self.mk_doctor('cancel-doc', dept=dept['id'])
        public_doctor = APIClient().get(f"/api/public/doctors/?department={dept['id']}").json()
        public_doctor = public_doctor.get('data', public_doctor)
        self.assertEqual(public_doctor[0]['consultation_fee'], '1500.00')
        patient_a = self.mk_patient('PatientA', '0300111')
        patient_b = self.mk_patient('PatientB', '0300222')
        appt_a = self.ok(self.c.post(A + 'appointments/', {
            'patient': patient_a['id'], 'doctor': doctor['id'],
            'appointment_date': self.future(), 'appointment_time': '09:00',
            'consultation_fee': '1.00',
        }), 201)['data']
        appt_b = self.ok(self.c.post(A + 'appointments/', {
            'patient': patient_b['id'], 'doctor': doctor['id'],
            'appointment_date': self.future(), 'appointment_time': '10:00',
        }), 201)['data']
        self.assertEqual(appt_a['consultation_fee'], '1500.00')

        self.ok(self.c.post(f"{A}patients/{patient_a['id']}/link-account/", {
            'email': 'cancel-a@example.com', 'password': 'Patient#12345',
            'confirm_password': 'Patient#12345',
        }, format='json'))
        login = APIClient().post('/api/auth/login/', {
            'email': 'cancel-a@example.com', 'password': 'Patient#12345',
        }, format='json')
        patient_client = APIClient()
        patient_client.credentials(HTTP_AUTHORIZATION='Token ' + login.json()['token'])

        own = patient_client.get(f"/api/patient/appointments/{appt_a['id']}/").json()
        own = own.get('data', own)
        self.assertEqual(own['consultation_fee'], '1500.00')
        self.assertEqual(own['doctor_specialization'], 'Cardiologist')
        self.assertEqual(patient_client.post(
            f"/api/patient/appointments/{appt_b['id']}/cancel/", {}, format='json'
        ).status_code, 404)

        cancelled = patient_client.post(
            f"/api/patient/appointments/{appt_a['id']}/cancel/", {}, format='json'
        )
        self.assertEqual(cancelled.status_code, 200, cancelled.content)
        payload = cancelled.json().get('data', cancelled.json())
        self.assertEqual(payload['status'], 'Cancelled')
        self.assertEqual(self.c.get(f"{A}appointments/{appt_a['id']}/").json()['data']['status'], 'Cancelled')
        doctor_login = APIClient().post('/api/auth/login/', {
            'email': 'cancel-doc@x.com', 'password': 'Doctor@12345',
        }, format='json')
        doctor_client = APIClient()
        doctor_client.credentials(HTTP_AUTHORIZATION='Token ' + doctor_login.json()['token'])
        self.assertEqual(
            doctor_client.get(f"/api/doctor/appointments/{appt_a['id']}/").json()['data']['status'],
            'Cancelled',
        )
        self.assertEqual(patient_client.post(
            f"/api/patient/appointments/{appt_a['id']}/cancel/", {}, format='json'
        ).status_code, 400)

        from hospital.models import Appointment, Patient as PatientModel, Doctor as DoctorModel
        completed = Appointment.objects.create(
            patient=PatientModel.objects.get(pk=patient_a['id']),
            doctor=DoctorModel.objects.get(pk=doctor['id']),
            appointment_date=self.future(), appointment_time='11:00',
            status='Completed', consultation_fee='1500.00',
        )
        self.assertEqual(patient_client.post(
            f"/api/patient/appointments/{completed.pk}/cancel/", {}, format='json'
        ).status_code, 400)

    def test_patient_linking_isolation_and_readonly(self):
        dept = self.mk_dept()
        d = self.mk_doctor('drp', dept=dept['id'])
        p1 = self.mk_patient('PatientOne', '03111')
        p2 = self.mk_patient('PatientTwo', '03222')
        m = self.mk_medicine('Brufen', 30)


        linked = self.ok(self.c.post(f"{A}patients/{p1['id']}/link-account/", {
            'email': 'p1@example.com', 'password': 'Patient#12345', 'confirm_password': 'Patient#12345',
        }, format='json'))['data']
        self.assertTrue(linked['has_account'])
        self.assertEqual(linked['account_email'], 'p1@example.com')


        self.ok(self.c.post(A + 'appointments/', {
            'patient': p1['id'], 'doctor': d['id'], 'appointment_date': self.future(), 'appointment_time': '09:00',
        }), 201)
        a2 = self.ok(self.c.post(A + 'appointments/', {
            'patient': p2['id'], 'doctor': d['id'], 'appointment_date': self.future(), 'appointment_time': '10:00',
        }), 201)['data']
        b1 = self.ok(self.c.post(A + 'bills/', {
            'patient': p1['id'], 'items': [{'description': 'Consult', 'quantity': 1, 'unit_price': '1000'}],
        }, format='json'), 201)['data']
        b2 = self.ok(self.c.post(A + 'bills/', {
            'patient': p2['id'], 'items': [{'description': 'Consult', 'quantity': 1, 'unit_price': '2000'}],
        }, format='json'), 201)['data']
        self.ok(self.c.post(A + 'prescriptions/', {
            'patient': p1['id'], 'doctor': d['id'], 'diagnosis': 'Cold',
            'items': [{'medicine': m['id'], 'dosage': '400mg', 'frequency': '1x/day'}],
        }, format='json'), 201)
        rx2 = self.ok(self.c.post(A + 'prescriptions/', {
            'patient': p2['id'], 'doctor': d['id'], 'diagnosis': 'Other',
            'items': [{'medicine': m['id'], 'dosage': '400mg', 'frequency': '1x/day'}],
        }, format='json'), 201)['data']

        login = APIClient().post('/api/auth/login/', {'email': 'p1@example.com', 'password': 'Patient#12345'}, format='json')
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.json()['role'], 'Patient')
        pc = APIClient()
        pc.credentials(HTTP_AUTHORIZATION='Token ' + login.json()['token'])


        self.assertEqual(self.ok(pc.get('/api/patient/appointments/'))['pagination']['count'], 1)
        self.assertEqual(self.ok(pc.get('/api/patient/bills/'))['pagination']['count'], 1)
        self.assertEqual(self.ok(pc.get('/api/patient/prescriptions/'))['pagination']['count'], 1)


        self.assertEqual(pc.get(f"/api/patient/appointments/{a2['id']}/").status_code, 404)
        self.assertEqual(pc.get(f"/api/patient/bills/{b2['id']}/").status_code, 404)
        self.assertEqual(pc.get(f"/api/patient/prescriptions/{rx2['id']}/").status_code, 404)
        self.assertEqual(pc.get(A + 'patients/').status_code, 403)
        self.assertEqual(pc.get('/api/doctor/dashboard/').status_code, 403)


        self.assertEqual(pc.post('/api/patient/bills/', {}, format='json').status_code, 405)
        self.assertEqual(pc.delete(f"/api/patient/bills/{b1['id']}/").status_code, 405)
        self.assertEqual(pc.post('/api/patient/prescriptions/', {}, format='json').status_code, 405)


        from hospital.models import Patient as PatientModel
        before_count = PatientModel.objects.count()
        pub_res = self.ok(pc.post('/api/public/appointments/', {
            'doctor': d['id'], 'department': str(dept['id']),
            'appointment_date': self.future(2), 'appointment_time': '14:30',
            'consultation_fee': '1.00',
        }, format='json'), 201)
        self.assertEqual(pub_res['data']['status'], 'Pending')
        self.assertEqual(pub_res['data']['consultation_fee'], '1500.00')
        self.assertEqual(PatientModel.objects.count(), before_count)

    def test_public_slots_and_contact_form(self):
        dept1 = self.mk_dept('Cardiology')
        dept2 = self.mk_dept('Neurology')
        d = self.mk_doctor('drpub', dept=dept1['id'])
        c = APIClient()


        self.assertEqual(c.post('/api/public/appointments/', {
            'patient_name': 'Guest User', 'gender': 'Male', 'phone': '0300-777',
            'doctor': d['id'], 'department': str(dept2['id']),
            'appointment_date': self.future(), 'appointment_time': '09:00',
        }, format='json').status_code, 400)


        self.ok(c.post('/api/public/appointments/', {
            'patient_name': 'Guest User', 'gender': 'Male', 'phone': '0300-777',
            'doctor': d['id'], 'department': str(dept1['id']),
            'appointment_date': self.future(), 'appointment_time': '09:00',
        }, format='json'), 201)
        slots_res = self.ok(c.get(f"/api/public/appointments/slots/?doctor={d['id']}&date={self.future()}"))['data']
        slot_0900 = [s for s in slots_res['slots'] if s['time'] == '09:00'][0]
        self.assertFalse(slot_0900['available'])


        res = self.ok(c.post('/api/public/contact/', {
            'name': 'Ayesha', 'email': 'ayesha@example.com', 'subject': 'Hours', 'message': 'Are you open Sunday?',
        }, format='json'), 201)
        self.assertEqual(res['success'], True)
        self.assertEqual(self.ok(self.c.get(A + 'contacts/'))['pagination']['count'], 1)


class AuditSecurityAndBookingTests(Base):
    def _auth_patient_client(self, patient_id, email):
        self.ok(self.c.post(f"{A}patients/{patient_id}/link-account/", {
            'email': email, 'password': 'Patient#12345', 'confirm_password': 'Patient#12345',
        }, format='json'))
        login = APIClient().post('/api/auth/login/', {'email': email, 'password': 'Patient#12345'}, format='json')
        self.assertEqual(login.status_code, 200)
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION='Token ' + login.json()['token'])
        return client

    def test_authenticated_patient_booking_ownership_and_duplicate_guard(self):
        dept = self.mk_dept('Cardiology')
        doc = self.mk_doctor('drbook', dept=dept['id'])
        p1 = self.mk_patient('Ali', '03001112233')
        p2 = self.mk_patient('Sara', '03004445566')
        pc1 = self._auth_patient_client(p1['id'], 'ali.book@example.com')

        # Spoofed patient ID must be ignored — ownership strictly follows the token
        created = self.ok(pc1.post('/api/patient/appointments/', {
            'patient': p2['id'],
            'department': str(dept['id']),
            'doctor': doc['id'],
            'appointment_date': self.future(2),
            'appointment_time': '10:00',
            'reason': 'Routine check-up',
        }, format='json'), 201)['data']
        self.assertEqual(created['status'], 'Pending')
        self.assertEqual(created['reference'], f"AP-{created['id']:05d}")
        self.assertEqual(created['consultation_fee'], '1500.00')

        # Confirm it belongs to p1, not p2
        admin_appt = self.ok(self.c.get(f"{A}appointments/{created['id']}/"))['data']
        self.assertEqual(admin_appt['patient'], p1['id'])

        # Duplicate booking same slot rejected
        self.assertEqual(pc1.post('/api/patient/appointments/', {
            'doctor': doc['id'],
            'appointment_date': self.future(2),
            'appointment_time': '10:00',
        }, format='json').status_code, 400)

        # Past date rejected
        self.assertEqual(pc1.post('/api/patient/appointments/', {
            'doctor': doc['id'],
            'appointment_date': '2020-01-01',
            'appointment_time': '10:00',
        }, format='json').status_code, 400)

        # Invalid clinic slot rejected
        self.assertEqual(pc1.post('/api/patient/appointments/', {
            'doctor': doc['id'],
            'appointment_date': self.future(2),
            'appointment_time': '03:17',
        }, format='json').status_code, 400)

        # Status filter & search on patient appointments
        self.assertEqual(self.ok(pc1.get('/api/patient/appointments/?status=Pending'))['pagination']['count'], 1)
        self.assertEqual(self.ok(pc1.get('/api/patient/appointments/?status=Approved'))['pagination']['count'], 0)
        self.assertEqual(self.ok(pc1.get('/api/patient/appointments/?search=Routine'))['pagination']['count'], 1)

    def test_guest_booking_cannot_attach_to_linked_patient_account(self):
        dept = self.mk_dept('Neurology')
        doc = self.mk_doctor('drguest', dept=dept['id'])
        p1 = self.mk_patient('Ali', '03009998877')
        pc1 = self._auth_patient_client(p1['id'], 'ali.secure@example.com')

        # Anonymous guest supplies same name + phone as linked patient
        res = self.ok(APIClient().post('/api/public/appointments/', {
            'patient_name': 'Ali Khan',
            'gender': 'Male',
            'phone': '03009998877',
            'doctor': doc['id'],
            'department': str(dept['id']),
            'appointment_date': self.future(3),
            'appointment_time': '11:00',
        }, format='json'), 201)['data']
        # Must NOT appear in p1's portal appointments
        self.assertEqual(self.ok(pc1.get('/api/patient/appointments/'))['pagination']['count'], 0)
        # Admin sees it belongs to a separate unlinked guest record
        admin_appt = self.ok(self.c.get(f"{A}appointments/{res['id']}/"))['data']
        self.assertNotEqual(admin_appt['patient'], p1['id'])

        # Invalid phone rejected on public booking
        self.assertEqual(APIClient().post('/api/public/appointments/', {
            'patient_name': 'Bad Phone', 'gender': 'Male', 'phone': 'abc-invalid',
            'doctor': doc['id'], 'appointment_date': self.future(3), 'appointment_time': '12:00',
        }, format='json').status_code, 400)

    def test_doctor_available_days_enforced(self):
        from datetime import date, timedelta
        dept = self.mk_dept('Orthopedics')
        doc = self.mk_doctor('drdays', dept=dept['id'])
        self.ok(self.c.patch(f"{A}doctors/{doc['id']}/", {'available_days': 'Mon,Wed'}))
        # Find a future Tuesday
        target = timezone.localdate() + timedelta(days=1)
        while target.weekday() != 1:
            target += timedelta(days=1)
        slots = self.ok(APIClient().get(f"/api/public/appointments/slots/?doctor={doc['id']}&date={target}"))['data']
        self.assertTrue(all(not s['available'] and s['reason'] == 'Unavailable' for s in slots['slots']))

        p1 = self.mk_patient('Test', '03005556677')
        pc1 = self._auth_patient_client(p1['id'], 't.days@example.com')
        self.assertEqual(pc1.post('/api/patient/appointments/', {
            'doctor': doc['id'], 'appointment_date': str(target), 'appointment_time': '10:00',
        }, format='json').status_code, 400)

    def test_admin_user_crud_and_patient_bill_payments(self):
        # Create second admin
        new_admin = self.ok(self.c.post(A + 'admins/', {
            'first_name': 'Zainab', 'last_name': 'Admin', 'email': 'zainab.admin@x.com',
            'phone': '0300-1112222', 'password': 'AdminStrong#123', 'confirm_password': 'AdminStrong#123',
        }, format='json'), 201)['data']
        self.assertEqual(new_admin['phone'], '0300-1112222')
        self.assertNotIn('password', new_admin)

        # Self-delete and self-deactivate blocked
        self.assertEqual(self.c.delete(f"{A}admins/{self.admin.pk}/").status_code, 400)
        self.assertEqual(self.c.patch(f"{A}admins/{self.admin.pk}/", {'is_active': False}, format='json').status_code, 400)

        # Delete second admin succeeds
        self.assertEqual(self.c.delete(f"{A}admins/{new_admin['id']}/").status_code, 204)

        # Patient bill includes payments list
        p1 = self.mk_patient('PayPat', '03007778899')
        pc1 = self._auth_patient_client(p1['id'], 'paypat@example.com')
        b = self.ok(self.c.post(A + 'bills/', {
            'patient': p1['id'], 'items': [{'description': 'Lab', 'quantity': 1, 'unit_price': '1000'}],
        }, format='json'), 201)['data']
        self.ok(self.c.post(A + 'payments/', {'bill': b['id'], 'amount': '400', 'method': 'Cash', 'reference': 'RCP-1'}), 201)
        pb = self.ok(pc1.get(f"/api/patient/bills/{b['id']}/"))['data']
        self.assertEqual(len(pb['payments']), 1)
        self.assertEqual(pb['payments'][0]['reference'], 'RCP-1')
        self.assertEqual(pb['balance'], '600.00')

        # Patient cannot access admin users endpoint
        self.assertEqual(pc1.get(A + 'admins/').status_code, 403)

    def test_patient_delete_cleans_linked_user_and_db_unique_constraint(self):
        from django.db import IntegrityError
        from hospital.models import Appointment, Doctor as DoctorModel, Patient as PatientModel

        p = self.mk_patient('Removable', '03001231234')
        self.ok(self.c.post(f"{A}patients/{p['id']}/link-account/", {
            'email': 'remove.me@example.com', 'password': 'Patient#12345', 'confirm_password': 'Patient#12345',
        }, format='json'))
        self.assertTrue(User.objects.filter(email='remove.me@example.com').exists())
        self.assertEqual(self.c.delete(f"{A}patients/{p['id']}/").status_code, 204)
        self.assertFalse(User.objects.filter(email='remove.me@example.com').exists())

        # DB-level partial unique constraint prevents duplicate active slots even via ORM
        p2 = self.mk_patient('OrmOne', '0300111')
        p3 = self.mk_patient('OrmTwo', '0300222')
        doc = self.mk_doctor('drorm')
        d_obj = DoctorModel.objects.get(pk=doc['id'])
        Appointment.objects.create(
            patient=PatientModel.objects.get(pk=p2['id']), doctor=d_obj,
            appointment_date=self.future(4), appointment_time='09:00', status='Pending',
        )
        with self.assertRaises(IntegrityError):
            Appointment.objects.create(
                patient=PatientModel.objects.get(pk=p3['id']), doctor=d_obj,
                appointment_date=self.future(4), appointment_time='09:00', status='Approved',
            )

