# presence/views.py
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render, redirect
from django.utils import timezone
from django.contrib.auth import get_user_model
from locations.models import Location

from .models import Attendance
from .forms import (
    AttendanceForm,
    QuickCheckInForm,
    QuickCheckOutForm,
    AttendanceFilterForm,
    TodayEditForm,           # ⬅️ nouveau
)

# ─────────────────────────────────────────────────────────────────────────────
# Vérification d’accès
# ─────────────────────────────────────────────────────────────────────────────
def staff_required(user):
    return user.is_staff or user.is_superuser


# ─────────────────────────────────────────────────────────────────────────────
# Vue : Pointage personnel du jour (employé)
# ─────────────────────────────────────────────────────────────────────────────
@login_required
def my_today(request):
    today = timezone.localdate()
    instance = Attendance.objects.filter(employee=request.user, work_date=today).first()

    if request.method == "POST":
        if "checkin" in request.POST:
            form_quick_in = QuickCheckInForm(request.POST)
            if form_quick_in.is_valid():
                form_quick_in.save(employee=request.user)
            return redirect("presence:my_today")

        if "checkout" in request.POST:
            form_quick_out = QuickCheckOutForm(request.POST)
            if form_quick_out.is_valid():
                form_quick_out.save(employee=request.user)
            return redirect("presence:my_today")

        form_edit = TodayEditForm(request.POST, instance=instance)
        if form_edit.is_valid():
            obj = form_edit.save(commit=False)
            if not instance:
                obj.employee = request.user
                obj.work_date = today
            # obj.employee_name est déjà rempli par le form
            obj.save()
            return redirect("presence:my_today")
    else:
        # Préremplir le champ texte avec un nom par défaut si vide
        initial = {}
        if not instance or not instance.employee_name:
            default_name = (request.user.get_full_name() or request.user.username)
            initial["employee_name"] = default_name
        form_edit = TodayEditForm(instance=instance, initial=initial)

    form_quick_in = QuickCheckInForm()
    form_quick_out = QuickCheckOutForm(initial={"confirm": True})

    return render(
        request,
        "presence/my_today.html",
        {"record": instance, "form": form_quick_in, "form_out": form_quick_out, "form_edit": form_edit},
    )


# ─────────────────────────────────────────────────────────────────────────────
# Vue : Liste des pointages (staff)
# ─────────────────────────────────────────────────────────────────────────────
@login_required
@user_passes_test(staff_required)
def attendance_list(request):
    qs = Attendance.objects.select_related("employee", "extension").all()

    form = AttendanceFilterForm(request.GET or None, user_model=get_user_model())
    form.fields["extension"].queryset = Location.objects.all().order_by("name")

    if form.is_valid():
        df = form.cleaned_data.get("date_from")
        dt = form.cleaned_data.get("date_to")
        emp = form.cleaned_data.get("employee")
        ext = form.cleaned_data.get("extension")
        st = form.cleaned_data.get("status")
        if df:
            qs = qs.filter(work_date__gte=df)
        if dt:
            qs = qs.filter(work_date__lte=dt)
        if emp:
            qs = qs.filter(employee=emp)
        if ext:
            qs = qs.filter(extension=ext)
        if st:
            qs = qs.filter(status=st)

    paginator = Paginator(qs, 25)
    page = request.GET.get("page")
    page_obj = paginator.get_page(page)

    total_minutes = sum(a.worked_minutes for a in page_obj.object_list)

    return render(
        request,
        "presence/attendance_list.html",
        {"page_obj": page_obj, "form": form, "total_minutes": total_minutes},
    )


# ─────────────────────────────────────────────────────────────────────────────
# Vue : Création / Édition (staff)
# ─────────────────────────────────────────────────────────────────────────────
@login_required
@user_passes_test(staff_required)
def attendance_create(request):
    if request.method == "POST":
        form = AttendanceForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("presence:attendance_list")
    else:
        form = AttendanceForm()
    return render(request, "presence/attendance_form.html", {"form": form, "title": "Nouveau pointage"})

@login_required
@user_passes_test(staff_required)
def attendance_edit(request, pk):
    obj = get_object_or_404(Attendance, pk=pk)
    if request.method == "POST":
        form = AttendanceForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            return redirect("presence:attendance_list")
    else:
        form = AttendanceForm(instance=obj)
    return render(request, "presence/attendance_form.html", {"form": form, "title": "Modifier pointage"})
