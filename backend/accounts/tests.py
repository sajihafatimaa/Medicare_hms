from unittest.mock import patch
from django.contrib.auth.models import Group, User
from django.contrib.auth.hashers import check_password
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient, APITestCase
import re
from datetime import timedelta

from django.utils import timezone

from accounts.models import PasswordResetChallenge
from hospital.models import Department, Doctor, Patient


class UnifiedEmailAuthTests(APITestCase):
    def setUp(self):
        cache.clear()
        mail.outbox.clear()
        self.client = APIClient()

        self.admin = User.objects.create_superuser('noor', 'noor@medicare.local', 'noor123')

        dept = Department.objects.create(name='Cardiology')
        self.doc_user = User.objects.create_user('imran', 'imran@medicare.local', 'Doctor#12345')
        self.doc_user.groups.add(Group.objects.get_or_create(name='Doctor')[0])
        Doctor.objects.create(user=self.doc_user, department=dept, specialization='Cardiologist')

        self.pat_user = User.objects.create_user('pat_ali', 'ali@example.com', 'Patient#12345')
        Patient.objects.create(
            user=self.pat_user, first_name='Ali', last_name='Raza', gender='Male',
            phone='0300-1112233', email='ali@example.com',
        )

    def test_role_detection_and_case_insensitive_email_login(self):

        r = self.client.post('/api/auth/login/', {'email': '  NOOR@MEDICARE.LOCAL ', 'password': 'noor123'}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['role'], 'Admin')
        self.assertEqual(r.json()['destination'], '/portal/dashboard.html')


        r = self.client.post('/api/auth/login/', {'email': 'imran@medicare.local', 'password': 'Doctor#12345'}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['role'], 'Doctor')
        self.assertEqual(r.json()['destination'], '/doctor/dashboard.html')


        r = self.client.post('/api/auth/login/', {'email': 'ali@example.com', 'password': 'Patient#12345'}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['role'], 'Patient')
        self.assertEqual(r.json()['destination'], '/patient/dashboard.html')


        self.assertEqual(
            self.client.post('/api/auth/login/', {'email': 'noor@medicare.local', 'password': 'wrong'}, format='json').status_code,
            401,
        )
        self.assertEqual(
            self.client.post('/api/auth/login/', {'email': 'nobody@medicare.local', 'password': 'noor123'}, format='json').status_code,
            401,
        )

    def test_unassigned_user_cannot_login_to_portal(self):
        User.objects.create_user('plain', 'plain@example.com', 'Strong#12345')
        r = self.client.post('/api/auth/login/', {'email': 'plain@example.com', 'password': 'Strong#12345'}, format='json')
        self.assertEqual(r.status_code, 403)

    def test_patient_self_registration_and_password_rules(self):

        weak = {
            'first_name': 'Zara', 'last_name': 'Khan', 'email': 'zara@example.com',
            'phone': '0301-9998877', 'gender': 'Female',
            'password': 'password', 'confirm_password': 'password',
        }
        self.assertEqual(self.client.post('/api/auth/register/', weak, format='json').status_code, 400)


        mismatch = dict(weak, password='Strong#12345', confirm_password='Other#12345')
        self.assertEqual(self.client.post('/api/auth/register/', mismatch, format='json').status_code, 400)


        Patient.objects.create(first_name='Existing', gender='Male', phone='0300-000', email='existing@example.com')
        hijack = dict(weak, email='existing@example.com', password='Strong#12345', confirm_password='Strong#12345')
        self.assertEqual(self.client.post('/api/auth/register/', hijack, format='json').status_code, 400)


        good = dict(weak, password='Strong#12345', confirm_password='Strong#12345')
        r = self.client.post('/api/auth/register/', good, format='json')
        self.assertEqual(r.status_code, 201)
        data = r.json()
        self.assertEqual(data['role'], 'Patient')
        self.assertEqual(data['destination'], '/patient/dashboard.html')
        self.assertEqual(Patient.objects.filter(email='zara@example.com').count(), 1)


        p_user = User.objects.get(email='zara@example.com')
        self.assertFalse(p_user.is_superuser)
        self.assertFalse(p_user.groups.filter(name='Doctor').exists())

    def test_change_password_and_logout(self):
        token = Token.objects.create(user=self.pat_user).key
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + token)
        r = self.client.post('/api/auth/change-password/', {
            'current_password': 'Patient#12345',
            'new_password': 'NewStrong#9876',
            'confirm_password': 'NewStrong#9876',
        }, format='json')
        self.assertEqual(r.status_code, 200)
        new_token = r.json()['token']
        self.assertNotEqual(new_token, token)


        self.assertEqual(
            APIClient().post('/api/auth/login/', {'email': 'ali@example.com', 'password': 'NewStrong#9876'}, format='json').status_code,
            200,
        )

        self.client.credentials(HTTP_AUTHORIZATION='Token ' + new_token)
        self.assertEqual(self.client.post('/api/auth/logout/').status_code, 200)
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)

    def request_otp(self):
        return self.client.post('/api/auth/password-reset/', {'email': 'ali@example.com'}, format='json')

    def get_otp(self):
        return re.search(r'(?<!\d)\d{6}(?!\d)', mail.outbox[-1].body).group(0)

    def test_password_reset_otp_delivery_enumeration_and_resend_cooldown(self):
        with override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'):
            before_request = timezone.now()
            existing = self.request_otp()
            unknown = self.client.post('/api/auth/password-reset/', {'email': 'nobody@example.com'}, format='json')
            self.assertEqual(existing.status_code, 200)
            self.assertEqual(existing.json(), unknown.json())
            self.assertEqual(len(mail.outbox), 1)

            challenge = PasswordResetChallenge.objects.get(user=self.pat_user)
            first_hash = challenge.otp_hash
            otp = self.get_otp()
            self.assertNotEqual(first_hash, otp)
            self.assertTrue(check_password(otp, first_hash))
            self.assertEqual(challenge.failed_attempts, 0)
            self.assertLessEqual((challenge.otp_expires_at - before_request).total_seconds(), 310)
            self.assertGreaterEqual((challenge.resend_available_at - before_request).total_seconds(), 59)

            self.assertEqual(self.request_otp().status_code, 200)
            self.assertEqual(len(mail.outbox), 1)
            self.assertEqual(PasswordResetChallenge.objects.get(user=self.pat_user).otp_hash, first_hash)

            challenge.resend_available_at = timezone.now() - timedelta(seconds=1)
            challenge.save(update_fields=['resend_available_at'])
            self.assertEqual(self.request_otp().status_code, 200)
            self.assertEqual(len(mail.outbox), 2)
            new_challenge = PasswordResetChallenge.objects.get(user=self.pat_user)
            self.assertNotEqual(new_challenge.otp_hash, first_hash)

    def test_password_reset_otp_expiry_and_five_attempt_limit(self):
        with override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'):
            self.request_otp()
            otp = self.get_otp()
            challenge = PasswordResetChallenge.objects.get(user=self.pat_user)
            challenge.otp_expires_at = timezone.now() - timedelta(seconds=1)
            challenge.resend_available_at = timezone.now() - timedelta(seconds=1)
            challenge.save(update_fields=['otp_expires_at', 'resend_available_at'])
            expired = self.client.post('/api/auth/password-reset/verify/', {
                'email': 'ali@example.com', 'otp': otp,
            }, format='json')
            self.assertEqual(expired.status_code, 400)
            self.assertEqual(PasswordResetChallenge.objects.get(user=self.pat_user).otp_hash, '')

            self.request_otp()
            fresh_otp = self.get_otp()
            for attempt in range(5):
                invalid = self.client.post('/api/auth/password-reset/verify/', {
                    'email': 'ali@example.com', 'otp': f'{(int(fresh_otp) + attempt + 1) % 1_000_000:06d}',
                }, format='json')
                self.assertEqual(invalid.status_code, 400)
            challenge = PasswordResetChallenge.objects.get(user=self.pat_user)
            self.assertEqual(challenge.failed_attempts, 5)
            self.assertEqual(challenge.otp_hash, '')
            self.assertEqual(self.client.post('/api/auth/password-reset/verify/', {
                'email': 'ali@example.com', 'otp': fresh_otp,
            }, format='json').status_code, 400)

    def test_password_reset_uses_single_use_grant_and_updates_login(self):
        with override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'):
            self.request_otp()
            verified = self.client.post('/api/auth/password-reset/verify/', {
                'email': 'ali@example.com', 'otp': self.get_otp(),
            }, format='json')
            self.assertEqual(verified.status_code, 200, verified.content)
            reset_token = verified.json()['reset_token']
            challenge = PasswordResetChallenge.objects.get(user=self.pat_user)
            self.assertEqual(challenge.otp_hash, '')
            self.assertNotEqual(challenge.reset_token_hash, reset_token)

            body = {'reset_token': reset_token, 'new_password': 'NewReset#4567',
                    'confirm_password': 'NewReset#4567'}
            self.assertEqual(self.client.post('/api/auth/password-reset/verify/', {
                'email': 'ali@example.com', 'otp': self.get_otp(),
            }, format='json').status_code, 400)
            challenge.reset_token_expires_at = timezone.now() - timedelta(seconds=1)
            challenge.save(update_fields=['reset_token_expires_at'])
            self.assertEqual(self.client.post('/api/auth/password-reset/confirm/', body, format='json').status_code, 400)
            challenge.reset_token_expires_at = timezone.now() + timedelta(minutes=10)
            challenge.save(update_fields=['reset_token_expires_at'])
            reset = self.client.post('/api/auth/password-reset/confirm/', body, format='json')
            self.assertEqual(reset.status_code, 200, reset.content)
            self.assertFalse(PasswordResetChallenge.objects.filter(user=self.pat_user).exists())
            self.assertEqual(Token.objects.filter(user=self.pat_user).count(), 0)
            self.assertEqual(self.client.post('/api/auth/password-reset/confirm/', body, format='json').status_code, 400)
            self.assertEqual(self.client.post('/api/auth/login/', {
                'email': 'ali@example.com', 'password': 'Patient#12345',
            }, format='json').status_code, 401)
            self.assertEqual(self.client.post('/api/auth/login/', {
                'email': 'ali@example.com', 'password': 'NewReset#4567',
            }, format='json').status_code, 200)

    def test_password_reset_mail_failure_clears_cooldown_and_returns_503(self):
        with patch('accounts.views.send_mail', side_effect=OSError('SMTP down')):
            response = self.request_otp()
        self.assertEqual(response.status_code, 503)
        challenge = PasswordResetChallenge.objects.get(user=self.pat_user)
        self.assertEqual(challenge.otp_hash, '')
        self.assertIsNone(challenge.otp_expires_at)
        self.assertIsNone(challenge.resend_available_at)
