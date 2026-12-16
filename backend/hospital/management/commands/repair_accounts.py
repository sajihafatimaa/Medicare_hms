from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand, CommandError
from rest_framework.authtoken.models import Token

from hospital.models import Department, Doctor

DEMO = [
    ('imran', 'Imran', 'Qureshi', 'Cardiologist', 'Cardiology', 'Male'),
    ('farah', 'Farah', 'Siddiqui', 'Neurologist', 'Neurology', 'Female'),
    ('bilal', 'Bilal', 'Ahmed', 'Pediatrician', 'Pediatrics', 'Male'),
    ('sana', 'Sana', 'Malik', 'Orthopedic Surgeon', 'Orthopedics', 'Female'),
]


class Command(BaseCommand):
    help = 'Fix admin/doctor login problems (roles, missing doctor profiles, passwords).'

    def add_arguments(self, parser):
        parser.add_argument('--admin')
        parser.add_argument('--admin-password')
        parser.add_argument('--doctor')
        parser.add_argument('--doctor-password')
        parser.add_argument('--seed-demo', action='store_true')
        parser.add_argument('--demo-password')

    def _set_password(self, user, password):
        user.set_password(password)
        user.is_active = True
        user.save()
        Token.objects.filter(user=user).delete()
        self.stdout.write(self.style.SUCCESS(f'Password reset + account activated: {user.username}'))

    def handle(self, *a, **o):
        group, _ = Group.objects.get_or_create(name='Doctor')

        if o['admin']:
            if not o['admin_password']:
                raise CommandError('--admin-password is required with --admin')
            user, made = User.objects.get_or_create(username=o['admin'])
            if made:
                self.stdout.write(self.style.SUCCESS(f'Admin account created: {o["admin"]}'))
            user.is_superuser = user.is_staff = True
            self._set_password(user, o['admin_password'])

        if o['doctor']:
            if not o['doctor_password']:
                raise CommandError('--doctor-password is required with --doctor')
            try:
                user = User.objects.get(username=o['doctor'])
            except User.DoesNotExist:
                raise CommandError(f'No user named {o["doctor"]}')
            self._set_password(user, o['doctor_password'])

        if o['seed_demo']:
            if not o['demo_password']:
                raise CommandError('--demo-password is required with --seed-demo')
            for username, first, last, spec, dept_name, gender in DEMO:
                dept, _ = Department.objects.get_or_create(name=dept_name)
                user, created = User.objects.get_or_create(
                    username=username, defaults={'first_name': first, 'last_name': last,
                                                 'email': f'{username}@medicare.local'})
                user.set_password(o['demo_password'])
                user.is_active = True
                user.save()
                user.groups.add(group)
                Doctor.objects.get_or_create(user=user, defaults={
                    'department': dept, 'specialization': spec, 'gender': gender,
                    'phone': '0300-0000000', 'experience_years': 5,
                    'available_days': 'Mon,Tue,Wed,Thu,Fri'})
                self.stdout.write(f'Demo doctor ready: {username} ({spec})')


        for user in User.objects.filter(groups=group):
            if not hasattr(user, 'doctor_profile'):
                Doctor.objects.create(user=user, specialization='General Physician')
                self.stdout.write(self.style.WARNING(
                    f'{user.username} was in group Doctor without a doctor profile -> profile created.'))
        for doc in Doctor.objects.select_related('user'):
            if not doc.user.groups.filter(name='Doctor').exists():
                doc.user.groups.add(group)
                self.stdout.write(self.style.WARNING(f'{doc.user.username}: added to group Doctor.'))

        self.stdout.write('\nAccounts now:')
        for u in User.objects.all().order_by('id'):
            if u.is_superuser:
                role = 'Admin'
            elif u.groups.filter(name='Doctor').exists():
                role = 'Doctor'
            elif hasattr(u, 'patient_profile'):
                role = 'Patient'
            else:
                role = 'User'
            self.stdout.write(f'  {u.username:15} {u.email:26} role={role:8} active={u.is_active}')
