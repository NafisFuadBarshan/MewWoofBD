import re

from django import forms

from .models import ContactMessage, CustomerOrder

BD_PHONE_RE = re.compile(r"^(?:\+?88)?01[3-9]\d{8}$")


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = CustomerOrder
        fields = [
            "name", "email", "phone", "address", "city",
            "payment_method", "bkash_number", "bkash_transaction",
        ]
        widgets = {
            "address": forms.Textarea(attrs={"rows": 3}),
            "payment_method": forms.RadioSelect,
        }
        labels = {
            "name": "Full name",
            "bkash_number": "Your bKash number",
            "bkash_transaction": "bKash transaction ID",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["payment_method"].choices = CustomerOrder.PAYMENT_CHOICES
        for name, field in self.fields.items():
            if name != "payment_method":
                field.widget.attrs.setdefault("class", "form-control")
        self.fields["phone"].widget.attrs["placeholder"] = "01XXXXXXXXX"
        self.fields["bkash_number"].required = False
        self.fields["bkash_transaction"].required = False

    @staticmethod
    def _normalise_phone(value):
        return re.sub(r"[\s-]", "", value or "")

    def clean_phone(self):
        phone = self._normalise_phone(self.cleaned_data["phone"])
        if not BD_PHONE_RE.match(phone):
            raise forms.ValidationError("Enter a valid Bangladeshi mobile number, e.g. 01712345678.")
        return phone

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("payment_method") == CustomerOrder.PAYMENT_BKASH:
            number = self._normalise_phone(cleaned.get("bkash_number"))
            txn = (cleaned.get("bkash_transaction") or "").strip()
            if not BD_PHONE_RE.match(number):
                self.add_error("bkash_number", "Enter the bKash number you paid from.")
            if len(txn) < 6:
                self.add_error("bkash_transaction", "Enter the bKash transaction ID.")
            cleaned["bkash_number"], cleaned["bkash_transaction"] = number, txn
        else:
            cleaned["bkash_number"] = ""
            cleaned["bkash_transaction"] = ""
        return cleaned


class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ["name", "email", "message"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Enter your name"}),
            "email": forms.EmailInput(attrs={"class": "form-control", "placeholder": "Enter email"}),
            "message": forms.Textarea(attrs={"class": "form-control", "rows": 6, "placeholder": "Your message"}),
        }
        labels = {"name": "Your name", "email": "Email address", "message": "Message"}
