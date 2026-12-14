from .models import Branch, Ticket
from .permissions import get_profile, is_admin


def staff(request):
    """Makes lang, profile, current branch and is_admin available in every template."""
    lang = request.session.get("lang", "am") if hasattr(request, "session") else "am"
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {"lang": lang}
    branch_id = request.session.get("branch_id")
    branch = Branch.objects.filter(id=branch_id).first() if branch_id else None
    return {
        "lang": lang,
        "profile": get_profile(user),
        "current_branch": branch,
        "is_admin": is_admin(user),
        "pending_count": Ticket.objects.filter(
            state=Ticket.State.ACTIVE, payment_status=Ticket.PaymentStatus.PENDING
        ).count(),
    }
