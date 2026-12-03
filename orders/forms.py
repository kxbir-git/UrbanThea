"""
Forms for customer checkout (guest and authenticated).
"""

from django import forms

from .models import Order


class CheckoutForm(forms.ModelForm):
    """Shipping and contact details form for order checkout."""

    save_address = forms.BooleanField(
        required=False,
        initial=True,
        label='Save this address to my account',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )

    class Meta:
        model = Order
        fields = [
            'full_name',
            'email',
            'phone',
            'address_line_1',
            'address_line_2',
            'city',
            'state',
            'postal_code',
            'country',
        ]
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'address_line_1': forms.TextInput(attrs={'class': 'form-control'}),
            'address_line_2': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Apartment, suite, etc. (optional)'}
            ),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'state': forms.TextInput(attrs={'class': 'form-control'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control'}),
            'country': forms.TextInput(attrs={'class': 'form-control'}),
        }
