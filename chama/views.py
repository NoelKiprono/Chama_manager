from django.shortcuts import render
from .forms import ChamaGroupForm, LoanRequestForm, ProfileForm, RegisterForm, StyledLoginForm
from datetime import timedelta
from django.utils import timezone
from .mpesa import initiate_stk_push, query_stk_status
# Create your views here.
from decimal import Decimal
from .forms import ChamaGroupForm, LoanRequestForm, RegisterForm, StyledLoginForm
import json
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from .mpesa import initiate_stk_push

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ChamaGroupForm, RegisterForm, StyledLoginForm
from .models import ChamaGroup, Contribution, Loan, Membership


def register_view(request):
    if request.user.is_authenticated:
        return redirect("chama_list")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Account created! Welcome to Chama Manager.")
            return redirect("chama_list")
    else:
        form = RegisterForm()

    return render(request, "chama/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("chama_list")

    if request.method == "POST":
        form = StyledLoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect("chama_list")
    else:
        form = StyledLoginForm()

    return render(request, "chama/login.html", {"form": form})


def logout_view(request):
    if request.method == "POST":
        logout(request)
        messages.info(request, "You have been logged out.")
    return redirect("login")


@login_required
def chama_list(request):
    my_memberships = Membership.objects.filter(user=request.user).select_related("chama")
    my_chama_ids = my_memberships.values_list("chama_id", flat=True)
    other_chamas = ChamaGroup.objects.exclude(id__in=my_chama_ids).order_by("-created_at")

    return render(
        request,
        "chama/chama_list.html",
        {
            "my_memberships": my_memberships,
            "other_chamas": other_chamas,
        },
    )


@login_required
def create_chama(request):
    if not request.user.is_superuser:
        messages.error(request, "Access denied: Only the Admin can create a new Chama.")
        return redirect("chama_list")

    if request.method == "POST":
        form = ChamaGroupForm(request.POST)
        if form.is_valid():
            chama = form.save(commit=False)
            chama.created_by = request.user
            chama.save()

            Membership.objects.create(user=request.user, chama=chama, role="ADMIN")
            messages.success(request, f"'{chama.name}' created! You are the General Admin.")
            return redirect("dashboard", chama_id=chama.id)
    else:
        form = ChamaGroupForm()

    return render(request, "chama/create_chama.html", {"form": form})


@login_required
def edit_chama(request, chama_id):
    chama = get_object_or_404(ChamaGroup, id=chama_id)
    is_chama_admin = Membership.objects.filter(
        user=request.user, chama=chama, role="ADMIN"
    ).exists()

    if not (request.user.is_superuser or is_chama_admin):
        messages.error(request, "Access denied: Only the Admin can edit Chama details.")
        return redirect("dashboard", chama_id=chama.id)

    if request.method == "POST":
        form = ChamaGroupForm(request.POST, instance=chama)
        if form.is_valid():
            form.save()
            messages.success(request, f"Updated '{chama.name}' details.")
            return redirect("dashboard", chama_id=chama.id)
    else:
        form = ChamaGroupForm(instance=chama)

    return render(request, "chama/edit_chama.html", {"form": form, "chama": chama})


@login_required
def join_chama(request, chama_id):
    if request.method == "POST":
        chama = get_object_or_404(ChamaGroup, id=chama_id)
        _, created = Membership.objects.get_or_create(
            user=request.user,
            chama=chama,
            defaults={"role": "MEMBER"},
        )
        if created:
            messages.success(request, f"You joined '{chama.name}'!")
        else:
            messages.info(request, f"You are already a member of '{chama.name}'.")
        return redirect("dashboard", chama_id=chama.id)

    return redirect("chama_list")


@login_required
def dashboard(request, chama_id):
    chama = get_object_or_404(ChamaGroup, id=chama_id)
    membership = get_object_or_404(Membership, user=request.user, chama=chama)

    total_pool = (
        Contribution.objects.filter(membership__chama=chama, status="COMPLETED").aggregate(
            total=Sum("amount")
        )["total"]
        or 0
    )

    my_total = (
        Contribution.objects.filter(membership=membership, status="COMPLETED").aggregate(
            total=Sum("amount")
        )["total"]
        or 0
    )

    active_loans = Loan.objects.filter(
        membership__chama=chama, status__in=["PENDING", "APPROVED"]
    ).select_related("membership__user")

    active_loans = Loan.objects.filter(
        membership__chama=chama, status__in=["PENDING", "APPROVED"]
    ).select_related("membership__user")

    # REPLACE THE OLD recent_contributions BLOCK WITH THIS:
    Contribution.objects.filter(
        membership__chama=chama,
        status="PENDING",
        created_at__lt=timezone.now() - timedelta(minutes=5),
    ).delete()

    recent_contributions = (
        Contribution.objects.filter(
            membership__chama=chama,
            status__in=["COMPLETED", "FAILED"],
        )
        .select_related("membership__user")
        .order_by("-created_at")[:15]
    )

    members = list(
        Membership.objects.filter(chama=chama).select_related("user").order_by("joined_at")
    )

    now = timezone.now()
    month_totals = dict(
        Contribution.objects.filter(
            membership__chama=chama,
            status="COMPLETED",
            created_at__year=now.year,
            created_at__month=now.month,
        )
        .values_list("membership_id")
        .annotate(total=Sum("amount"))
    )

    for m in members:
        m.paid_this_month = month_totals.get(m.id, 0)
        m.is_compliant = m.paid_this_month >= chama.monthly_contribution

    return render(
        request,
        "chama/dashboard.html",
        {
            "chama": chama,
            "membership": membership,
            "is_admin": membership.role == "ADMIN",
            "is_treasurer": membership.role == "TREASURER",
            "total_pool": total_pool,
            "my_total": my_total,
            "active_loans": active_loans,
            "recent_contributions": recent_contributions,
            "members": members,
            "current_month_label": now.strftime("%B %Y"),
        },
    )



@login_required
def update_member_role(request, chama_id, member_id):
    chama = get_object_or_404(ChamaGroup, id=chama_id)
    current_membership = get_object_or_404(Membership, user=request.user, chama=chama)

    if current_membership.role != "ADMIN":
        messages.error(request, "Access denied: Only the General Admin can assign roles.")
        return redirect("dashboard", chama_id=chama.id)

    if request.method == "POST":
        target_membership = get_object_or_404(Membership, id=member_id, chama=chama)
        new_role = request.POST.get("role")
        if new_role in ("ADMIN", "TREASURER", "MEMBER"):
            target_membership.role = new_role
            target_membership.save()
            messages.success(
                request,
                f"Updated {target_membership.user.username}'s role to {target_membership.get_role_display()}.",
            )
    return redirect("dashboard", chama_id=chama.id)

@login_required
def pay_contribution(request, chama_id):
    chama = get_object_or_404(ChamaGroup, id=chama_id)
    membership = get_object_or_404(Membership, user=request.user, chama=chama)

    if request.method == "POST":
        raw_amount = request.POST.get("amount") or chama.monthly_contribution
        try:
            amount = float(raw_amount)
            if amount <= 0:
                raise ValueError
        except ValueError:
            messages.error(request, "Please enter a valid positive amount.")
            return redirect("dashboard", chama_id=chama.id)

        if not request.user.phone_number:
            messages.error(request, "Please add a valid 2547XXXXXXXX phone number to your profile.")
            return redirect("dashboard", chama_id=chama.id)

        try:
            stk_response = initiate_stk_push(
                phone_number=request.user.phone_number,
                amount=amount,
                account_ref=chama.name,
            )
        except Exception as exc:
            messages.error(request, f"M-Pesa request failed: {exc}")
            return redirect("dashboard", chama_id=chama.id)

        if stk_response.get("ResponseCode") == "0":
            checkout_id = stk_response["CheckoutRequestID"]
            Contribution.objects.create(
                membership=membership,
                amount=amount,
                checkout_request_id=checkout_id,
                status="PENDING",
            )
            messages.info(request, "STK Push sent! Enter your M-Pesa PIN on your phone.")
            return redirect(f"{reverse('dashboard', args=[chama.id])}?checkout_id={checkout_id}")

        error_msg = stk_response.get("errorMessage", "Could not initiate M-Pesa payment.")
        messages.error(request, error_msg)

    return redirect("dashboard", chama_id=chama.id)


@csrf_exempt
def mpesa_callback(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Invalid JSON"}, status=400)

    stk_callback = data.get("Body", {}).get("stkCallback", {})
    checkout_id = stk_callback.get("CheckoutRequestID")
    result_code = stk_callback.get("ResultCode")

    contribution = Contribution.objects.filter(checkout_request_id=checkout_id).first()
    if contribution:
        if result_code == 0:
            items = stk_callback.get("CallbackMetadata", {}).get("Item", [])
            receipt = next(
                (item.get("Value") for item in items if item.get("Name") == "MpesaReceiptNumber"),
                None,
            )
            contribution.status = "COMPLETED"
            contribution.mpesa_receipt = receipt
        else:
            contribution.status = "FAILED"
        contribution.save()

    return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})


