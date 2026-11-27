import secrets
from datetime import timedelta
from django.conf import settings
from django.db import models
from django.utils import timezone

class Report(models.Model):
    LOST = "LOST"
    FOUND = "FOUND"
    TYPE_CHOICES = [(LOST, "Lost"), (FOUND, "Found")]
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    STATUS_CHOICES = [(PENDING, "Pending approval"), (APPROVED, "Approved"), (REJECTED, "Rejected")]

    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reports")
    report_type = models.CharField(max_length=5, choices=TYPE_CHOICES)
    title = models.CharField(max_length=140)
    category = models.CharField(max_length=80)
    description = models.TextField()
    location = models.CharField(max_length=180)
    event_date = models.DateField()
    contact_email = models.EmailField()
    image = models.ImageField(upload_to="reports/", blank=True, null=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_report_type_display()}: {self.title}"

class Match(models.Model):
    report_a = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="matches_as_a")
    report_b = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="matches_as_b")
    score = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        unique_together = ("report_a", "report_b")
        ordering = ["-score", "-created_at"]

class Verification(models.Model):
    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="verifications")
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    code_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    verified = models.BooleanField(default=False)
    attempts = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    @classmethod
    def create_code(cls, report, requester):
        code = f"{secrets.randbelow(1000000):06d}"
        obj = cls.objects.create(
            report=report, requester=requester,
            code_hash=__import__("django.contrib.auth.hashers", fromlist=["make_password"]).make_password(code),
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        return obj, code

class Handover(models.Model):
    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="handovers")
    claimant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="claimed_handovers")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_handovers")
    state = models.CharField(max_length=20, default="REQUESTED")
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

class CustodyEvent(models.Model):
    handover = models.ForeignKey(Handover, on_delete=models.CASCADE, related_name="events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    event = models.CharField(max_length=120)
    notes = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["timestamp"]
