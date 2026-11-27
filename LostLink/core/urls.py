from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("signup/", views.signup, name="signup"),
    path("login/", auth_views.LoginView.as_view(template_name="core/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("reports/new/", views.report_create, name="report_create"),
    path("reports/<int:pk>/", views.report_detail, name="report_detail"),
    path("reports/<int:pk>/claim/", views.request_handover, name="request_handover"),
    path("handover/<int:handover_id>/otp/", views.request_otp, name="request_otp"),
    path("verify/<int:verification_id>/", views.verify_otp, name="verify_otp"),
    path("admin-review/", views.review_queue, name="review_queue"),
    path("admin-review/report/<int:pk>/<str:decision>/", views.approve_report, name="approve_report"),
    path("admin-review/claim/<int:pk>/<str:decision>/", views.review_claim, name="review_claim"),
    path("custody/<int:handover_id>/", views.custody_history, name="custody_history"),
]
