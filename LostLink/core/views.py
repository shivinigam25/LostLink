from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.hashers import check_password
from django.core.mail import send_mail
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import SignUpForm, ReportForm
from .matching import find_matches
from .models import Report, Match, Verification, Handover, CustodyEvent

def home(request):
    recent = Report.objects.filter(status=Report.APPROVED).order_by("-created_at")[:6]
    return render(request, "core/home.html", {"recent": recent})

def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            user.email = form.cleaned_data["email"]
            user.first_name = form.cleaned_data["first_name"]
            user.save()
            login(request, user)
            return redirect("dashboard")
    else:
        form = SignUpForm()
    return render(request, "core/form_page.html", {"form": form, "heading": "Create your LostLink account"})

@login_required
def dashboard(request):
    reports = Report.objects.filter(reporter=request.user).order_by("-created_at")
    matches = Match.objects.filter(Q(report_a__reporter=request.user) | Q(report_b__reporter=request.user)).select_related("report_a", "report_b").distinct()
    handovers = Handover.objects.filter(Q(claimant=request.user) | Q(report__reporter=request.user)).select_related("report", "claimant").distinct().order_by("-created_at")
    return render(request, "core/dashboard.html", {"reports": reports, "matches": matches, "handovers": handovers})

@login_required
def report_create(request):
    if request.method == "POST":
        form = ReportForm(request.POST, request.FILES)
        if form.is_valid():
            report = form.save(commit=False)
            report.reporter = request.user
            report.save()
            find_matches(report)
            messages.success(request, "Report submitted. It is awaiting admin approval.")
            return redirect("dashboard")
    else:
        form = ReportForm()
    return render(request, "core/form_page.html", {"form": form, "heading": "Submit a lost or found report"})

def report_detail(request, pk):
    report = get_object_or_404(Report, pk=pk, status=Report.APPROVED)
    matches = Match.objects.filter(Q(report_a=report) | Q(report_b=report)).select_related("report_a", "report_b")
    return render(request, "core/report_detail.html", {"report": report, "matches": matches})

@login_required
def request_handover(request, pk):
    report = get_object_or_404(Report, pk=pk, status=Report.APPROVED)
    if report.reporter_id == request.user.id:
        messages.error(request, "You cannot claim your own report.")
        return redirect("dashboard")
    handover, created = Handover.objects.get_or_create(report=report, claimant=request.user, state="REQUESTED")
    if created:
        CustodyEvent.objects.create(handover=handover, actor=request.user, event="Claim requested", notes="Awaiting admin review.")
        messages.success(request, "Claim request sent for admin review.")
    return redirect("dashboard")

@login_required
def request_otp(request, handover_id):
    handover = get_object_or_404(Handover, pk=handover_id, claimant=request.user, state="APPROVED")
    verification, code = Verification.create_code(handover.report, request.user)
    send_mail("LostLink handover verification code", f"Your one-time code is {code}. It expires in 10 minutes.", None, [request.user.email])
    # Console email backend prints the code to the terminal during local development.
    messages.info(request, "OTP sent to your registered email. With the console backend, check the VS Code terminal.")
    return redirect("verify_otp", verification_id=verification.pk)

@login_required
def verify_otp(request, verification_id):
    verification = get_object_or_404(Verification, pk=verification_id, requester=request.user)
    if request.method == "POST":
        code = request.POST.get("code", "").strip()
        if verification.expires_at < timezone.now() or verification.attempts >= 5:
            messages.error(request, "This OTP has expired or exceeded its attempt limit.")
        else:
            verification.attempts += 1
            verification.save(update_fields=["attempts"])
            if check_password(code, verification.code_hash):
                verification.verified = True
                verification.save(update_fields=["verified"])
                handover = Handover.objects.get(report=verification.report, claimant=request.user, state="APPROVED")
                handover.state = "COMPLETED"
                handover.completed_at = timezone.now()
                handover.save()
                CustodyEvent.objects.create(handover=handover, actor=request.user, event="Handover completed", notes="Email OTP verified.")
                messages.success(request, "Handover verified and recorded in the chain of custody.")
                return redirect("dashboard")
            messages.error(request, "Incorrect OTP.")
    return render(request, "core/otp.html")

@login_required
@user_passes_test(lambda u: u.is_staff)
def review_queue(request):
    pending = Report.objects.filter(status=Report.PENDING).order_by("created_at")
    claims = Handover.objects.filter(state="REQUESTED").select_related("report", "claimant")
    return render(request, "core/review_queue.html", {"pending": pending, "claims": claims})

@login_required
@user_passes_test(lambda u: u.is_staff)
def approve_report(request, pk, decision):
    report = get_object_or_404(Report, pk=pk)
    if decision not in ("approve", "reject"):
        return HttpResponseForbidden()
    report.status = Report.APPROVED if decision == "approve" else Report.REJECTED
    report.save(update_fields=["status"])
    if decision == "approve":
        find_matches(report)
    messages.success(request, f"Report {decision}d.")
    return redirect("review_queue")

@login_required
@user_passes_test(lambda u: u.is_staff)
def review_claim(request, pk, decision):
    handover = get_object_or_404(Handover, pk=pk, state="REQUESTED")
    if decision == "approve":
        handover.state = "APPROVED"
        handover.approved_by = request.user
        handover.save()
        CustodyEvent.objects.create(handover=handover, actor=request.user, event="Admin approved claim")
    elif decision == "reject":
        handover.state = "REJECTED"
        handover.approved_by = request.user
        handover.save()
        CustodyEvent.objects.create(handover=handover, actor=request.user, event="Admin rejected claim")
    else:
        return HttpResponseForbidden()
    return redirect("review_queue")

@login_required
def custody_history(request, handover_id):
    handover = get_object_or_404(Handover, pk=handover_id)
    if not (request.user.is_staff or handover.claimant_id == request.user.id or handover.report.reporter_id == request.user.id):
        return HttpResponseForbidden()
    return render(request, "core/custody.html", {"handover": handover})
