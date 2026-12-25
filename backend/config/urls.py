"""
URL configuration for MediCare project.
"""
from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.http import JsonResponse
from django.views.static import serve
from rest_framework.routers import SimpleRouter

from hospital import views_doctor, views_patient, views_public


def frontend(request, path=''):
    """Serve frontend HTML/assets cleanly (in production PythonAnywhere maps static dirs)."""
    clean = (path or '').lstrip('/')
    if not clean:
        clean = 'index.html'
    else:
        candidate = (settings.FRONTEND_DIR / clean).resolve()
        try:
            candidate.relative_to(settings.FRONTEND_DIR.resolve())
            if candidate.is_dir() and (candidate / 'index.html').is_file():
                clean = clean.rstrip('/') + '/index.html'
        except ValueError:
            pass
    response = serve(request, clean, document_root=settings.FRONTEND_DIR)
    response['Cache-Control'] = 'no-store'
    return response


def health(request):
    """GET /api/health/ -> backend readiness check."""
    return JsonResponse({'status': 'ok'})


doctor_router = SimpleRouter()
doctor_router.register('appointments', views_doctor.DoctorAppointmentViewSet, basename='doctor-appointment')
doctor_router.register('patients', views_doctor.DoctorPatientViewSet, basename='doctor-patient')
doctor_router.register('admissions', views_doctor.DoctorAdmissionViewSet, basename='doctor-admission')
doctor_router.register('prescriptions', views_doctor.DoctorPrescriptionViewSet, basename='doctor-prescription')
doctor_router.register('medicines', views_doctor.DoctorMedicineViewSet, basename='doctor-medicine')

patient_router = SimpleRouter()
patient_router.register('appointments', views_patient.PatientAppointmentViewSet, basename='patient-appointment')
patient_router.register('bills', views_patient.PatientBillViewSet, basename='patient-bill')
patient_router.register('prescriptions', views_patient.PatientPrescriptionViewSet, basename='patient-prescription')

urlpatterns = [
    path('api/health/', health, name='health'),
    path('api/public/summary/', views_public.PublicSummaryView.as_view()),
    path('api/public/doctors/', views_public.PublicDoctorsView.as_view()),
    path('api/public/departments/', views_public.PublicDepartmentsView.as_view()),
    path('api/public/appointments/', views_public.PublicAppointmentView.as_view()),
    path('api/public/appointments/slots/', views_public.PublicAppointmentSlotsView.as_view()),
    path('api/public/contact/', views_public.PublicContactView.as_view()),
    path('api/doctor/dashboard/', views_doctor.DoctorDashboardView.as_view()),
    path('api/doctor/', include(doctor_router.urls)),
    path('api/patient/dashboard/', views_patient.PatientDashboardView.as_view()),
    path('api/patient/', include(patient_router.urls)),
    path('admin/', admin.site.urls),
    path('api/admin/', include('hospital.urls')),
    path('api/', include('accounts.urls')),
    re_path(r'^(?P<path>.*)$', frontend),
]
