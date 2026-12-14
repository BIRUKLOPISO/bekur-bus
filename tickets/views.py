import re
import hmac
import io
import zipfile
from datetime import datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, logout
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import CancelForm, SaleForm
from .i18n import bi
from .manifests import manifest_filename, manifest_pdf
from .pdf import build_ticket
from .models import ActivityLog, Branch, Departure, Route, Ticket
from .permissions import admin_required, branch_required, get_profile

MAX_FAILED_LOGINS = 5
LOCK_SECONDS = 15 * 60


def _search_filter(q):
    """Matches the receipt number, system number (#123), name, phone or transfer reference."""
    filters = (
        Q(receipt_number__iexact=q) | Q(passenger_name__icontains=q)
        | Q(phone__icontains=q) | Q(transfer_reference__icontains=q)
    )
    m = re.fullmatch(r"#(\d{1,9})", q.strip())
    if m:
        filters |= Q(id=int(m.group(1)))
    return filters


# ---------- Login (Phase 2) ----------

def _fail_key(username):
    return "login-fails:" + (username or "").strip().lower()


class StaffLoginView(LoginView):
    """Login with a lock: 5 wrong passwords block that user for 15 minutes."""

    template_name = "registration/login.html"
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        if cache.get(_fail_key(request.POST.get("username")), 0) >= MAX_FAILED_LOGINS:
            return self.render_to_response(self.get_context_data(form=self.get_form(), locked=True))
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        key = _fail_key(self.request.POST.get("username"))
        cache.set(key, cache.get(key, 0) + 1, LOCK_SECONDS)
        return super().form_invalid(form)

    def form_valid(self, form):
        cache.delete(_fail_key(form.get_user().username))
        response = super().form_valid(form)  # logs the user in
        user = form.get_user()
        profile = get_profile(user)
        branch = profile.branch if profile else None
        if branch:
            self.request.session["branch_id"] = branch.id
        ActivityLog.objects.create(user=user, branch=branch, action=ActivityLog.Action.LOGIN)
        if not branch:
            return redirect("choose_branch")
        return response


class StaffPasswordChangeView(PasswordChangeView):
    """Each user changes their own password. Only the fact is logged, never the password."""

    template_name = "registration/password_change.html"
    success_url = reverse_lazy("home")

    def form_valid(self, form):
        response = super().form_valid(form)  # keeps the user logged in
        ActivityLog.objects.create(
            user=self.request.user,
            branch_id=self.request.session.get("branch_id"),
            action=ActivityLog.Action.PASSWORD_CHANGED,
        )
        messages.success(self.request, bi("የይለፍ ቃልዎ ተቀይሯል።", "Your password has been changed."))
        return response


@login_not_required
@require_POST
def set_language(request):
    """The አማርኛ / English button in the header."""
    request.session["lang"] = "en" if request.POST.get("lang") == "en" else "am"
    next_url = request.POST.get("next", "")
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect("home")


@require_POST
def logout_view(request):
    lang = request.session.get("lang", "am")
    logout(request)
    request.session["lang"] = lang
    return redirect("login")


def choose_branch(request):
    """Only users without a fixed branch (the administrator) choose one."""
    profile = get_profile(request.user)
    if profile and profile.branch:
        request.session["branch_id"] = profile.branch_id
        return redirect("home")
    branches = Branch.objects.all()
    if request.method == "POST":
        branch = branches.filter(id=request.POST.get("branch")).first()
        if branch:
            request.session["branch_id"] = branch.id
            return redirect("home")
    return render(request, "tickets/choose_branch.html", {"branches": branches})


# ---------- Daily report and prices (Phase 8) ----------

def _day_totals(sold, confirmed, refunds, sale_ok, log_ok):
    """Money for one day. Each amount belongs to whoever did the action."""
    sales = [t for t in sold if sale_ok(t)]
    cash = sum((t.price for t in sales if t.payment_method == Ticket.PaymentMethod.CASH), Decimal(0))
    transfer = sum((l.ticket.price for l in confirmed if log_ok(l)), Decimal(0))
    refund = sum((l.ticket.refund_amount for l in refunds if log_ok(l)), Decimal(0))
    return {"count": len(sales), "cash": cash, "transfer": transfer, "refund": refund,
            "net": cash + transfer - refund}


