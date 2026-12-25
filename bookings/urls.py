from django.urls import path

from . import api_views, views

urlpatterns = [
    # Pages
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("profile/", views.patient_profile, name="patient_profile"),

    # Doctors CRUD
    path("doctors/", views.doctor_list, name="doctor_list"),
    path("doctors/new/", views.doctor_create, name="doctor_create"),
    path("doctors/<int:pk>/", views.doctor_detail, name="doctor_detail"),
    path("doctors/<int:pk>/edit/", views.doctor_update, name="doctor_update"),
    path("doctors/<int:pk>/delete/", views.doctor_delete, name="doctor_delete"),

    # Appointments CRUD
    path("appointments/", views.appointment_list, name="appointment_list"),
    path("appointments/new/", views.appointment_create, name="appointment_create"),
    path("appointments/<int:pk>/", views.appointment_detail, name="appointment_detail"),
    path("appointments/<int:pk>/edit/", views.appointment_update, name="appointment_update"),
    path("appointments/<int:pk>/delete/", views.appointment_delete, name="appointment_delete"),

    # Patients CRUD (staff)
    path("patients/", views.patient_list, name="patient_list"),
    path("patients/new/", views.patient_create, name="patient_create"),
    path("patients/<int:pk>/edit/", views.patient_update, name="patient_update"),
    path("patients/<int:pk>/delete/", views.patient_delete, name="patient_delete"),

    # JSON REST APIs for JavaScript UI
    path("api/slots/", api_views.api_slots, name="api_slots"),
    path("api/doctors/", api_views.api_doctors, name="api_doctors"),
    path("api/appointments/", api_views.api_appointments, name="api_appointments"),
    path("api/appointments/<int:pk>/", api_views.api_appointment_detail, name="api_appointment_detail"),
]
