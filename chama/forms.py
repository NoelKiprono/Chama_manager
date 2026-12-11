from datetime import date
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from .models import ChamaGroup, Loan, User


class RegisterForm(UserCreationForm):
    phone_number = forms.CharField(
        max_length=12,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "254712345678"}),
    )
    id_number = forms.CharField(
        max_length=8,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "e.g. 12345678"}),
    )

    class Meta:
        model = User
        fields = ("username", "email", "phone_number", "id_number")
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"
            field.help_text = None

        self.fields["username"].widget.attrs["placeholder"] = "e.g. Maiyo"
        self.fields["email"].widget.attrs["placeholder"] = "you@example.com"
        self.fields["password1"].widget.attrs["placeholder"] = "At least 8 characters"
        self.fields["password2"].widget.attrs["placeholder"] = "Confirm password"


class StyledLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class ChamaGroupForm(forms.ModelForm):
    class Meta:
        model = ChamaGroup
        fields = ("name", "description", "monthly_contribution", "interest_rate")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class LoanRequestForm(forms.ModelForm):
    class Meta:
        model = Loan
        fields = ("principal", "due_date")
        widgets = {
            "due_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"

    def clean_principal(self):
        principal = self.cleaned_data["principal"]
        if principal <= 0:
            raise forms.ValidationError("Loan amount must be greater than zero.")
        return principal

    def clean_due_date(self):
        due_date = self.cleaned_data["due_date"]
        if due_date <= date.today():
            raise forms.ValidationError("Due date must be in the future.")
        return due_date

class ProfileForm(forms.ModelForm):
    phone_number = forms.CharField(
        max_length=12,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "254712345678"}),
    )
    id_number = forms.CharField(
        max_length=8,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "e.g. 12345678"}),
    )

    class Meta:
        model = User
        fields = ("username", "email", "phone_number", "id_number")

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            for field in self.fields.values():
                field.widget.attrs["class"] = "form-control"