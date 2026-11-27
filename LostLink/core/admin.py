from django.contrib import admin
from .models import Report, Match, Verification, Handover, CustodyEvent

class CustodyEventInline(admin.TabularInline):
    model = CustodyEvent
    extra = 0
    readonly_fields = ("actor", "event", "notes", "timestamp")

@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("title", "report_type", "reporter", "status", "event_date", "created_at")
    list_filter = ("report_type", "status", "category")
    search_fields = ("title", "description", "location", "reporter__username")
    actions = ["approve_selected"]
    @admin.action(description="Approve selected reports")
    def approve_selected(self, request, queryset):
        queryset.update(status=Report.APPROVED)

@admin.register(Handover)
class HandoverAdmin(admin.ModelAdmin):
    list_display = ("report", "claimant", "state", "approved_by", "created_at")
    inlines = [CustodyEventInline]

admin.site.register(Match)
admin.site.register(Verification)
admin.site.register(CustodyEvent)
