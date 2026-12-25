from .models import Department


def global_hospital_context(request):
    """Provide shared hospital metadata to all templates safely."""
    try:
        dept_count = Department.objects.count()
    except Exception:
        dept_count = 0
    return {
        "hospital_name": "MediBook Hospital",
        "hospital_phone": "+91 44 2810 4500",
        "dept_total_count": dept_count,
    }