def _report_day(request):
    today = timezone.localdate()
    try:
        return parse_date(request.GET.get("date", "")) or today
    except ValueError:
        return today


def _day_range(day):
    start = timezone.make_aware(datetime.combine(day, time.min))
    return start, start + timedelta(days=1)


@branch_required
def report(request):
    """Money report for one day. Open to all 4 users so they can cross-check."""
    day = _report_day(request)
    start, end = _day_range(day)
    sold = list(
        Ticket.objects.filter(sold_at__gte=start, sold_at__lt=end).select_related("branch", "sold_by")
    )
    logs = list(
        ActivityLog.objects.filter(
            created_at__gte=start, created_at__lt=end,
            action__in=[ActivityLog.Action.PAYMENT_CONFIRMED, ActivityLog.Action.REFUNDED],
        ).select_related("ticket")
    )
    confirmed = [l for l in logs if l.action == ActivityLog.Action.PAYMENT_CONFIRMED and l.ticket]
    refunds = [l for l in logs if l.action == ActivityLog.Action.REFUNDED and l.ticket]
    pending = [t for t in sold if t.state == Ticket.State.ACTIVE and t.payment_status == Ticket.PaymentStatus.PENDING]

    overall = _day_totals(sold, confirmed, refunds, lambda t: True, lambda l: True)
    by_branch = [
        {"branch": b, **_day_totals(sold, confirmed, refunds,
                                    lambda t, b=b: t.branch_id == b.id, lambda l, b=b: l.branch_id == b.id)}
        for b in Branch.objects.all()
    ]
    User = get_user_model()
    staff_ids = {t.sold_by_id for t in sold} | {l.user_id for l in logs}
    staff = User.objects.filter(Q(profile__isnull=False) | Q(id__in=staff_ids)).distinct().order_by("id")
    by_staff = [
        {"user": u, **_day_totals(sold, confirmed, refunds,
                                  lambda t, u=u: t.sold_by_id == u.id, lambda l, u=u: l.user_id == u.id)}
        for u in staff
    ]
    return render(request, "tickets/report.html", {
        "day": day,
        "overall": overall,
        "pending_count_day": len(pending),
        "pending_amount_day": sum((t.price for t in pending), Decimal(0)),
        "by_branch": by_branch,
        "by_staff": by_staff,
    })


@admin_required
def admin_area(request):
    """Administrator only: activity log and prices."""
    day = _report_day(request)
    if request.method == "POST":
        for route in Route.objects.all():
            try:
                price = Decimal(request.POST.get(f"price_{route.id}", ""))
                refund = Decimal(request.POST.get(f"refund_{route.id}", ""))
            except InvalidOperation:
                continue
            if price >= 0 and 0 <= refund <= price:
                route.price, route.refund_amount = price, refund
                route.save(update_fields=["price", "refund_amount"])
        messages.success(request, bi("ዋጋዎቹ ተቀምጠዋል።", "Prices saved."))
        return redirect(reverse("admin_area") + "?" + urlencode({"date": day.isoformat()}))

    start, end = _day_range(day)
    logs = (
        ActivityLog.objects.filter(created_at__gte=start, created_at__lt=end)
        .select_related("user", "branch", "ticket")
        .order_by("-created_at")[:300]
    )
    return render(request, "tickets/admin_area.html", {"day": day, "logs": logs, "routes": Route.objects.all()})


# ---------- Selling (Phase 3) ----------

def _departed(travel_date, departure):
    """True when this bus has already left: sales are closed."""
    now = timezone.localtime()
    return travel_date < now.date() or (travel_date == now.date() and now.time() >= departure.time)


