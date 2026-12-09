from .models import Expense


def find_duplicate_expense(expense):

    normalized_title = expense.title.strip().casefold()

    possible_duplicates = Expense.objects.filter(
        user=expense.user,
        amount_paise=expense.amount_paise,
        expense_date=expense.expense_date
    )

    if expense.pk:
        possible_duplicates = possible_duplicates.exclude(
            pk=expense.pk
        )

    for existing_expense in possible_duplicates:

        existing_title = (
            existing_expense.title.strip().casefold()
        )

        if existing_title == normalized_title:
            return existing_expense

    return None