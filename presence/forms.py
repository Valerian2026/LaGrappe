# presence/forms.py
from django import forms
from django.utils import timezone
from django.contrib.auth import get_user_model

from .models import Attendance
from locations.models import Location


class AttendanceFilterForm(forms.Form):
    date_from = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}), required=False, label="Du")
    date_to   = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}), required=False, label="Au")
    employee  = forms.ModelChoiceField(queryset=None, required=False, label="Employé")
    extension = forms.ModelChoiceField(queryset=None, required=False, label="Extension")
    status    = forms.ChoiceField(choices=[("", "— Statut —")] + list(Attendance.Status.choices), required=False, label="Statut")

    def __init__(self, *args, **kwargs):
        UserModel = kwargs.pop("user_model", None)
        super().__init__(*args, **kwargs)
        if UserModel is None or not hasattr(UserModel, "objects"):
            UserModel = get_user_model()
        self.fields["employee"].queryset = UserModel.objects.filter(is_active=True).order_by("username")
        self.fields["extension"].queryset = Location.objects.all().order_by("name")

        self.fields["date_from"].widget.attrs.update({"id": "id_date_from", "class": "form-control"})
        self.fields["date_to"].widget.attrs.update({"id": "id_date_to", "class": "form-control"})
        self.fields["employee"].widget.attrs.update({"id": "id_employee", "class": "form-select"})
        self.fields["extension"].widget.attrs.update({"id": "id_extension", "class": "form-select"})
        self.fields["status"].widget.attrs.update({"id": "id_status", "class": "form-select"})


class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = [
            "employee", "work_date", "extension",
            "status", "notes",
            "check_in", "check_out", "expected_start", "expected_end",
        ]
        widgets = {
            "employee": forms.Select(attrs={"class": "form-select"}),
            "work_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "extension": forms.Select(attrs={"class": "form-select"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "check_in": forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}),
            "check_out": forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}),
            "expected_start": forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
            "expected_end": forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
        }


class QuickCheckInForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ["extension", "notes"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["extension"].widget.attrs.setdefault("class", "form-select")
        self.fields["notes"].widget.attrs.setdefault("class", "form-control")

    def save(self, employee, commit=True):
        today = timezone.localdate()
        obj, _ = Attendance.objects.get_or_create(
            employee=employee,
            work_date=today,
            defaults={"status": Attendance.Status.PRESENT},
        )
        if not obj.check_in:
            obj.status = Attendance.Status.PRESENT
            obj.check_in = timezone.now()
        obj.extension = self.cleaned_data["extension"]
        obj.notes = self.cleaned_data.get("notes", "")
        if commit:
            obj.save()
        return obj


class QuickCheckOutForm(forms.Form):
    confirm = forms.BooleanField(initial=True, required=True, label="Confirmer la sortie")

    def save(self, employee):
        today = timezone.localdate()
        try:
            obj = Attendance.objects.get(employee=employee, work_date=today)
        except Attendance.DoesNotExist:
            raise forms.ValidationError("Aucun pointage d'entrée pour aujourd'hui.")
        obj.check_out = timezone.now()
        obj.save()
        return obj


class TodayEditForm(forms.ModelForm):
    """Edition du jour: nom saisi manuellement + statut + heures."""
    class Meta:
        model = Attendance
        fields = ["employee_name", "status", "check_in", "check_out", "notes"]
        widgets = {
            "employee_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Nom de l’employé"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "check_in": forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}),
            "check_out": forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 2, "placeholder": "Note (facultatif)"}),
        }

    def clean_employee_name(self):
        return (self.cleaned_data.get("employee_name") or "").strip()

    def clean(self):
        cleaned = super().clean()
        status = cleaned.get("status")
        cin = cleaned.get("check_in")
        cout = cleaned.get("check_out")

        if status == Attendance.Status.PRESENT:
            if cout and not cin:
                self.add_error("check_in", "L'heure d'entrée est requise si la sortie est renseignée.")
            if cin and cout and cin >= cout:
                self.add_error("check_out", "La sortie doit être après l'entrée.")
        elif status == Attendance.Status.LEAVE:
            cleaned["check_in"] = None
            cleaned["check_out"] = None
        return cleaned
