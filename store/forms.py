"""
Forms for product reviews and customer contact inquiries.
"""

from django import forms

from .models import Review


class ReviewForm(forms.ModelForm):
    """Form for verified purchasers to submit a product rating and review."""

    class Meta:
        model = Review
        fields = ['rating', 'title', 'comment']
        widgets = {
            'rating': forms.Select(
                choices=[(i, f'{i} Star{"s" if i > 1 else ""}') for i in range(5, 0, -1)],
                attrs={'class': 'form-select'},
            ),
            'title': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Summarize your experience'}
            ),
            'comment': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Share details on fit, fabric quality, and sizing...',
                }
            ),
        }


class ContactForm(forms.Form):
    """Simple customer support contact form."""

    name = forms.CharField(
        max_length=120,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your name'}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'you@example.com'}),
    )
    subject = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Order # or topic'}),
    )
    message = forms.CharField(
        widget=forms.Textarea(
            attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'How can we help?'}
        ),
    )
