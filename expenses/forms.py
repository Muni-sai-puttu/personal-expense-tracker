import unicodedata
from decimal import Decimal
from django import forms
from .models import Expense


class ExpenseForm(forms.ModelForm):

    amount = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0.01'),
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '0.00',
            'min': '0.01',
            'step': '0.01'
        })
    )

    class Meta:
        model = Expense

        fields = [
            'title',
            'amount',
            'category',
            'expense_date',
            'description'
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. College lunch'
            }),

            'category': forms.Select(attrs={
                'class': 'form-control'
            }),

            'expense_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),

            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Add a note about your expense'
            })
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance.pk:
            self.fields['amount'].initial = self.instance.amount

    def clean_title(self):
        title = self.cleaned_data['title'].strip()

        visible_title = ''.join(
            char for char in title
            if not char.isspace()
            and unicodedata.category(char) not in ('Cf', 'Cc')
        )

        if not visible_title:
            raise forms.ValidationError(
                'Expense title cannot be empty.'
            )

        return title

    def save(self, commit=True):
        expense = super().save(commit=False)

        amount = self.cleaned_data['amount']

        expense.amount_paise = int(
            (amount * 100).to_integral_value()
        )

        if commit:
            expense.save()

        return expense