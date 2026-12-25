"""
WSGI config for hospital_project.
Automatically initializes migrations & demo data when running on Vercel with SQLite.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "hospital_project.settings")

application = get_wsgi_application()

# Auto-prepare ephemeral /tmp SQLite database on Vercel cold start
if os.environ.get("VERCEL") == "1" and not os.environ.get("DATABASE_URL"):
    try:
        from pathlib import Path
        from django.core.management import call_command

        db_path = Path("/tmp/db.sqlite3")
        if not db_path.exists() or db_path.stat().st_size == 0:
            call_command("migrate", interactive=False, verbosity=0)
            from bookings.seed import seed_demo_data

            seed_demo_data()
    except Exception as exc:
        print(f"Startup DB initialization warning: {exc}")

# Alias expected by some serverless runtimes including Vercel
app = application