def _seat_rows(taken):
    """51-seat plan: 11 rows of 2+2, then 45-46 beside the door, then a back row of 5."""

    def cell(n):
        t = taken.get(n)
        return {"kind": "seat", "n": n, "status": t.payment_status if t else "free"}

    aisle = {"kind": "aisle"}
    rows = []
    for r in range(11):
        b = r * 4
        rows.append([cell(b + 1), cell(b + 2), aisle, cell(b + 3), cell(b + 4)])
    rows.append([cell(45), cell(46), aisle, {"kind": "door"}])
    back = [cell(n) for n in range(47, 52)]
    return rows, back


def _trip_tickets(route, travel_date, departure):
    tickets = Ticket.objects.filter(
        route=route, travel_date=travel_date, departure=departure, state=Ticket.State.ACTIVE
    )
    return {t.seat: t for t in tickets}


@branch_required
def sell(request):
    routes = list(Route.objects.filter(is_active=True))
    departures = list(Departure.objects.filter(is_active=True))
    if not routes or not departures:
        return render(request, "tickets/sell.html", {"setup_missing": True})

    today = timezone.localdate()
    try:
        travel_date = parse_date(request.GET.get("date", "")) or today
    except ValueError:
        travel_date = today
    if travel_date < today:
        travel_date = today

    route = next((r for r in routes if str(r.id) == request.GET.get("route")), routes[0])
    departure = next((d for d in departures if str(d.id) == request.GET.get("departure")), None)
    if departure is None:
        departure = next((d for d in departures if not _departed(travel_date, d)), departures[0])
    departed = _departed(travel_date, departure)

    taken = _trip_tickets(route, travel_date, departure)
    form = SaleForm(request.POST or None)

    if request.method == "POST" and not departed and form.is_valid():
        data = form.cleaned_data
        branch = Branch.objects.get(id=request.session["branch_id"])
        is_cash = data["payment_method"] == Ticket.PaymentMethod.CASH
        try:
            with transaction.atomic():
                ticket = Ticket.objects.create(
                    receipt_number=data["receipt_number"],
                    route=route,
                    travel_date=travel_date,
                    departure=departure,
                    seat=data["seat"],
                    passenger_name=data["passenger_name"],
                    phone=data["phone"],
                    price=route.price,
                    payment_method=data["payment_method"],
                    payment_status=Ticket.PaymentStatus.PAID if is_cash else Ticket.PaymentStatus.PENDING,
                    transfer_reference=data["transfer_reference"],
                    branch=branch,
                    sold_by=request.user,
                )
                ActivityLog.objects.create(
                    user=request.user, branch=branch, action=ActivityLog.Action.SOLD, ticket=ticket
                )
        except IntegrityError:
            # Another branch took this seat (or reference) a moment ago.
            form.add_error(None, bi(
                "ይህ ወንበር፣ የደረሰኝ ቁጥር ወይም የዝውውር ቁጥር አሁን በሌላ ሰው ተይዟል። እንደገና ይሞክሩ።",
                "This seat, receipt number or transfer reference was just taken by someone else. Try again.",
            ))
            taken = _trip_tickets(route, travel_date, departure)
        else:
            return redirect("ticket_detail", pk=ticket.pk)

    def link(**changes):
        params = {"date": travel_date.isoformat(), "route": route.id, "departure": departure.id}
        params.update(changes)
        return "?" + urlencode(params)

    try:
        selected_seat = int(form["seat"].value()) if form.is_bound else None
    except (TypeError, ValueError):
        selected_seat = None

    rows, back = _seat_rows(taken)
    context = {
        "form": form,
        "today": today,
        "travel_date": travel_date,
        "route": route,
        "departure": departure,
        "departed": departed,
        "route_links": [{"obj": r, "url": link(route=r.id), "on": r.id == route.id} for r in routes],
        "departure_links": [
            {"obj": d, "url": link(departure=d.id), "on": d.id == departure.id, "gone": _departed(travel_date, d)}
            for d in departures
        ],
        "rows": rows,
        "back": back,
        "free_count": 51 - len(taken),
        "selected_seat": selected_seat,
        "payment_method": form["payment_method"].value() or Ticket.PaymentMethod.CASH,
        "manifest_url": reverse("manifest_pdf") + link(),
    }
    return render(request, "tickets/sell.html", context)


