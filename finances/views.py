# finances/views.py
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.utils import timezone
from django.apps import apps
import csv

# ✅ Résolution lazy : évite l'ImportError tant que les noms correspondent aux classes de models.py
CashOperation = apps.get_model('finances', 'CashOperation')
Investor      = apps.get_model('finances', 'Investor')
Debt          = apps.get_model('finances', 'Debt')
Repayment     = apps.get_model('finances', 'Repayment')

# ---------- CAISSE ----------
@login_required
def caisse_view(request):
    today = timezone.localdate()

    # Export CSV rapide ?export=csv
    if request.GET.get("export") == "csv":
        ops = CashOperation.objects.filter(date=today).select_related("employee").order_by("-id")
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="caisse_{today}.csv"'
        writer = csv.writer(response)
        writer.writerow(["Date/Heure", "Employé", "Type", "Montant", "Méthode", "Note"])
        for op in ops:
            writer.writerow([op.created_at, getattr(op.employee, "username", ""), op.get_op_type_display(), op.amount, op.payment_method, op.note])
        return response

    # Création d'une opération (IN/OUT)
    if request.method == "POST" and request.POST.get("action") == "save_op":
        op_type = request.POST.get("op_type")
        amount = request.POST.get("amount")
        method = request.POST.get("payment_method") or "cash"
        note = request.POST.get("note") or ""
        if op_type in ("IN", "OUT") and amount:
            CashOperation.objects.create(
                employee=request.user,
                op_type=op_type,
                amount=amount,
                payment_method=method,
                note=note,
            )
        return redirect("finances:caisse")

    ops_today = CashOperation.objects.filter(date=today).order_by("-id")
    total_in = ops_today.filter(op_type="IN").aggregate(s=Sum("amount"))["s"] or 0
    total_out = ops_today.filter(op_type="OUT").aggregate(s=Sum("amount"))["s"] or 0
    balance = total_in - total_out

    return render(request, "pages/Caisse.html", {
        "ops": ops_today,
        "today": today,
        "total_in": total_in,
        "total_out": total_out,
        "balance": balance,
    })

# ---------- DETTES ----------
@login_required
def dettes_view(request):
    action = request.POST.get("action")

    if request.method == "POST":
        if action == "create_investor":
            name = request.POST.get("name")
            phone = request.POST.get("phone") or ""
            email = request.POST.get("email") or ""
            if name:
                Investor.objects.create(name=name, phone=phone, email=email)
            return redirect("finances:dettes")

        if action == "create_debt":
            investor_id = request.POST.get("investor")
            principal = request.POST.get("principal")
            start_date = request.POST.get("start_date")
            rate = request.POST.get("rate_annual") or 0
            note = request.POST.get("note") or ""
            if investor_id and principal and start_date:
                Debt.objects.create(
                    investor_id=investor_id,
                    principal=principal,
                    start_date=start_date,
                    rate_annual=rate,
                    note=note,
                )
            return redirect("finances:dettes")

        if action == "create_repayment":
            debt_id = request.POST.get("debt")
            amount = request.POST.get("amount")
            method = request.POST.get("method") or "cash"
            note = request.POST.get("note") or ""
            if debt_id and amount:
                Repayment.objects.create(debt_id=debt_id, amount=amount, method=method, note=note)
            return redirect("finances:dettes")

    investors = Investor.objects.all().order_by("name")
    debts = Debt.objects.all().select_related("investor").order_by("-id")
    for d in debts:
        d._repaid = getattr(d, "total_repaid", 0)
        d._balance = getattr(d, "balance", 0)

    repayments = Repayment.objects.select_related("debt", "debt__investor").order_by("-date", "-id")[:50]

    return render(request, "pages/Dettes.html", {
        "investors": investors,
        "debts": debts,
        "repayments": repayments,
    })
