# presence/admin.py
from django.contrib import admin
from .models import Attendance

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "display_employee_name",
        "work_date",
        "status",
        "check_in",
        "check_out",
        "extension",
        "is_late",              # ← OK maintenant
    )
    list_filter = ("status", "work_date", "extension")
    search_fields = ("employee__username", "employee__first_name", "employee__last_name", "employee_name", "notes")
    date_hierarchy = "work_date"
    ordering = ("-work_date", "-check_in")

    @admin.display(boolean=True, description="En retard")
    def is_late(self, obj):
        """
        True si check_in (heure) > expected_start (heure).
        Si une des deux valeurs manque, on considère 'pas en retard'.
        """
        try:
            if obj.expected_start and obj.check_in:
                return obj.check_in.time() > obj.expected_start
        except Exception:
            pass
        return False
