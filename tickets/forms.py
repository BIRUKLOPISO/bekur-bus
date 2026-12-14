from django import forms
from django.core.exceptions import ValidationError

from .models import SEATS_PER_BUS, Ticket


class SaleForm(forms.Form):
    receipt_number = forms.CharField(
        max_length=30, error_messages={"required": "የደረሰኝ ቁጥር ያስገቡ።"}
    )
    seat = forms.IntegerField(
        min_value=1, max_value=SEATS_PER_BUS,
        error_messages={"required": "በአውቶቡሱ ካርታ ላይ ወንበር ይምረጡ።"},
    )
    passenger_name = forms.CharField(
        max_length=150, error_messages={"required": "የተሳፋሪውን ሙሉ ስም ያስገቡ።"}
    )
    phone = forms.RegexField(
        regex=r"^\+?[0-9 ]{9,15}$",
        error_messages={"required": "ስልክ ቁጥር ያስገቡ።", "invalid": "ትክክለኛ ስልክ ቁጥር ያስገቡ።"},
    )
    payment_method = forms.ChoiceField(choices=Ticket.PaymentMethod.choices, initial=Ticket.PaymentMethod.CASH)
    transfer_reference = forms.CharField(max_length=60, required=False)

    def clean_receipt_number(self):
        value = self.cleaned_data["receipt_number"].strip().upper()
        if Ticket.objects.filter(receipt_number__iexact=value).exists():
            raise ValidationError("ይህ የደረሰኝ ቁጥር ቀደም ብሎ ጥቅም ላይ ውሏል።")
        return value

    def clean_passenger_name(self):
        return self.cleaned_data["passenger_name"].strip()

    def clean(self):
        data = super().clean()
        if data.get("payment_method") == Ticket.PaymentMethod.TRANSFER:
            ref = (data.get("transfer_reference") or "").strip()
            if not ref:
                self.add_error("transfer_reference", "የዝውውር ማረጋገጫ ቁጥር ያስገቡ።")
            elif Ticket.objects.filter(state=Ticket.State.ACTIVE, transfer_reference__iexact=ref).exists():
                self.add_error("transfer_reference", "ይህ የዝውውር ቁጥር ቀደም ብሎ ተመዝግቧል።")
            data["transfer_reference"] = ref
        else:
            data["transfer_reference"] = ""
        return data


class CancelForm(forms.Form):
    cancel_type = forms.ChoiceField(choices=Ticket.CancelType.choices, initial=Ticket.CancelType.CANCEL_ONLY)
    reason = forms.CharField(max_length=300, error_messages={"required": "የመሰረዣውን ምክንያት ይጻፉ።"})

    def __init__(self, *args, can_refund=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.can_refund = can_refund

    def clean_cancel_type(self):
        value = self.cleaned_data["cancel_type"]
        if value == Ticket.CancelType.REFUND and not self.can_refund:
            raise ValidationError("ክፍያው ያልተረጋገጠ ትኬት ገንዘብ አይመለስለትም።")
        return value

    def clean_reason(self):
        return self.cleaned_data["reason"].strip()
