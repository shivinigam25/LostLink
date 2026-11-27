from difflib import SequenceMatcher
from .models import Report, Match

def find_matches(report):
    """Simple explainable matching: category, title/description keywords, and nearby dates."""
    opposite = Report.FOUND if report.report_type == Report.LOST else Report.LOST
    candidates = Report.objects.filter(report_type=opposite, status=Report.APPROVED).exclude(pk=report.pk)
    words = set((report.title + " " + report.description + " " + report.category).lower().split())
    created = []
    for other in candidates:
        other_words = set((other.title + " " + other.description + " " + other.category).lower().split())
        overlap = len(words & other_words) / max(1, len(words | other_words))
        category_bonus = 0.35 if report.category.lower() == other.category.lower() else 0
        title_similarity = SequenceMatcher(None, report.title.lower(), other.title.lower()).ratio()
        date_days = abs((report.event_date - other.event_date).days)
        date_bonus = max(0, 0.2 - date_days * 0.01)
        score = min(100, round((overlap * 45 + category_bonus * 100 + title_similarity * 25 + date_bonus * 100)))
        if score >= 15:
            a, b = sorted([report, other], key=lambda x: x.pk)
            match, _ = Match.objects.update_or_create(report_a=a, report_b=b, defaults={"score": score})
            created.append(match)
    return created
