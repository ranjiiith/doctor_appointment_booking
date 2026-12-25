import json
from datetime import datetime

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_http_methods

from .models import Appointment, Doctor, Patient, TIME_SLOTS
from .views import can_access_appointment, get_or_create_patient_for_user


def serialize_appointment(appt):
    return {
        "id": appt.id,
        "appointment_code": appt.appointment_code,
        "patient_id": appt.patient_id,
        "patient_name": appt.patient.full_name,
        "doctor_id": appt.doctor_id,
        "doctor_name": appt.doctor.full_name,
        "department": appt.doctor.department.name,
        "appointment_date": appt.appointment_date.isoformat(),
        "time_slot": appt.time_slot,
        "time_slot_label": appt.get_time_slot_display(),
        "visit_type": appt.visit_type,
        "status": appt.status,
        "symptoms": appt.symptoms,
        "notes": appt.notes,
        "fee": str(appt.doctor.consultation_fee),
    }


def api_slots(request):
    """Return slot availability for a doctor and date."""
    doctor_id = request.GET.get("doctor")
    date_str = request.GET.get("date")
    exclude_id = request.GET.get("exclude")

    if not doctor_id or not date_str:
        return JsonResponse({"error": "doctor and date are required"}, status=400)

    try:
        target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        doctor = get_object_or_404(Doctor, pk=int(doctor_id))
    except (ValueError, TypeError):
        return JsonResponse({"error": "Invalid doctor or date"}, status=400)

    booked_qs = Appointment.objects.filter(
        doctor=doctor, appointment_date=target_date
    ).exclude(status="Cancelled")
    if exclude_id and exclude_id.isdigit():
        booked_qs = booked_qs.exclude(pk=int(exclude_id))

    booked_slots = set(booked_qs.values_list("time_slot", flat=True))
    slots = [
        {
            "value": code,
            "label": label,
            "available": code not in booked_slots,
        }
        for code, label in TIME_SLOTS
    ]
    return JsonResponse(
        {
            "doctor": doctor.full_name,
            "department": doctor.department.name,
            "fee": str(doctor.consultation_fee),
            "room": doctor.room_number,
            "date": target_date.isoformat(),
            "slots": slots,
        }
    )


def api_doctors(request):
    """Return doctors JSON list with optional department/search filters."""
    q = request.GET.get("q", "").strip()
    dept_id = request.GET.get("department", "").strip()
    qs = Doctor.objects.select_related("department").filter(is_available=True)
    if q:
        qs = qs.filter(
            Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(specialization__icontains=q)
        )
    if dept_id.isdigit():
        qs = qs.filter(department_id=int(dept_id))
    data = [
        {
            "id": d.id,
            "name": d.full_name,
            "department": d.department.name,
            "specialization": d.specialization,
            "experience_years": d.experience_years,
            "consultation_fee": str(d.consultation_fee),
            "room_number": d.room_number,
            "available_days": d.available_days,
        }
        for d in qs
    ]
    return JsonResponse({"doctors": data})


@login_required
@require_http_methods(["GET", "POST"])
def api_appointments(request):
    if request.method == "GET":
        qs = Appointment.objects.select_related("patient", "doctor", "doctor__department")
        if not request.user.is_staff:
            patient = get_or_create_patient_for_user(request.user)
            qs = qs.filter(Q(patient=patient) | Q(created_by=request.user))
        return JsonResponse({"appointments": [serialize_appointment(a) for a in qs]})

    # POST: Create appointment
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)

    required = ["doctor_id", "appointment_date", "time_slot"]
    missing = [k for k in required if not payload.get(k)]
    if missing:
        return JsonResponse({"error": f"Missing fields: {', '.join(missing)}"}, status=400)

    try:
        doctor = Doctor.objects.get(pk=int(payload["doctor_id"]))
        appt_date = datetime.strptime(payload["appointment_date"], "%Y-%m-%d").date()
    except (Doctor.DoesNotExist, ValueError, TypeError):
        return JsonResponse({"error": "Invalid doctor_id or appointment_date"}, status=400)

    valid_slots = {code for code, _ in TIME_SLOTS}
    time_slot = payload["time_slot"]
    if time_slot not in valid_slots:
        return JsonResponse({"error": "Invalid time_slot"}, status=400)

    if request.user.is_staff and payload.get("patient_id"):
        patient = get_object_or_404(Patient, pk=int(payload["patient_id"]))
    else:
        patient = get_or_create_patient_for_user(request.user)

    clash = Appointment.objects.filter(
        doctor=doctor, appointment_date=appt_date, time_slot=time_slot
    ).exclude(status="Cancelled")
    if clash.exists():
        return JsonResponse({"error": "Selected time slot is already booked."}, status=409)

    appt = Appointment.objects.create(
        patient=patient,
        doctor=doctor,
        appointment_date=appt_date,
        time_slot=time_slot,
        visit_type=payload.get("visit_type") or "In-Person",
        symptoms=payload.get("symptoms", ""),
        notes=payload.get("notes", "") if request.user.is_staff else "",
        status="Scheduled",
        created_by=request.user,
    )
    return JsonResponse({"appointment": serialize_appointment(appt)}, status=201)


@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def api_appointment_detail(request, pk):
    appt = get_object_or_404(
        Appointment.objects.select_related("patient", "doctor", "doctor__department"),
        pk=pk,
    )
    if not can_access_appointment(request.user, appt):
        return JsonResponse({"error": "Forbidden"}, status=403)

    if request.method == "GET":
        return JsonResponse({"appointment": serialize_appointment(appt)})

    if request.method == "DELETE":
        code = appt.appointment_code
        appt.delete()
        return JsonResponse({"deleted": True, "appointment_code": code})

    # PATCH: Update status / notes / symptoms / date / slot
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)

    if "status" in payload:
        allowed_statuses = {code for code, _ in Appointment.STATUS_CHOICES}
        new_status = payload["status"]
        if new_status not in allowed_statuses:
            return JsonResponse({"error": "Invalid status"}, status=400)
        if not request.user.is_staff and new_status == "Completed":
            return JsonResponse({"error": "Only staff can mark Completed."}, status=403)
        appt.status = new_status

    if "symptoms" in payload:
        appt.symptoms = payload["symptoms"]
    if "notes" in payload and request.user.is_staff:
        appt.notes = payload["notes"]
    if "appointment_date" in payload:
        try:
            appt.appointment_date = datetime.strptime(
                payload["appointment_date"], "%Y-%m-%d"
            ).date()
        except ValueError:
            return JsonResponse({"error": "Invalid date format (YYYY-MM-DD)."}, status=400)
    if "time_slot" in payload:
        valid_slots = {code for code, _ in TIME_SLOTS}
        if payload["time_slot"] not in valid_slots:
            return JsonResponse({"error": "Invalid time_slot"}, status=400)
        appt.time_slot = payload["time_slot"]

    if appt.status != "Cancelled":
        clash = (
            Appointment.objects.filter(
                doctor=appt.doctor,
                appointment_date=appt.appointment_date,
                time_slot=appt.time_slot,
            )
            .exclude(status="Cancelled")
            .exclude(pk=appt.pk)
        )
        if clash.exists():
            return JsonResponse({"error": "Selected slot is already booked."}, status=409)

    appt.save()
    return JsonResponse({"appointment": serialize_appointment(appt)})
