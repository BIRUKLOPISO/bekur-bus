from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from .manifests import save_manifest_file
from .models import Ticket


@receiver(post_save, sender=Ticket)
def refresh_manifest(sender, instance, **kwargs):
    """After every sale, payment confirmation or cancellation, rewrite that bus's PDF."""
    route_id, travel_date, departure_id = instance.route_id, instance.travel_date, instance.departure_id
    transaction.on_commit(lambda: save_manifest_file(route_id, travel_date, departure_id))
