from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

SEATS_PER_BUS = 51


class Branch(models.Model):
    name_am = models.CharField("Name (Amharic)", max_length=100)
    name_en = models.CharField("Name (English)", max_length=100)

    class Meta:
        verbose_name_plural = "branches"

    def __str__(self):
        return f"{self.name_am} ({self.name_en})"


class Profile(models.Model):
    """Extra information for each login: role and home branch."""

    class Role(models.TextChoices):
        ADMIN = "admin", "Administrator"
        CASHIER = "cashier", "Cashier"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    display_name_am = models.CharField("Name (Amharic)", max_length=100)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.CASHIER)
    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        help_text="Leave empty for the administrator, who works for both branches.",
    )

    def __str__(self):
        return f"{self.display_name_am} ({self.get_role_display()})"

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN


class Route(models.Model):
    origin_am = models.CharField("From (Amharic)", max_length=100)
    origin_en = models.CharField("From (English)", max_length=100)
    destination_am = models.CharField("To (Amharic)", max_length=100)
    destination_en = models.CharField("To (English)", max_length=100)
    price = models.DecimalField("Ticket price (ETB)", max_digits=10, decimal_places=2, default=1700)
    refund_amount = models.DecimalField(
        "Refund if the passenger does not travel (ETB)", max_digits=10, decimal_places=2, default=850
    )
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.origin_am} → {self.destination_am}"


class Departure(models.Model):
    time = models.TimeField(unique=True, help_text="International time, e.g. 04:30")
    label_am = models.CharField("Ethiopian time label", max_length=50, help_text="e.g. ከሌሊቱ 10:30")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["time"]

    def __str__(self):
        return f"{self.label_am} ({self.time:%H:%M})"


class Ticket(models.Model):
    """One seat on one bus. The ticket number is the id."""

    class PaymentMethod(models.TextChoices):
        CASH = "cash", "Cash"
        TRANSFER = "transfer", "Online transfer"

    class PaymentStatus(models.TextChoices):
        PAID = "paid", "Paid"
        PENDING = "pending", "Awaiting payment"

    class State(models.TextChoices):
        ACTIVE = "active", "Active"
        CANCELLED = "cancelled", "Cancelled"

    class CancelType(models.TextChoices):
        CANCEL_ONLY = "cancel_only", "Cancel only"
        REFUND = "refund", "Passenger not travelling (refund)"

    # Trip
    route = models.ForeignKey(Route, on_delete=models.PROTECT)
    travel_date = models.DateField()
    departure = models.ForeignKey(Departure, on_delete=models.PROTECT)
    seat = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(SEATS_PER_BUS)]
    )

    # Receipt number from the paper receipt book, typed by the cashier. Can never be used twice.
    receipt_number = models.CharField(max_length=30, unique=True, null=True, blank=True)

    # Passenger
    passenger_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)

    # Payment
    price = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=10, choices=PaymentMethod.choices)
    payment_status = models.CharField(max_length=10, choices=PaymentStatus.choices)
    transfer_reference = models.CharField(max_length=60, blank=True)
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="confirmed_tickets",
    )
    confirmed_at = models.DateTimeField(null=True, blank=True)

    # Sale
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT)
    sold_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sold_tickets"
    )
    sold_at = models.DateTimeField(auto_now_add=True)

    # Cancellation and refund (any of the 4 users can do it)
    state = models.CharField(max_length=10, choices=State.choices, default=State.ACTIVE)
    cancel_type = models.CharField(max_length=12, choices=CancelType.choices, blank=True)
    cancel_reason = models.TextField(blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="cancelled_tickets",
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ["-id"]
        constraints = [
            # Two branches can never sell the same seat on the same bus.
            models.UniqueConstraint(
                fields=["route", "travel_date", "departure", "seat"],
                condition=Q(state="active"),
                name="one_active_ticket_per_seat",
            ),
            # A transfer reference number can be used only once.
            models.UniqueConstraint(
                fields=["transfer_reference"],
                condition=Q(state="active") & ~Q(transfer_reference=""),
                name="transfer_reference_used_once",
            ),
            models.CheckConstraint(
                condition=Q(seat__gte=1) & Q(seat__lte=SEATS_PER_BUS),
                name="seat_between_1_and_51",
            ),
            # An online transfer must have a reference number.
            models.CheckConstraint(
                condition=Q(payment_method="cash") | ~Q(transfer_reference=""),
                name="transfer_needs_reference",
            ),
        ]

    def __str__(self):
        return f"{self.receipt_label} · {self.passenger_name} · seat {self.seat}"

    @property
    def receipt_label(self):
        """The receipt number the cashier wrote, or the system number for old tickets."""
        return self.receipt_number or f"#{self.id}"


class ActivityLog(models.Model):
    """Who did what, when. Read-only in the admin."""

    class Action(models.TextChoices):
        LOGIN = "login", "Logged in"
        SOLD = "sold", "Sold ticket"
        PAYMENT_CONFIRMED = "payment_confirmed", "Confirmed payment"
        CANCELLED = "cancelled", "Cancelled ticket"
        REFUNDED = "refunded", "Refunded ticket"
        PASSWORD_CHANGED = "password_changed", "Changed password"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, null=True, blank=True)
    action = models.CharField(max_length=20, choices=Action.choices)
    ticket = models.ForeignKey(Ticket, on_delete=models.PROTECT, null=True, blank=True)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} · {self.user} · {self.get_action_display()}"
