"""Sends updated passenger lists to the staff Telegram group.

Run every 15 minutes by cron:
    python manage.py send_telegram_lists
Setup helpers:
    python manage.py send_telegram_lists --find-chat   (shows the group's chat id)
    python manage.py send_telegram_lists --test        (sends a test message)
    python manage.py send_telegram_lists --force       (sends all lists now)
"""
import hashlib
import urllib.error
from datetime import datetime, timedelta

from django.conf import settings
from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from tickets.ethiopian import format_ethiopian
from tickets.manifests import manifest_filename, manifest_pdf
from tickets.models import SEATS_PER_BUS, Departure, Route, Ticket
from tickets.telegram import get_updates, send_document, send_message


class Command(BaseCommand):
    help = "Send changed passenger lists for buses leaving in the next 24 hours to Telegram."

    def add_arguments(self, parser):
        parser.add_argument("--find-chat", action="store_true", help="List chats the bot has seen")
        parser.add_argument("--test", action="store_true", help="Send a test message")
        parser.add_argument("--force", action="store_true", help="Send every upcoming list, changed or not")

    def handle(self, *args, **options):
        token, chat_id = settings.TELEGRAM_BOT_TOKEN, settings.TELEGRAM_CHAT_ID
        if not token:
            raise CommandError("TELEGRAM_BOT_TOKEN is missing in .env")
        try:
            if options["find_chat"]:
                return self.find_chat(token)
            if not chat_id:
                raise CommandError("TELEGRAM_CHAT_ID is missing in .env")
            if options["test"]:
                send_message(token, chat_id, "በኩር ባስ — Telegram ተገናኝቷል። / Telegram is connected.")
                self.stdout.write("Test message sent.")
                return
            self.send_lists(token, chat_id, options["force"])
        except urllib.error.HTTPError as error:
            raise CommandError(f"Telegram refused: {error.code} {error.read().decode(errors='replace')}")
        except urllib.error.URLError as error:
            raise CommandError(f"Cannot reach Telegram: {error.reason}")

    def find_chat(self, token):
        seen = {}
        for update in get_updates(token):
            for key in ("message", "my_chat_member", "channel_post", "edited_message"):
                chat = (update.get(key) or {}).get("chat")
                if chat:
                    seen[chat["id"]] = chat.get("title") or chat.get("username") or chat.get("first_name")
        if not seen:
            self.stdout.write("No chats found. Add the bot to the group, send /start in the group, then try again.")
        for chat_id, title in seen.items():
            self.stdout.write(f"{chat_id}    {title}")

    def send_lists(self, token, chat_id, force):
        now = timezone.localtime()
        horizon = now + timedelta(hours=24)
        routes = list(Route.objects.filter(is_active=True))
        departures = list(Departure.objects.filter(is_active=True))
        sent = 0
        for day in (now.date(), now.date() + timedelta(days=1)):
            for route in routes:
                for departure in departures:
                    leaves = timezone.make_aware(datetime.combine(day, departure.time))
                    if not (now < leaves <= horizon):
                        continue
                    tickets = list(
                        Ticket.objects.filter(
                            route=route, travel_date=day, departure=departure, state=Ticket.State.ACTIVE
                        ).order_by("seat")
                    )
                    fingerprint = hashlib.sha256(repr([
                        (t.id, t.seat, t.passenger_name, t.phone, t.payment_status, t.receipt_number)
                        for t in tickets
                    ]).encode()).hexdigest()
                    key = f"telegram-list:{route.id}:{day}:{departure.id}"
                    previous = cache.get(key)
                    if not force and (fingerprint == previous or (previous is None and not tickets)):
                        continue
                    unpaid = sum(1 for t in tickets if t.payment_status != Ticket.PaymentStatus.PAID)
                    caption = (
                        f"{route.origin_am} → {route.destination_am}\n"
                        f"{format_ethiopian(day)} · {departure.label_am}\n"
                        f"ተሸጧል፦ {len(tickets)}/{SEATS_PER_BUS} · ያልተረጋገጠ ክፍያ፦ {unpaid}\n"
                        f"የተሻሻለው፦ {now:%H:%M}"
                    )
                    send_document(
                        token, chat_id, manifest_filename(route, day, departure),
                        manifest_pdf(route, day, departure), caption,
                    )
                    cache.set(key, fingerprint, 60 * 60 * 72)
                    sent += 1
        self.stdout.write(f"{now:%Y-%m-%d %H:%M}  sent {sent} list(s)")
