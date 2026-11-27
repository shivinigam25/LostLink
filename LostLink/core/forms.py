from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Report

class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=50, required=True)
    class Meta:
        model = User
        fields = ("username", "first_name", "email", "password1", "password2")

class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ("report_type", "title", "category", "description", "location", "event_date", "contact_email", "image")
        widgets = {"event_date": forms.DateInput(attrs={"type": "date"})}