@login_required
def check_payment_status(request, checkout_request_id):
    contribution = get_object_or_404(
        Contribution,
        checkout_request_id=checkout_request_id,
        membership__user=request.user,
    )

    # Wait 12s for the webhook first before actively querying Safaricom
    age_seconds = (timezone.now() - contribution.created_at).total_seconds()
    if contribution.status == "PENDING" and age_seconds >= 12:
        try:
            res = query_stk_status(checkout_request_id)
            if "ResultCode" in res:
                if str(res["ResultCode"]) == "0":
                    contribution.status = "COMPLETED"
                else:
                    contribution.status = "FAILED"
                contribution.save()
        except Exception:
            pass

    return JsonResponse(
        {
            "status": contribution.status,
            "mpesa_receipt": contribution.mpesa_receipt or "",
        }
    )

@login_required
def loans_view(request, chama_id):
    chama = get_object_or_404(ChamaGroup, id=chama_id)
    membership = get_object_or_404(Membership, user=request.user, chama=chama)
    is_treasurer = membership.role == "TREASURER"
    is_admin = membership.role == "ADMIN"

    if request.method == "POST":
        form = LoanRequestForm(request.POST)
        if form.is_valid():
            loan = form.save(commit=False)
            loan.membership = membership
            interest = loan.principal * (chama.interest_rate / Decimal("100"))
            loan.total_due = loan.principal + interest
            loan.save()
            messages.success(
                request,
                f"Loan request submitted! Total repayable ({chama.interest_rate}% interest): KES {loan.total_due:.2f}.",
            )
            return redirect("loans", chama_id=chama.id)
    else:
        form = LoanRequestForm()

    if is_treasurer or is_admin:
        loans = Loan.objects.filter(membership__chama=chama).select_related("membership__user").order_by("-created_at")
    else:
        loans = Loan.objects.filter(membership=membership).order_by("-created_at")

    return render(
        request,
        "chama/loans.html",
        {
            "chama": chama,
            "membership": membership,
            "is_admin": is_admin,
            "is_treasurer": is_treasurer,
            "form": form,
            "loans": loans,
        },
    )


