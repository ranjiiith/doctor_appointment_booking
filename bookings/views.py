from datetime import date

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import AppointmentForm, DoctorForm, PatientForm, RegisterForm
from .models import Appointment, Department, Doctor, Patient


def is_staff_user(user):
    return user.is_authenticated and user.is_staff


def get_or_create_patient_for_user(user):
    patient, _ = Patient.objects.get_or_create(
        user=user,
        defaults={
            "full_name": user.get_full_name() or user.username,
            "email": user.email or f"{user.username}@medibook.hospital",
            "phone": "+91 90000 00000",
        },
    )
    return patient


def can_access_appointment(user, appointment):
    if user.is_staff:
        return True
    return appointment.patient.user_id == user.id or appointment.created_by_id == user.id


def home(request):
    departments = Department.objects.annotate(
        doctor_count=Count("doctors", filter=Q(doctors__is_available=True))
    ).order_by("name")
    featured_doctors = Doctor.objects.select_related("department").filter(
        is_available=True
    )[:4]
    stats = {
        "doctors": Doctor.objects.filter(is_available=True).count(),
        "departments": Department.objects.count(),
        "appointments": Appointment.objects.count(),
        "patients": Patient.objects.count(),
    }
    return render(
        request,
        "bookings/home.html",
        {
            "departments": departments,
            "featured_doctors": featured_doctors,
            "stats": stats,
        },
    )


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f"Welcome to MediBook, {user.first_name or user.username}! Your patient account is ready.",
            )
            return redirect("dashboard")
    else:
        form = RegisterForm()
    return render(request, "registration/register.html", {"form": form})


@login_required
def dashboard(request):
    today = date.today()
    base_qs = Appointment.objects.select_related("patient", "doctor", "doctor__department")

    if request.user.is_staff:
        appointments_qs = base_qs
    else:
        patient = get_or_create_patient_for_user(request.user)
        appointments_qs = base_qs.filter(Q(patient=patient) | Q(created_by=request.user))

    stats = {
        "total": appointments_qs.count(),
        "today": appointments_qs.filter(appointment_date=today).exclude(status="Cancelled").count(),
        "confirmed": appointments_qs.filter(status="Confirmed").count(),
        "scheduled": appointments_qs.filter(status="Scheduled").count(),
        "completed": appointments_qs.filter(status="Completed").count(),
        "doctors": Doctor.objects.filter(is_available=True).count(),
        "patients": Patient.objects.count(),
    }

    upcoming = (
        appointments_qs.filter(appointment_date__gte=today)
        .exclude(status="Cancelled")
        .order_by("appointment_date", "time_slot")[:6]
    )

    dept_breakdown = list(
        Department.objects.annotate(
            appt_count=Count("doctors__appointments")
        ).order_by("-appt_count", "name")
    )
    max_dept = max((d.appt_count for d in dept_breakdown), default=1) or 1
    for d in dept_breakdown:
        d.percent = round((d.appt_count / max_dept) * 100) if d.appt_count else 0

    return render(
        request,
        "bookings/dashboard.html",
        {
            "stats": stats,
            "upcoming": upcoming,
            "dept_breakdown": dept_breakdown,
            "today": today,
            "status_choices": Appointment.STATUS_CHOICES,
        },
    )


# ---------------------------------------------------------------------------
# DOCTORS (Public Read, Staff Create / Update / Delete)
# ---------------------------------------------------------------------------
def doctor_list(request):
    q = request.GET.get("q", "").strip()
    dept_id = request.GET.get("department", "").strip()
    avail = request.GET.get("availability", "").strip()

    doctors = Doctor.objects.select_related("department").all()
    if q:
        doctors = doctors.filter(
            Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(specialization__icontains=q)
            | Q(department__name__icontains=q)
        )
    if dept_id.isdigit():
        doctors = doctors.filter(department_id=int(dept_id))
    if avail == "available":
        doctors = doctors.filter(is_available=True)
    elif avail == "unavailable":
        doctors = doctors.filter(is_available=False)

    departments = Department.objects.all()
    return render(
        request,
        "bookings/doctor_list.html",
        {
            "doctors": doctors,
            "departments": departments,
            "q": q,
            "selected_dept": dept_id,
            "selected_avail": avail,
        },
    )


