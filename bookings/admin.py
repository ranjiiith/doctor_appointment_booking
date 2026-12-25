from django.contrib import admin

from .models import Appointment, Department, Doctor, Patient


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "floor", "phone_extension")
    search_fields = ("name", "code")


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "department",
        "specialization",
        "consultation_fee",
        "room_number",
        "is_available",
    )
    list_filter = ("department", "is_available")
    search_fields = ("first_name", "last_name", "specialization", "email")


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("full_name", "email", "phone", "gender", "blood_group", "created_at")
    list_filter = ("gender", "blood_group")
    search_fields = ("full_name", "email", "phone")


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        "appointment_code",
        "patient",
        "doctor",
        "appointment_date",
        "time_slot",
        "visit_type",
        "status",
    )
    list_filter = ("status", "visit_type", "appointment_date", "doctor__department")
    search_fields = (
        "appointment_code",
        "patient__full_name",
        "doctor__first_name",
        "doctor__last_name",
    )
    ordering = ("-appointment_date", "time_slot")
