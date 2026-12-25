import uuid
from datetime import date

from django.conf import settings
from django.db import models
from django.db.models import Q


TIME_SLOTS = [
    ("09:00", "09:00 AM"),
    ("09:30", "09:30 AM"),
    ("10:00", "10:00 AM"),
    ("10:30", "10:30 AM"),
    ("11:00", "11:00 AM"),
    ("11:30", "11:30 AM"),
    ("12:00", "12:00 PM"),
    ("14:00", "02:00 PM"),
    ("14:30", "02:30 PM"),
    ("15:00", "03:00 PM"),
    ("15:30", "03:30 PM"),
    ("16:00", "04:00 PM"),
    ("16:30", "04:30 PM"),
    ("17:00", "05:00 PM"),
]


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=12, unique=True)
    description = models.TextField(blank=True)
    floor = models.CharField(max_length=40, default="1st Floor")
    phone_extension = models.CharField(max_length=20, blank=True)
    accent_color = models.CharField(max_length=20, default="#0f766e")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Doctor(models.Model):
    AVATAR_COLORS = [
        ("#0f766e", "Teal"),
        ("#0369a1", "Ocean Blue"),
        ("#4338ca", "Indigo"),
        ("#7e22ce", "Purple"),
        ("#be123c", "Rose"),
        ("#b45309", "Amber"),
    ]

    department = models.ForeignKey(
        Department, on_delete=models.CASCADE, related_name="doctors"
    )
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    specialization = models.CharField(max_length=120)
    qualification = models.CharField(max_length=120, default="MBBS, MD")
    experience_years = models.PositiveIntegerField(default=5)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=24)
    consultation_fee = models.DecimalField(max_digits=8, decimal_places=2, default=500.00)
    room_number = models.CharField(max_length=20, default="Room 101")
    available_days = models.CharField(max_length=100, default="Mon - Sat")
    bio = models.TextField(blank=True)
    is_available = models.BooleanField(default=True)
    avatar_color = models.CharField(
        max_length=20, choices=AVATAR_COLORS, default="#0f766e"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["department__name", "first_name", "last_name"]

    def __str__(self):
        return f"Dr. {self.first_name} {self.last_name}"

    @property
    def full_name(self):
        return f"Dr. {self.first_name} {self.last_name}"

    @property
    def initials(self):
        first = self.first_name[:1].upper() if self.first_name else "D"
        last = self.last_name[:1].upper() if self.last_name else "R"
        return f"{first}{last}"


class Patient(models.Model):
    GENDER_CHOICES = [
        ("Female", "Female"),
        ("Male", "Male"),
        ("Other", "Other"),
    ]
    BLOOD_GROUP_CHOICES = [
        ("A+", "A+"),
        ("A-", "A-"),
        ("B+", "B+"),
        ("B-", "B-"),
        ("AB+", "AB+"),
        ("AB-", "AB-"),
        ("O+", "O+"),
        ("O-", "O-"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="patient_profile",
    )
    full_name = models.CharField(max_length=140)
    email = models.EmailField()
    phone = models.CharField(max_length=24)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=16, choices=GENDER_CHOICES, default="Male")
    blood_group = models.CharField(
        max_length=4, choices=BLOOD_GROUP_CHOICES, blank=True, default="O+"
    )
    address = models.TextField(blank=True)
    emergency_contact = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.full_name

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        today = date.today()
        return (
            today.year
            - self.date_of_birth.year
            - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
        )

    @property
    def initials(self):
        parts = self.full_name.strip().split()
        if not parts:
            return "PT"
        if len(parts) == 1:
            return parts[0][:2].upper()
        return f"{parts[0][0]}{parts[-1][0]}".upper()


class Appointment(models.Model):
    STATUS_CHOICES = [
        ("Scheduled", "Scheduled"),
        ("Confirmed", "Confirmed"),
        ("Completed", "Completed"),
        ("Cancelled", "Cancelled"),
    ]
    VISIT_TYPE_CHOICES = [
        ("In-Person", "In-Person Consultation"),
        ("Follow-Up", "Follow-Up Visit"),
        ("Checkup", "Routine Checkup"),
        ("Emergency", "Urgent / Priority"),
    ]

    appointment_code = models.CharField(max_length=24, unique=True, editable=False)
    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name="appointments"
    )
    doctor = models.ForeignKey(
        Doctor, on_delete=models.CASCADE, related_name="appointments"
    )
    appointment_date = models.DateField()
    time_slot = models.CharField(max_length=10, choices=TIME_SLOTS)
    visit_type = models.CharField(
        max_length=20, choices=VISIT_TYPE_CHOICES, default="In-Person"
    )
    symptoms = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="Scheduled"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_appointments",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-appointment_date", "time_slot", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "appointment_date", "time_slot"],
                condition=~Q(status="Cancelled"),
                name="unique_active_doctor_slot",
            )
        ]

    def __str__(self):
        return f"{self.appointment_code} - {self.patient.full_name} with {self.doctor.full_name}"

    def save(self, *args, **kwargs):
        if not self.appointment_code:
            year = self.appointment_date.year if self.appointment_date else date.today().year
            suffix = uuid.uuid4().hex[:5].upper()
            self.appointment_code = f"MB-{year}-{suffix}"
        super().save(*args, **kwargs)

    @property
    def status_css(self):
        return self.status.lower()