def doctor_detail(request, pk):
    doctor = get_object_or_404(Doctor.objects.select_related("department"), pk=pk)
    upcoming_count = (
        doctor.appointments.filter(appointment_date__gte=date.today())
        .exclude(status="Cancelled")
        .count()
    )
    return render(
        request,
        "bookings/doctor_detail.html",
        {"doctor": doctor, "upcoming_count": upcoming_count},
    )


@user_passes_test(is_staff_user)
def doctor_create(request):
    if request.method == "POST":
        form = DoctorForm(request.POST)
        if form.is_valid():
            doctor = form.save()
            messages.success(request, f"{doctor.full_name} has been added to the directory.")
            return redirect("doctor_detail", pk=doctor.pk)
    else:
        form = DoctorForm()
    return render(request, "bookings/doctor_form.html", {"form": form, "is_edit": False})


@user_passes_test(is_staff_user)
def doctor_update(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk)
    if request.method == "POST":
        form = DoctorForm(request.POST, instance=doctor)
        if form.is_valid():
            doctor = form.save()
            messages.success(request, f"{doctor.full_name}'s profile has been updated.")
            return redirect("doctor_detail", pk=doctor.pk)
    else:
        form = DoctorForm(instance=doctor)
    return render(
        request,
        "bookings/doctor_form.html",
        {"form": form, "doctor": doctor, "is_edit": True},
    )


@user_passes_test(is_staff_user)
def doctor_delete(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk)
    if request.method == "POST":
        name = doctor.full_name
        doctor.delete()
        messages.success(request, f"{name} was removed from the directory.")
        return redirect("doctor_list")
    return render(request, "bookings/doctor_confirm_delete.html", {"doctor": doctor})


# ---------------------------------------------------------------------------
# APPOINTMENTS CRUD
# ---------------------------------------------------------------------------
@login_required
def appointment_list(request):
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    dept_id = request.GET.get("department", "").strip()
    filter_date = request.GET.get("date", "").strip()

    appointments = Appointment.objects.select_related(
        "patient", "doctor", "doctor__department"
    )
    if not request.user.is_staff:
        patient = get_or_create_patient_for_user(request.user)
        appointments = appointments.filter(Q(patient=patient) | Q(created_by=request.user))

    if q:
        appointments = appointments.filter(
            Q(appointment_code__icontains=q)
            | Q(patient__full_name__icontains=q)
            | Q(doctor__first_name__icontains=q)
            | Q(doctor__last_name__icontains=q)
            | Q(symptoms__icontains=q)
        )
    if status:
        appointments = appointments.filter(status=status)
    if dept_id.isdigit():
        appointments = appointments.filter(doctor__department_id=int(dept_id))
    if filter_date:
        appointments = appointments.filter(appointment_date=filter_date)

    departments = Department.objects.all()
    return render(
        request,
        "bookings/appointment_list.html",
        {
            "appointments": appointments,
            "departments": departments,
            "status_choices": Appointment.STATUS_CHOICES,
            "q": q,
            "selected_status": status,
            "selected_dept": dept_id,
            "selected_date": filter_date,
        },
    )


@login_required
def appointment_detail(request, pk):
    appointment = get_object_or_404(
        Appointment.objects.select_related("patient", "doctor", "doctor__department"),
        pk=pk,
    )
    if not can_access_appointment(request.user, appointment):
        messages.error(request, "You do not have permission to view that appointment.")
        return redirect("appointment_list")
    return render(
        request,
        "bookings/appointment_detail.html",
        {"appointment": appointment, "status_choices": Appointment.STATUS_CHOICES},
    )


@login_required
def appointment_create(request):
    user_patient = None if request.user.is_staff else get_or_create_patient_for_user(request.user)
    initial = {"appointment_date": date.today()}
    preselected_doctor = request.GET.get("doctor")
    if preselected_doctor and preselected_doctor.isdigit():
        initial["doctor"] = int(preselected_doctor)

    if request.method == "POST":
        form = AppointmentForm(
            request.POST, is_staff=request.user.is_staff, user_patient=user_patient
        )
        if form.is_valid():
            appointment = form.save(commit=False)
            if not request.user.is_staff:
                appointment.patient = user_patient
                appointment.status = "Scheduled"
            appointment.created_by = request.user
            appointment.save()
            messages.success(
                request,
                f"Appointment {appointment.appointment_code} booked with {appointment.doctor.full_name}!",
            )
            return redirect("appointment_detail", pk=appointment.pk)
    else:
        form = AppointmentForm(
            initial=initial, is_staff=request.user.is_staff, user_patient=user_patient
        )

    doctors_meta = [
        {
            "id": d.id,
            "name": d.full_name,
            "department": d.department.name,
            "fee": str(d.consultation_fee),
            "room": d.room_number,
            "days": d.available_days,
        }
        for d in Doctor.objects.select_related("department").filter(is_available=True)
    ]
    return render(
        request,
        "bookings/appointment_form.html",
        {
            "form": form,
            "is_edit": False,
            "doctors_meta": doctors_meta,
            "user_patient": user_patient,
        },
    )


