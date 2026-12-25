import json
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Appointment, Department, Doctor, Patient
from .seed import seed_demo_data


class HospitalAppointmentCRUDTests(TestCase):
    def setUp(self):
        seed_demo_data()
        User = get_user_model()
        self.admin = User.objects.get(username="admin")
        self.patient_user = User.objects.get(username="patient")
        self.doctor = Doctor.objects.first()
        self.patient = Patient.objects.first()

    def test_public_pages_load(self):
        for name in ("home", "doctor_list", "login", "register"):
            res = self.client.get(reverse(name))
            self.assertEqual(res.status_code, 200, f"{name} failed to render")

    def test_doctor_crud_as_staff(self):
        self.client.force_login(self.admin)
        dept = Department.objects.first()

        # Create
        res = self.client.post(
            reverse("doctor_create"),
            {
                "department": dept.id,
                "first_name": "Kiran",
                "last_name": "Bhat",
                "specialization": "General Surgeon",
                "qualification": "MBBS, MS",
                "experience_years": 9,
                "email": "kiran.bhat@medibook.hospital",
                "phone": "+91 90000 12345",
                "consultation_fee": "700.00",
                "room_number": "Room 220",
                "available_days": "Mon - Fri",
                "avatar_color": "#0f766e",
                "is_available": True,
                "bio": "Test doctor profile.",
            },
        )
        self.assertEqual(res.status_code, 302)
        doc = Doctor.objects.get(email="kiran.bhat@medibook.hospital")

        # Update
        res = self.client.post(
            reverse("doctor_update", args=[doc.pk]),
            {
                "department": dept.id,
                "first_name": "Kiran",
                "last_name": "Bhat",
                "specialization": "Senior Surgeon",
                "qualification": "MBBS, MS",
                "experience_years": 10,
                "email": "kiran.bhat@medibook.hospital",
                "phone": "+91 90000 12345",
                "consultation_fee": "750.00",
                "room_number": "Room 220",
                "available_days": "Mon - Fri",
                "avatar_color": "#0f766e",
                "is_available": True,
                "bio": "Updated bio.",
            },
        )
        self.assertEqual(res.status_code, 302)
        doc.refresh_from_db()
        self.assertEqual(doc.specialization, "Senior Surgeon")

        # Delete
        res = self.client.post(reverse("doctor_delete", args=[doc.pk]))
        self.assertEqual(res.status_code, 302)
        self.assertFalse(Doctor.objects.filter(pk=doc.pk).exists())

    def test_appointment_api_crud_and_slot_conflict(self):
        self.client.force_login(self.admin)
        target_date = (date.today() + timedelta(days=7)).isoformat()

        # Create
        res = self.client.post(
            reverse("api_appointments"),
            data=json.dumps(
                {
                    "doctor_id": self.doctor.id,
                    "patient_id": self.patient.id,
                    "appointment_date": target_date,
                    "time_slot": "10:00",
                    "visit_type": "Checkup",
                    "symptoms": "Annual checkup",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        appt_id = res.json()["appointment"]["id"]

        # Duplicate slot rejected
        res_dup = self.client.post(
            reverse("api_appointments"),
            data=json.dumps(
                {
                    "doctor_id": self.doctor.id,
                    "patient_id": self.patient.id,
                    "appointment_date": target_date,
                    "time_slot": "10:00",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(res_dup.status_code, 409)

        # Slots endpoint marks 10:00 unavailable
        res_slots = self.client.get(
            reverse("api_slots"),
            {"doctor": self.doctor.id, "date": target_date},
        )
        self.assertEqual(res_slots.status_code, 200)
        slot_10 = next(s for s in res_slots.json()["slots"] if s["value"] == "10:00")
        self.assertFalse(slot_10["available"])

        # Update (PATCH)
        res_patch = self.client.patch(
            reverse("api_appointment_detail", args=[appt_id]),
            data=json.dumps({"status": "Confirmed", "notes": "Confirmed via test"}),
            content_type="application/json",
        )
        self.assertEqual(res_patch.status_code, 200)
        self.assertEqual(res_patch.json()["appointment"]["status"], "Confirmed")

        # Delete
        res_del = self.client.delete(reverse("api_appointment_detail", args=[appt_id]))
        self.assertEqual(res_del.status_code, 200)
        self.assertFalse(Appointment.objects.filter(pk=appt_id).exists())

    def test_patient_cannot_access_staff_routes(self):
        self.client.force_login(self.patient_user)
        res = self.client.get(reverse("patient_list"))
        self.assertEqual(res.status_code, 302)
        res = self.client.get(reverse("dashboard"))
        self.assertEqual(res.status_code, 200)