def ticket_detail(request, pk):
    ticket = get_object_or_404(
        Ticket.objects.select_related("route", "departure", "branch", "sold_by", "cancelled_by"), pk=pk
    )
    back_url = reverse("home") + "?" + urlencode(
        {"date": ticket.travel_date.isoformat(), "route": ticket.route_id, "departure": ticket.departure_id}
    )
    can_cancel = ticket.state == Ticket.State.ACTIVE and not _departed(ticket.travel_date, ticket.departure)
    return render(
        request, "tickets/ticket_detail.html", {"t": ticket, "back_url": back_url, "can_cancel": can_cancel}
    )


# ---------- Payment confirmation (Phase 4) ----------

@branch_required
def payments(request):
    """Online transfers that are still waiting for the money to arrive."""
    q = request.GET.get("q", "").strip()
    pending = (
        Ticket.objects.filter(state=Ticket.State.ACTIVE, payment_status=Ticket.PaymentStatus.PENDING)
        .select_related("route", "departure", "branch", "sold_by")
        .order_by("travel_date", "departure__time", "id")
    )
    if q:
        pending = pending.filter(_search_filter(q))
    return render(request, "tickets/payments.html", {"tickets": pending, "q": q})


@require_POST
@branch_required
def confirm_payment(request, pk):
    """Any of the 4 users marks a transfer as received. Recorded with name and time."""
    branch = Branch.objects.get(id=request.session["branch_id"])
    with transaction.atomic():
        ticket = get_object_or_404(Ticket.objects.select_for_update(), pk=pk)
        if ticket.state == Ticket.State.ACTIVE and ticket.payment_status == Ticket.PaymentStatus.PENDING:
            ticket.payment_status = Ticket.PaymentStatus.PAID
            ticket.confirmed_by = request.user
            ticket.confirmed_at = timezone.now()
            ticket.save(update_fields=["payment_status", "confirmed_by", "confirmed_at"])
            ActivityLog.objects.create(
                user=request.user, branch=branch, action=ActivityLog.Action.PAYMENT_CONFIRMED,
                ticket=ticket, details=ticket.transfer_reference,
            )
            messages.success(request, bi(f"{ticket.receipt_label} — ክፍያው ተረጋግጧል።", f"{ticket.receipt_label} — payment confirmed."))
        else:
            messages.info(request, bi(f"{ticket.receipt_label} — ቀደም ብሎ ተረጋግጧል ወይም ተሰርዟል።", f"{ticket.receipt_label} — already confirmed or cancelled."))
    next_url = request.POST.get("next", "")
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect("payments")


# ---------- Tickets list, cancellation and refund (Phase 5) ----------

@branch_required
def ticket_list(request):
    q = request.GET.get("q", "").strip()
    try:
        day = parse_date(request.GET.get("date", ""))
    except ValueError:
        day = None
    tickets = Ticket.objects.select_related("route", "departure", "branch", "sold_by")
    if q:
        tickets = tickets.filter(_search_filter(q))
    if day:
        tickets = tickets.filter(travel_date=day)
    return render(
        request, "tickets/ticket_list.html", {"tickets": tickets[:200], "q": q, "day": day}
    )


