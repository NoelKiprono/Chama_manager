from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models

phone_validator = RegexValidator(
    regex=r"^254[17]\d{8}$",
    message="Enter a valid Kenyan phone number in the format 2547XXXXXXXX or 2541XXXXXXXX.",
)

id_validator = RegexValidator(
    regex=r"^\d{7,8}$",
    message="Enter a valid 7 or 8 digit ID number.",
)


class User(AbstractUser):
    phone_number = models.CharField(
        max_length=12,
        validators=[phone_validator],
        blank=True,
        help_text="Format: 2547XXXXXXXX",
    )
    id_number = models.CharField(
        max_length=8,
        validators=[id_validator],
        unique=True,
        blank=True,
        null=True,
    )

    def __str__(self):
        return f"{self.username} ({self.phone_number or 'No phone'})"


class ChamaGroup(models.Model):
    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    monthly_contribution = models.DecimalField(max_digits=10, decimal_places=2)
    interest_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=10.00,
        help_text="Loan interest rate in percentage (e.g., 10.00 for 10%)",
    )
    created_by = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="created_chamas"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Membership(models.Model):
    ROLE_CHOICES = [
        ("ADMIN", "General Admin"),
        ("TREASURER", "Treasurer"),
        ("MEMBER", "Member"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="memberships")
    chama = models.ForeignKey(
        ChamaGroup, on_delete=models.CASCADE, related_name="memberships"
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default="MEMBER")
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "chama")

    def __str__(self):
        return f"{self.user.username} - {self.chama.name} ({self.role})"


class Contribution(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("COMPLETED", "Completed"),
        ("FAILED", "Failed"),
    ]

    membership = models.ForeignKey(
        Membership, on_delete=models.CASCADE, related_name="contributions"
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    checkout_request_id = models.CharField(
        max_length=100, unique=True, blank=True, null=True
    )
    mpesa_receipt = models.CharField(max_length=50, blank=True, null=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.membership.user.username} - KES {self.amount} ({self.status})"


class Loan(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
        ("REPAID", "Repaid"),
    ]

    membership = models.ForeignKey(
        Membership, on_delete=models.CASCADE, related_name="loans"
    )
    principal = models.DecimalField(max_digits=10, decimal_places=2)
    total_due = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="PENDING")
    due_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.membership.user.username} - KES {self.principal} ({self.status})"