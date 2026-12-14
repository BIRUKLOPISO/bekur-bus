from django.urls import path

from . import views

urlpatterns = [
    path("login/", views.StaffLoginView.as_view(), name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("language/", views.set_language, name="set_language"),
    path("branch/", views.choose_branch, name="choose_branch"),
    path("", views.sell, name="home"),
    path("ticket/<int:pk>/", views.ticket_detail, name="ticket_detail"),
    path("ticket/<int:pk>/pdf/", views.ticket_pdf, name="ticket_pdf"),
    path("manifest/pdf/", views.manifest_view, name="manifest_pdf"),
    path("tickets/", views.ticket_list, name="ticket_list"),
    path("ticket/<int:pk>/cancel/", views.cancel_ticket, name="cancel_ticket"),
    path("payments/", views.payments, name="payments"),
    path("payments/<int:pk>/confirm/", views.confirm_payment, name="confirm_payment"),
    path("report/", views.report, name="report"),
    path("password/", views.StaffPasswordChangeView.as_view(), name="password_change"),
    path("sync/manifests/", views.sync_manifests, name="sync_manifests"),
    path("admin-area/", views.admin_area, name="admin_area"),
]
