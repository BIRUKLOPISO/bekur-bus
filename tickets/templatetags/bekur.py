from django import template

from ..ethiopian import format_ethiopian
from ..i18n import ACTIONS, translate

register = template.Library()


@register.simple_tag(takes_context=True)
def tr(context, text):
    """{% tr "ትኬት ሽያጭ" %} -> Amharic, or English when the user switched."""
    return translate(text, context.get("lang", "am"))


@register.filter(name="tr")
def tr_filter(value, lang="am"):
    """{{ error|tr:lang }} for form errors and messages."""
    return translate(value, lang)


@register.filter
def ethdate(value, lang="am"):
    """{{ date|ethdate:lang }} -> ታኅሣሥ 1 ፣ 2019 ዓ.ም.  /  Tahsas 1, 2019 E.C."""
    return format_ethiopian(value, lang) if value else ""


@register.filter
def birr(value, lang="am"):
    """{{ 1700|birr:lang }} -> 1,700 ብር  /  1,700 ETB"""
    try:
        return f"{int(value):,} " + ("ETB" if lang == "en" else "ብር")
    except (TypeError, ValueError):
        return value


@register.filter
def routename(route, lang="am"):
    if lang == "en":
        return f"{route.origin_en} → {route.destination_en}"
    return f"{route.origin_am} → {route.destination_am}"


@register.filter
def deplabel(departure, lang="am"):
    """Ethiopian time in Amharic; international time in English."""
    if lang == "en":
        return departure.time.strftime("%H:%M")
    return departure.label_am


@register.filter
def bname(branch, lang="am"):
    if not branch:
        return ""
    return branch.name_en if lang == "en" else branch.name_am


@register.filter
def staffname(user, lang="am"):
    if not user:
        return ""
    try:
        profile = user.profile
    except Exception:
        return user.username
    if lang == "en":
        return user.first_name or user.username
    return profile.display_name_am or user.username


@register.filter
def actionlabel(action, lang="am"):
    am, en = ACTIONS.get(action, (action, action))
    return en if lang == "en" else am