@login_required
def decide_loan(request, chama_id, loan_id, action):
    chama = get_object_or_404(ChamaGroup, id=chama_id)
    membership = get_object_or_404(Membership, user=request.user, chama=chama)

    if membership.role != "TREASURER":
        messages.error(request, "Access denied: Only the Treasurer can approve, reject, or mark loans as repaid.")
        return redirect("loans", chama_id=chama.id)

    if request.method == "POST":
        loan = get_object_or_404(Loan, id=loan_id, membership__chama=chama)
        if action == "approve" and loan.status == "PENDING":
            loan.status = "APPROVED"
            loan.save()
            messages.success(request, f"Approved loan for {loan.membership.user.username}.")
        elif action == "reject" and loan.status == "PENDING":
            loan.status = "REJECTED"
            loan.save()
            messages.warning(request, f"Rejected loan for {loan.membership.user.username}.")
        elif action == "repaid" and loan.status == "APPROVED":
            loan.status = "REPAID"
            loan.save()
            messages.success(request, f"Marked {loan.membership.user.username}'s loan as repaid.")
        else:
            messages.error(request, "Invalid loan action for its current status.")

    return redirect("loans", chama_id=chama.id)

@login_required
def profile_view(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated! Your M-Pesa number has been saved.")
            return redirect("profile")
    else:
        form = ProfileForm(instance=request.user)

    return render(request, "chama/profile.html", {"form": form})