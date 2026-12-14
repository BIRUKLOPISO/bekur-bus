"""Passenger list (manifest) PDFs, kept up to date in media/manifests/."""
import logging
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from .models import Departure, Route, Ticket
from .pdf import build_manifest

log = logging.getLogger(__name__)


def manifest_pdf(route, travel_date, departure):
    tickets = Ticket.objects.filter(
        route=route, travel_date=travel_date, departure=departure, state=Ticket.State.ACTIVE
    ).select_related("branch", "sold_by")
    updated = timezone.localtime().strftime("%Y-%m-%d %H:%M")
    return build_manifest(route, travel_date, departure, list(tickets), updated)


def manifest_filename(route, travel_date, departure):
    name = f"{travel_date:%Y-%m-%d}_{departure.time:%H%M}_{route.origin_en}-{route.destination_en}.pdf"
    return name.replace(" ", "")


def save_manifest_file(route_id, travel_date, departure_id):
    """Writes the latest PDF to media/manifests/. Never breaks a sale if it fails."""
    try:
        route = Route.objects.get(id=route_id)
        departure = Departure.objects.get(id=departure_id)
        folder = Path(settings.MEDIA_ROOT) / "manifests"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / manifest_filename(route, travel_date, departure)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(manifest_pdf(route, travel_date, departure))
        tmp.replace(path)
    except Exception:
        log.exception("Could not save passenger list PDF")