@branch_required
def cancel_ticket(request, pk):
    """Any of the 4 users can cancel, with or without the 850 ETB refund. Logged."""
    ticket = get_object_or_404(Ticket.objects.select_related("route", "departure"), pk=pk)
    if ticket.state != Ticket.State.ACTIVE:
        messages.info(request, bi(f"{ticket.receipt_label} ቀደም ብሎ ተሰርዟል።", f"{ticket.receipt_label} is already cancelled."))
        return redirect("ticket_detail", pk=pk)
    if _departed(ticket.travel_date, ticket.departure):
        messages.info(request, bi("አውቶቡሱ ተነስቷል፤ ትኬቱን መሰረዝ አይቻልም።", "The bus has left; this ticket can no longer be cancelled."))
        return redirect("ticket_detail", pk=pk)

    can_refund = ticket.payment_status == Ticket.PaymentStatus.PAID
    form = CancelForm(request.POST or None, can_refund=can_refund)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        branch = Branch.objects.get(id=request.session["branch_id"])
        refund = data["cancel_type"] == Ticket.CancelType.REFUND
        with transaction.atomic():
            t = Ticket.objects.select_for_update().select_related("route").get(pk=pk)
            if t.state == Ticket.State.ACTIVE:
                t.state = Ticket.State.CANCELLED
                t.cancel_type = data["cancel_type"]
                t.cancel_reason = data["reason"]
                t.cancelled_by = request.user
                t.cancelled_at = timezone.now()
                t.refund_amount = t.route.refund_amount if refund else 0
                t.save()
                ActivityLog.objects.create(
                    user=request.user, branch=branch, ticket=t, details=data["reason"],
                    action=ActivityLog.Action.REFUNDED if refund else ActivityLog.Action.CANCELLED,
                )
                am = f"{t.receipt_label} ተሰርዟል። ወንበር {t.seat} ለሽያጭ ተመልሷል።"
                en = f"{t.receipt_label} cancelled. Seat {t.seat} is back on sale."
                if refund:
                    am += f" ለተሳፋሪው {int(t.refund_amount):,} ብር ይመልሱ።"
                    en += f" Give {int(t.refund_amount):,} ETB back to the passenger."
                messages.success(request, bi(am, en))
        return redirect("ticket_detail", pk=pk)

    return render(
        request, "tickets/cancel_ticket.html",
        {"t": ticket, "form": form, "can_refund": can_refund, "refund_amount": ticket.route.refund_amount},
    )


# ---------- PDFs (Phase 6) ----------

def _pdf_response(content, filename):
    response = HttpResponse(content, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="{filename}"'
    return response


@branch_required
def ticket_pdf(request, pk):
    ticket = get_object_or_404(
        Ticket.objects.select_related("route", "departure", "branch", "sold_by"), pk=pk
    )
    return _pdf_response(build_ticket(ticket), f"ticket-{ticket.id}.pdf")


@branch_required
def manifest_view(request):
    """Passenger list of one bus, always built from the latest data."""
    try:
        travel_date = parse_date(request.GET.get("date", ""))
    except ValueError:
        travel_date = None
    route = Route.objects.filter(id=request.GET.get("route") or 0).first()
    departure = Departure.objects.filter(id=request.GET.get("departure") or 0).first()
    if not (travel_date and route and departure):
        raise Http404("Missing date, route or departure")
    return _pdf_response(
        manifest_pdf(route, travel_date, departure), manifest_filename(route, travel_date, departure)
    )


# ---------- Branch backup (Phase 9) ----------

@login_not_required
def sync_manifests(request):
    """Zip of passenger lists for today and the next 2 days, for the branch PCs.

    No login: protected by the secret SYNC_TOKEN sent by the branch script.
    """
    token = settings.SYNC_TOKEN
    given = request.headers.get("X-Sync-Token", "")
    if not token or not hmac.compare_digest(given, token):
        raise Http404
    today = timezone.localdate()
    routes = list(Route.objects.filter(is_active=True))
    departures = list(Departure.objects.filter(is_active=True))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        for offset in range(3):
            day = today + timedelta(days=offset)
            for route in routes:
                for departure in departures:
                    archive.writestr(
                        manifest_filename(route, day, departure), manifest_pdf(route, day, departure)
                    )
    response = HttpResponse(buf.getvalue(), content_type="application/zip")
    response["Content-Disposition"] = 'attachment; filename="passenger-lists.zip"'
    return response
