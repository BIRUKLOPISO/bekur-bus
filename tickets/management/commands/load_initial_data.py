"""Creates the branches, routes, departures and the 4 staff accounts.

Run once:  python manage.py load_initial_data
Safe to run again: it skips anything that already exists.
New accounts get a random password, printed once in the terminal.
"""
import secrets
from datetime import time

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from tickets.models import Branch, Departure, Profile, Route


class Command(BaseCommand):
    help = "Load branches, routes, departures and staff accounts for Bekur Bus."

    @transaction.atomic
    def handle(self, *args, **options):
        center, _ = Branch.objects.get_or_create(name_en="Center branch", defaults={"name_am": "ማዕከል ቅርንጫፍ"})
        station, _ = Branch.objects.get_or_create(name_en="Station branch", defaults={"name_am": "መናኸሪያ ቅርንጫፍ"})

        for o_am, o_en, d_am, d_en in [
            ("ሆሳእና", "Hosanna", "አዲስ አበባ", "Addis Ababa"),
            ("አዲስ አበባ", "Addis Ababa", "ሆሳእና", "Hosanna"),
        ]:
            Route.objects.get_or_create(
                origin_en=o_en, destination_en=d_en,
                defaults={"origin_am": o_am, "destination_am": d_am, "price": 1700, "refund_amount": 850},
            )

        Departure.objects.get_or_create(time=time(4, 30), defaults={"label_am": "ከሌሊቱ 10:30"})
        Departure.objects.get_or_create(time=time(10, 0), defaults={"label_am": "ከጠዋቱ 4:00"})

        User = get_user_model()
        staff = [
            ("dawit", "Dawit", "አቶ ዳዊት", Profile.Role.ADMIN, None),
            ("selam", "Selam", "ሰላም", Profile.Role.CASHIER, center),
            ("hana", "Hana", "ሐና", Profile.Role.CASHIER, center),
            ("meron", "Meron", "ሜሮን", Profile.Role.CASHIER, station),
        ]
        new_passwords = []
        for username, first_name, name_am, role, branch in staff:
            user, created = User.objects.get_or_create(username=username, defaults={"first_name": first_name})
            if created:
                password = secrets.token_urlsafe(9)
                user.set_password(password)
                user.save()
                new_passwords.append((username, password))
            Profile.objects.get_or_create(
                user=user, defaults={"display_name_am": name_am, "role": role, "branch": branch}
            )

        self.stdout.write(self.style.SUCCESS("Branches, routes, departures and staff are ready."))
        if new_passwords:
            self.stdout.write("New staff passwords (write them down now, they are not shown again):")
            for username, password in new_passwords:
                self.stdout.write(f"  {username:<10} {password}")