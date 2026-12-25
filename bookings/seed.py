from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction

from .models import Appointment, Department, Doctor, Patient


@transaction.atomic
def seed_demo_data():
    """Populate realistic hospital data idempotently."""
    User = get_user_model()

    # Demo Admin / Reception staff account
    admin_user, created_admin = User.objects.get_or_create(
        username="admin",
        defaults={
            "email": "admin@medibook.hospital",
            "first_name": "Ranjith",
            "last_name": "Admin",
            "is_staff": True,
            "is_superuser": True,
        },
    )
    if created_admin:
        admin_user.set_password("Admin@123")
        admin_user.save()

    # Demo Patient account
    patient_user, created_patient = User.objects.get_or_create(
        username="patient",
        defaults={
            "email": "arjun.kumar@example.com",
            "first_name": "Arjun",
            "last_name": "Kumar",
            "is_staff": False,
            "is_superuser": False,
        },
    )
    if created_patient:
        patient_user.set_password("Patient@123")
        patient_user.save()

    departments_spec = [
        {
            "name": "Cardiology",
            "code": "CARD",
            "floor": "3rd Floor, Block A",
            "phone_extension": "Ext. 301",
            "accent_color": "#be123c",
            "description": "Comprehensive heart care, ECG, echocardiography, and preventive cardiac consultations.",
        },
        {
            "name": "Neurology",
            "code": "NEUR",
            "floor": "4th Floor, Block B",
            "phone_extension": "Ext. 402",
            "accent_color": "#4338ca",
            "description": "Diagnosis and treatment for brain, spine, migraine, and nervous system disorders.",
        },
        {
            "name": "Pediatrics",
            "code": "PEDI",
            "floor": "2nd Floor, Block A",
            "phone_extension": "Ext. 205",
            "accent_color": "#0369a1",
            "description": "Compassionate child healthcare, immunizations, and developmental wellness clinics.",
        },
        {
            "name": "Orthopedics",
            "code": "ORTH",
            "floor": "1st Floor, Block C",
            "phone_extension": "Ext. 112",
            "accent_color": "#b45309",
            "description": "Joint care, sports injury rehabilitation, fractures, and mobility restoration.",
        },
        {
            "name": "Dermatology",
            "code": "DERM",
            "floor": "2nd Floor, Block B",
            "phone_extension": "Ext. 218",
            "accent_color": "#7e22ce",
            "description": "Medical skin consultations, allergy care, and clinical dermatology treatments.",
        },
        {
            "name": "General Medicine",
            "code": "GENM",
            "floor": "Ground Floor, Block A",
            "phone_extension": "Ext. 101",
            "accent_color": "#0f766e",
            "description": "Primary healthcare, annual checkups, fever clinics, and chronic disease management.",
        },
    ]

    departments = {}
    for spec in departments_spec:
        dept, _ = Department.objects.get_or_create(code=spec["code"], defaults=spec)
        departments[spec["code"]] = dept

    doctors_spec = [
        {
            "department": departments["CARD"],
            "first_name": "Ananya",
            "last_name": "Mehta",
            "specialization": "Interventional Cardiologist",
            "qualification": "MBBS, MD, DM (Cardiology)",
            "experience_years": 14,
            "email": "ananya.mehta@medibook.hospital",
            "phone": "+91 98401 11001",
            "consultation_fee": Decimal("900.00"),
            "room_number": "Room 304",
            "available_days": "Mon - Fri",
            "avatar_color": "#be123c",
            "bio": "Specializes in preventive cardiology, hypertension management, and non-invasive heart diagnostics.",
        },
        {
            "department": departments["CARD"],
            "first_name": "Vikram",
            "last_name": "Rao",
            "specialization": "Clinical Cardiologist",
            "qualification": "MBBS, MD (Internal Medicine)",
            "experience_years": 11,
            "email": "vikram.rao@medibook.hospital",
            "phone": "+91 98401 11002",
            "consultation_fee": Decimal("750.00"),
            "room_number": "Room 308",
            "available_days": "Tue - Sat",
            "avatar_color": "#0f766e",
            "bio": "Experienced in lipid disorders, cardiac rehabilitation, and routine heart screenings.",
        },
        {
            "department": departments["NEUR"],
            "first_name": "Priya",
            "last_name": "Nair",
            "specialization": "Neurologist & Headache Specialist",
            "qualification": "MBBS, DM (Neurology)",
            "experience_years": 12,
            "email": "priya.nair@medibook.hospital",
            "phone": "+91 98401 11003",
            "consultation_fee": Decimal("850.00"),
            "room_number": "Room 402",
            "available_days": "Mon - Sat",
            "avatar_color": "#4338ca",
            "bio": "Focused on migraine care, sleep neurology, and neuro-rehabilitation programs.",
        },
        {
            "department": departments["PEDI"],
            "first_name": "Karthik",
            "last_name": "Subramanian",
            "specialization": "Senior Pediatrician",
            "qualification": "MBBS, MD (Pediatrics)",
            "experience_years": 16,
            "email": "karthik.s@medibook.hospital",
            "phone": "+91 98401 11004",
            "consultation_fee": Decimal("600.00"),
            "room_number": "Room 204",
            "available_days": "Mon - Sat",
            "avatar_color": "#0369a1",
            "bio": "Trusted by families for newborn care, vaccination schedules, and adolescent health.",
        },
        {
            "department": departments["ORTH"],
            "first_name": "Sanjay",
            "last_name": "Deshmukh",
            "specialization": "Orthopedic & Sports Surgeon",
            "qualification": "MBBS, MS (Orthopedics)",
            "experience_years": 15,
            "email": "sanjay.d@medibook.hospital",
            "phone": "+91 98401 11005",
            "consultation_fee": Decimal("800.00"),
            "room_number": "Room 114",
            "available_days": "Mon - Fri",
            "avatar_color": "#b45309",
            "bio": "Treats knee pain, ligament injuries, posture issues, and arthritis rehabilitation.",
        },
        {
            "department": departments["DERM"],
            "first_name": "Divya",
            "last_name": "Krishnan",
            "specialization": "Clinical Dermatologist",
            "qualification": "MBBS, MD (Dermatology)",
            "experience_years": 9,
            "email": "divya.k@medibook.hospital",
            "phone": "+91 98401 11006",
            "consultation_fee": Decimal("650.00"),
            "room_number": "Room 219",
            "available_days": "Wed - Sun",
            "avatar_color": "#7e22ce",
            "bio": "Helps patients manage eczema, skin allergies, acne, and preventive dermatology.",
        },
        {
            "department": departments["GENM"],
            "first_name": "Rohan",
            "last_name": "Verma",
            "specialization": "Internal Medicine Physician",
            "qualification": "MBBS, MD (General Medicine)",
            "experience_years": 10,
            "email": "rohan.verma@medibook.hospital",
            "phone": "+91 98401 11007",
            "consultation_fee": Decimal("500.00"),
            "room_number": "Room 102",
            "available_days": "Mon - Sat",
            "avatar_color": "#0f766e",
            "bio": "Dedicated to adult wellness, diabetes management, respiratory care, and diagnostics.",
        },
        {
            "department": departments["GENM"],
            "first_name": "Meera",
            "last_name": "Iyer",
            "specialization": "Family Physician",
            "qualification": "MBBS, DNB (Family Medicine)",
            "experience_years": 8,
            "email": "meera.iyer@medibook.hospital",
            "phone": "+91 98401 11008",
            "consultation_fee": Decimal("450.00"),
            "room_number": "Room 105",
            "available_days": "Mon - Sat",
            "avatar_color": "#0369a1",
            "bio": "Provides holistic primary care, preventive health checks, and lifestyle counseling.",
        },
    ]

    doctors = []
    for spec in doctors_spec:
        doc, _ = Doctor.objects.get_or_create(email=spec["email"], defaults=spec)
        doctors.append(doc)

    patients_spec = [
        {
            "user": patient_user,
            "full_name": "Arjun Kumar",
            "email": "arjun.kumar@example.com",
            "phone": "+91 98765 43210",
            "date_of_birth": date(1996, 5, 14),
            "gender": "Male",
            "blood_group": "O+",
            "address": "42 Anna Salai, Teynampet, Chennai",
            "emergency_contact": "+91 98765 43299",
        },
        {
            "full_name": "Lakshmi Narayanan",
            "email": "lakshmi.n@example.com",
            "phone": "+91 98402 55120",
            "date_of_birth": date(1988, 11, 22),
            "gender": "Female",
            "blood_group": "A+",
            "address": "18 Besant Nagar, Adyar, Chennai",
            "emergency_contact": "+91 98402 55121",
        },
        {
            "full_name": "Deepak Sharma",
            "email": "deepak.sharma@example.com",
            "phone": "+91 99100 34211",
            "date_of_birth": date(1979, 2, 9),
            "gender": "Male",
            "blood_group": "B+",
            "address": "7 Indiranagar 2nd Stage, Bengaluru",
            "emergency_contact": "+91 99100 34299",
        },
        {
            "full_name": "Kavya Reddy",
            "email": "kavya.reddy@example.com",
            "phone": "+91 97001 88422",
            "date_of_birth": date(2001, 8, 3),
            "gender": "Female",
            "blood_group": "AB+",
            "address": "12 Jubilee Hills, Hyderabad",
            "emergency_contact": "+91 97001 88490",
        },
        {
            "full_name": "Nikhil Menon",
            "email": "nikhil.menon@example.com",
            "phone": "+91 94471 67210",
            "date_of_birth": date(1992, 1, 29),
            "gender": "Male",
            "blood_group": "O-",
            "address": "25 MG Road, Kochi",
            "emergency_contact": "+91 94471 67211",
        },
        {
            "full_name": "Sneha Patil",
            "email": "sneha.patil@example.com",
            "phone": "+91 98220 77889",
            "date_of_birth": date(1985, 7, 17),
            "gender": "Female",
            "blood_group": "B-",
            "address": "9 FC Road, Pune",
            "emergency_contact": "+91 98220 77800",
        },
    ]

    patients = []
    for spec in patients_spec:
        if "user" in spec:
            pat, _ = Patient.objects.get_or_create(user=spec["user"], defaults=spec)
        else:
            pat, _ = Patient.objects.get_or_create(email=spec["email"], defaults=spec)
        patients.append(pat)

    # Seed sample appointments only if table is empty so deletions stick
    if not Appointment.objects.exists():
        today = date.today()
        sample_appointments = [
            (patients[0], doctors[0], today, "10:00", "In-Person", "Confirmed", "Routine chest tightness follow-up and blood pressure check."),
            (patients[1], doctors[2], today, "11:30", "In-Person", "Scheduled", "Recurring evening migraine for the past two weeks."),
            (patients[2], doctors[4], today, "14:30", "Follow-Up", "Confirmed", "Post-physiotherapy right knee mobility evaluation."),
            (patients[0], doctors[6], today + timedelta(days=1), "09:30", "Checkup", "Scheduled", "Annual preventive health screening and blood work review."),
            (patients[3], doctors[5], today + timedelta(days=1), "15:00", "In-Person", "Confirmed", "Mild seasonal skin allergy consultation."),
            (patients[4], doctors[1], today + timedelta(days=2), "11:00", "Checkup", "Scheduled", "Preventive cardiac ECG evaluation."),
            (patients[5], doctors[3], today + timedelta(days=3), "10:30", "Follow-Up", "Confirmed", "Child wellness and vaccination schedule."),
            (patients[1], doctors[7], today - timedelta(days=2), "16:00", "In-Person", "Completed", "Seasonal cold and fatigue — prescribed rest and hydration."),
            (patients[2], doctors[6], today - timedelta(days=5), "09:00", "Follow-Up", "Completed", "Diabetes quarterly checkup — HbA1c improved."),
            (patients[4], doctors[4], today - timedelta(days=1), "17:00", "In-Person", "Cancelled", "Patient requested reschedule due to travel."),
        ]
        for pat, doc, appt_date, slot, vtype, status, symptoms in sample_appointments:
            Appointment.objects.create(
                patient=pat,
                doctor=doc,
                appointment_date=appt_date,
                time_slot=slot,
                visit_type=vtype,
                status=status,
                symptoms=symptoms,
                notes="Seeded sample booking record." if status == "Completed" else "",
                created_by=admin_user,
            )

    return {
        "departments": Department.objects.count(),
        "doctors": Doctor.objects.count(),
        "patients": Patient.objects.count(),
        "appointments": Appointment.objects.count(),
    }
