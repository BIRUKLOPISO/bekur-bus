"""Gregorian date -> Ethiopian calendar date (Amete Mihret)."""

MONTHS_AM = [
    "መስከረም", "ጥቅምት", "ኅዳር", "ታኅሣሥ", "ጥር", "የካቲት", "መጋቢት",
    "ሚያዝያ", "ግንቦት", "ሰኔ", "ሐምሌ", "ነሐሴ", "ጳጉሜ",
]
_EPOCH = 1723856  # Julian day number of the Ethiopian epoch


def to_ethiopian(d):
    """Returns (year, month, day) for a datetime.date."""
    jdn = d.toordinal() + 1721425
    r = (jdn - _EPOCH) % 1461
    n = r % 365 + 365 * (r // 1460)
    year = 4 * ((jdn - _EPOCH) // 1461) + r // 365 - r // 1460
    return year, n // 30 + 1, n % 30 + 1


MONTHS_EN = [
    "Meskerem", "Tikimt", "Hidar", "Tahsas", "Tir", "Yekatit", "Megabit",
    "Miyazya", "Ginbot", "Sene", "Hamle", "Nehase", "Pagume",
]


def format_ethiopian(d, lang="am"):
    year, month, day = to_ethiopian(d)
    if lang == "en":
        return f"{MONTHS_EN[month - 1]} {day}, {year} E.C."
    return f"{MONTHS_AM[month - 1]} {day} ፣ {year} ዓ.ም."
