from datetime import date

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError

from .models import Appointment, Doctor, Patient, TIME_SLOTS


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=60, required=True)
    last_name = forms.CharField(max_length=60, required=True)
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=24, required=True)
    gender = forms.ChoiceField(choices=Patient.GENDER_CHOICES, required=True)
    blood_group = forms.ChoiceField(choices=Patient.BLOOD_GROUP_CHOICES, required=False)

    class Meta:
        model = get_user_model()
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs["class"] = "form-control"
            field.help_text = ""

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            Patient.objects.create(
                user=user,
                full_name=f"{user.first_name} {user.last_name}".strip(),
                email=user.email,
                phone=self.cleaned_data["phone"],
                gender=self.cleaned_data["gender"],
                blood_group=self.cleaned_data.get("blood_group") or "O+",
            )
        return user


class DoctorForm(forms.ModelForm):
    class Meta:
        model = Doctor
        fields = [
            "department",
            "first_name",
            "last_name",
            "specialization",
            "qualification",
            "experience_years",
            "email",
            "phone",
            "consultation_fee",
            "room_number",
            "available_days",
            "avatar_color",
            "is_available",
            "bio",
        ]
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "form-checkbox"
            else:
                field.widget.attrs["class"] = "form-control"


class PatientForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = [
            "full_name",
            "email",
            "phone",
            "date_of_birth",
            "gender",
            "blood_group",
            "emergency_contact",
            "address",
        ]
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
            "address": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs["class"] = "form-control"


class AppointmentForm(forms.ModelForm):
    appointment_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date", "min": date.today().isoformat()})
    )
    time_slot = forms.ChoiceField(choices=TIME_SLOTS)

    class Meta:
        model = Appointment
        fields = [
            "patient",
            "doctor",
            "appointment_date",
            "time_slot",
            "visit_type",
            "status",
            "symptoms",
            "notes",
        ]
        widgets = {
            "symptoms": forms.Textarea(
                attrs={"rows": 3, "placeholder": "Describe symptoms or reason for visit..."}
            ),
            "notes": forms.Textarea(
                attrs={"rows": 2, "placeholder": "Optional staff or preparation notes..."}
            ),
        }

    def __init__(self, *args, is_staff=False, user_patient=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.is_staff = is_staff
        self.user_patient = user_patient

        for name, field in self.fields.items():
            field.widget.attrs["class"] = "form-control"

        self.fields["doctor"].queryset = Doctor.objects.select_related("department").filter(
            is_available=True
        )
        # Keep existing doctor selectable when editing even if marked unavailable
        if self.instance and self.instance.pk and self.instance.doctor_id:
            self.fields["doctor"].queryset = Doctor.objects.select_related("department").all()

        if not is_staff:
            self.fields.pop("notes", None)
            if not self.instance.pk:
                self.fields.pop("status", None)
            else:
                self.fields["status"].choices = [
                    ("Scheduled", "Scheduled"),
                    ("Confirmed", "Confirmed"),
                    ("Cancelled", "Cancelled"),
                ]
            if user_patient is not None:
                self.fields.pop("patient", None)

    def clean(self):
        cleaned = super().clean()
        doctor = cleaned.get("doctor")
        appt_date = cleaned.get("appointment_date")
        time_slot = cleaned.get("time_slot")
        status = cleaned.get("status") or "Scheduled"

        if not self.is_staff and self.user_patient is None:
            raise ValidationError("No patient profile found for your account.")

        if doctor and appt_date and time_slot and status != "Cancelled":
            clash = Appointment.objects.filter(
                doctor=doctor,
                appointment_date=appt_date,
                time_slot=time_slot,
            ).exclude(status="Cancelled")
            if self.instance and self.instance.pk:
                clash = clash.exclude(pk=self.instance.pk)
            if clash.exists():
                raise ValidationError(
                    f"{doctor.full_name} is already booked on {appt_date} at {dict(TIME_SLOTS).get(time_slot, time_slot)}. Please choose another slot."
                )

        if appt_date and not self.instance.pk and appt_date < date.today():
            raise ValidationError("Appointment date cannot be in the past.")

        return cleaned