@login_required
def appointment_update(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    if not can_access_appointment(request.user, appointment):
        messages.error(request, "You do not have permission to edit that appointment.")
        return redirect("appointment_list")

    user_patient = None if request.user.is_staff else get_or_create_patient_for_user(request.user)
    if request.method == "POST":
        form = AppointmentForm(
            request.POST,
            instance=appointment,
            is_staff=request.user.is_staff,
            user_patient=user_patient,
        )
        if form.is_valid():
            updated = form.save()
            messages.success(
                request, f"Appointment {updated.appointment_code} updated successfully."
            )
            return redirect("appointment_detail", pk=updated.pk)
    else:
        form = AppointmentForm(
            instance=appointment,
            is_staff=request.user.is_staff,
            user_patient=user_patient,
        )

    doctors_meta = [
        {
            "id": d.id,
            "name": d.full_name,
            "department": d.department.name,
            "fee": str(d.consultation_fee),
            "room": d.room_number,
            "days": d.available_days,
        }
        for d in Doctor.objects.select_related("department").all()
    ]
    return render(
        request,
        "bookings/appointment_form.html",
        {
            "form": form,
            "appointment": appointment,
            "is_edit": True,
            "doctors_meta": doctors_meta,
            "user_patient": user_patient,
        },
    )


@login_required
def appointment_delete(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    if not can_access_appointment(request.user, appointment):
        messages.error(request, "You do not have permission to delete that appointment.")
        return redirect("appointment_list")

    if request.method == "POST":
        code = appointment.appointment_code
        appointment.delete()
        messages.success(request, f"Appointment {code} has been deleted.")
        return redirect("appointment_list")
    return render(
        request, "bookings/appointment_confirm_delete.html", {"appointment": appointment}
    )


# ---------------------------------------------------------------------------
# PATIENTS CRUD (Staff manages all; patients edit own profile)
# ---------------------------------------------------------------------------
@user_passes_test(is_staff_user)
def patient_list(request):
    q = request.GET.get("q", "").strip()
    patients = Patient.objects.annotate(appt_count=Count("appointments"))
    if q:
        patients = patients.filter(
            Q(full_name__icontains=q)
            | Q(email__icontains=q)
            | Q(phone__icontains=q)
            | Q(blood_group__icontains=q)
        )
    return render(request, "bookings/patient_list.html", {"patients": patients, "q": q})


@user_passes_test(is_staff_user)
def patient_create(request):
    if request.method == "POST":
        form = PatientForm(request.POST)
        if form.is_valid():
            patient = form.save()
            messages.success(request, f"Patient record for {patient.full_name} created.")
            return redirect("patient_list")
    else:
        form = PatientForm()
    return render(request, "bookings/patient_form.html", {"form": form, "is_edit": False})


@user_passes_test(is_staff_user)
def patient_update(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    if request.method == "POST":
        form = PatientForm(request.POST, instance=patient)
        if form.is_valid():
            patient = form.save()
            messages.success(request, f"Patient record for {patient.full_name} updated.")
            return redirect("patient_list")
    else:
        form = PatientForm(instance=patient)
    return render(
        request,
        "bookings/patient_form.html",
        {"form": form, "patient": patient, "is_edit": True},
    )


@user_passes_test(is_staff_user)
def patient_delete(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    if request.method == "POST":
        name = patient.full_name
        patient.delete()
        messages.success(request, f"Patient record for {name} deleted.")
        return redirect("patient_list")
    return render(request, "bookings/patient_confirm_delete.html", {"patient": patient})


@login_required
def patient_profile(request):
    patient = get_or_create_patient_for_user(request.user)
    if request.method == "POST":
        form = PatientForm(request.POST, instance=patient)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("patient_profile")
    else:
        form = PatientForm(instance=patient)
    return render(
        request,
        "bookings/patient_form.html",
        {"form": form, "patient": patient, "is_edit": True, "is_self_profile": True},
    )
