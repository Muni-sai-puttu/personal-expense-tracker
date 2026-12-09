from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from .services import find_duplicate_expense
from .forms import ExpenseForm
from .models import Expense

@login_required
def add_expense(request):

    duplicate = None

    if request.method == 'POST':
        form = ExpenseForm(request.POST)

        if form.is_valid():
            expense = form.save(commit=False)

            expense.user = request.user

            duplicate = find_duplicate_expense(expense)

            if (duplicate is None or request.POST.get('confirm_duplicate') == 'yes'):

                expense.save()

                return redirect('expense_list')

    else:
        form = ExpenseForm()

    return render(
        request,
        'expenses/expense_form.html',
        {
            'form': form,
            'duplicate': duplicate
        }
    )

@login_required
def expense_list(request):

    expenses = Expense.objects.filter(
        user=request.user
    )

    return render(
        request,
        'expenses/expense_list.html',
        {'expenses': expenses}
    )

@login_required
def edit_expense(request, expense_id):

    expense = get_object_or_404(
        Expense,
        id=expense_id,
        user=request.user
    )

    duplicate = None

    if request.method == 'POST':

        form = ExpenseForm(
            request.POST,
            instance=expense
        )

        if form.is_valid():

            updated_expense = form.save(commit=False)

            duplicate = find_duplicate_expense(
                updated_expense
            )

            if (
                duplicate is None
                or request.POST.get('confirm_duplicate') == 'yes'
            ):
                updated_expense.save()

                return redirect('expense_list')

    else:
        form = ExpenseForm(instance=expense)

    return render(
        request,
        'expenses/expense_form.html',
        {
            'form': form,
            'duplicate': duplicate
        }
    )


@login_required
@require_http_methods(['GET', 'POST'])
def delete_expense(request, expense_id):

    expense = get_object_or_404(
        Expense,
        id=expense_id,
        user=request.user
    )

    if request.method == 'POST':

        expense.delete()

        return redirect('expense_list')

    return render(
        request,
        'expenses/expense_confirm_delete.html',
        {'expense': expense}
    )