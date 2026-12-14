"""Who may do what. Checked on the server, never only by hiding buttons."""
from functools import wraps

from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


def get_profile(user):
    return getattr(user, "profile", None)


def is_admin(user):
    """Ato Dawit (role admin) and Michael's developer superuser."""
    if not user.is_authenticated:
        return False
    profile = get_profile(user)
    return user.is_superuser or (profile is not None and profile.is_admin)


def admin_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not is_admin(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper


def branch_required(view):
    """Sends users without a chosen branch to the branch page first."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.session.get("branch_id"):
            return redirect("choose_branch")
        return view(request, *args, **kwargs)

    return wrapper
