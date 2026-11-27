from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from .models import Report

class BasicFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="demo", password="StrongPass123!")
    def test_home_loads(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
    def test_login_required_for_dashboard(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
    def test_report_not_public_until_approved(self):
        report = Report.objects.create(
            reporter=self.user, report_type=Report.LOST, title="Wallet",
            category="Accessories", description="Brown leather wallet",
            location="Campus library", event_date="2026-11-20",
            contact_email="demo@example.com"
        )
        response = self.client.get(reverse("report_detail", args=[report.pk]))
        self.assertEqual(response.status_code, 404)
