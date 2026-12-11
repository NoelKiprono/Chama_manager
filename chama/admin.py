from django.contrib import admin

# Register your models here.


from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import ChamaGroup, Contribution, Loan, Membership, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("M-Pesa & Identity Details", {"fields": ("phone_number", "id_number")}),
    )
    list_display = ("username", "email", "phone_number", "id_number", "is_staff")


@admin.register(ChamaGroup)
class ChamaGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "monthly_contribution", "interest_rate", "created_by", "created_at")
    search_fields = ("name",)


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "chama", "role", "joined_at")
    list_filter = ("role", "chama")
    search_fields = ("user__username", "chama__name")


@admin.register(Contribution)
class ContributionAdmin(admin.ModelAdmin):
    list_display = ("membership", "amount", "mpesa_receipt", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("mpesa_receipt", "checkout_request_id", "membership__user__username")


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ("membership", "principal", "total_due", "status", "due_date", "created_at")
    list_filter = ("status", "due_date")
    search_fields = ("membership__user__username", "membership__chama__name")