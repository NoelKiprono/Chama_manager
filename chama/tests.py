from django.test import TestCase

# Create your tests here.

import json
from datetime import date, timedelta
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from .models import ChamaGroup, Contribution, Loan, Membership, User


class ChamaManagerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="alice",
            password="Password123!",
            phone_number="254712345678",
        )
        self.chama = ChamaGroup.objects.create(
            name="Juja Savers",
            monthly_contribution=Decimal("1000.00"),
            interest_rate=Decimal("10.00"),
            created_by=self.user,
        )
        self.membership = Membership.objects.create(
            user=self.user,
            chama=self.chama,
            role="MEMBER",
        )

    def test_loan_interest_calculation(self):
        self.client.login(username="alice", password="Password123!")
        due = (date.today() + timedelta(days=30)).isoformat()
        self.client.post(
            reverse("loans", args=[self.chama.id]),
            {"principal": "5000.00", "due_date": due},
        )
        loan = Loan.objects.get(membership=self.membership)
        self.assertEqual(loan.total_due, Decimal("5500.00"))

    def test_mpesa_callback_marks_completed(self):
        contrib = Contribution.objects.create(
            membership=self.membership,
            amount=Decimal("1000.00"),
            checkout_request_id="ws_CO_TEST_12345",
            status="PENDING",
        )
        payload = {
            "Body": {
                "stkCallback": {
                    "CheckoutRequestID": "ws_CO_TEST_12345",
                    "ResultCode": 0,
                    "CallbackMetadata": {
                        "Item": [
                            {"Name": "MpesaReceiptNumber", "Value": "QWE123RTY4"},
                        ]
                    },
                }
            }
        }
        response = self.client.post(
            reverse("mpesa_callback"),
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        contrib.refresh_from_db()
        self.assertEqual(contrib.status, "COMPLETED")
        self.assertEqual(contrib.mpesa_receipt, "QWE123RTY4")