from django.core.management.base import BaseCommand

from bookings.seed import seed_demo_data


class Command(BaseCommand):
    help = "Seed initial hospital departments, doctors, patients, demo accounts, and appointments."

    def handle(self, *args, **options):
        stats = seed_demo_data()
        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: {stats['departments']} departments, "
                f"{stats['doctors']} doctors, {stats['patients']} patients, "
                f"{stats['appointments']} appointments."
            )
        )
