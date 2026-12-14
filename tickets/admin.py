from django.contrib import admin

from .models import ActivityLog, Branch, Departure, Profile, Route, Ticket


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ["name_am", "name_en"]


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ["display_name_am", "user", "role", "branch"]
    list_filter = ["role", "branch"]


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ["__str__", "price", "refund_amount", "is_active"]


@admin.register(Departure)
class DepartureAdmin(admin.ModelAdmin):
    list_display = ["label_am", "time", "is_active"]


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = [
        "id", "receipt_number", "travel_date", "departure", "route", "seat", "passenger_name", "phone",
        "payment_method", "payment_status", "state", "branch", "sold_by",
    ]
    list_filter = ["travel_date", "route", "departure", "payment_method", "payment_status", "state", "branch"]
    search_fields = ["receipt_number", "passenger_name", "phone", "transfer_reference"]
    readonly_fields = ["sold_at"]


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    """The log can be read but never changed or deleted."""

    list_display = ["created_at", "user", "branch", "action", "ticket"]
    list_filter = ["action", "branch", "user"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
