from datetime import date
from decimal import Decimal
from django.urls import reverse
from django.test import SimpleTestCase, TestCase, Client
from django.contrib.auth import get_user_model
from .services import find_duplicate_expense
from .models import ExpenseCategory, Expense
from .forms import ExpenseForm
from django.db import IntegrityError, transaction


class ExpenseCategoryTests(SimpleTestCase):

    def test_category_count(self):
        self.assertEqual(len(ExpenseCategory), 6)

    def test_category_names(self):
        expected_names = [
            'FOOD',
            'TRAVEL',
            'SHOPPING',
            'BILLS',
            'ENTERTAINMENT',
            'OTHERS'
        ]

        self.assertEqual(
            ExpenseCategory.names,
            expected_names
        )

    def test_category_values(self):
        expected_values = [
            'Food',
            'Travel',
            'Shopping',
            'Bills',
            'Entertainment',
            'Others'
        ]

        self.assertEqual(
            ExpenseCategory.values,
            expected_values
        )

    def test_category_labels(self):
        expected_labels = [
            'Food',
            'Travel',
            'Shopping',
            'Bills',
            'Entertainment',
            'Others'
        ]

        self.assertEqual(
            ExpenseCategory.labels,
            expected_labels
        )

    def test_unique_category_values(self):
        values = ExpenseCategory.values

        self.assertEqual(
            len(values),
            len(set(values))
        )

    def test_invalid_category(self):
        with self.assertRaises(ValueError):
            ExpenseCategory('InvalidCategory')

class ExpenseFormTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='expenseuser',
            password='TestPass@2026!'
        )

        self.valid_data = {
            'title': 'Lunch',
            'amount': '150.75',
            'category': 'Food',
            'expense_date': '2026-12-09',
            'description': 'Lunch at restaurant'
        }

    def test_valid_expense_form(self):
        form = ExpenseForm(data=self.valid_data)

        self.assertTrue(form.is_valid(), form.errors)

    def test_empty_title(self):
        data = {**self.valid_data, 'title': ''}

        form = ExpenseForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn('title', form.errors)

    def test_whitespace_title(self):
        data = {**self.valid_data, 'title': '   '}

        form = ExpenseForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn('title', form.errors)

    def test_invisible_title(self):
        data = {**self.valid_data, 'title': '\u200b'}

        form = ExpenseForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn('title', form.errors)

    def test_title_trimming(self):
        data = {**self.valid_data, 'title': '  Lunch  '}

        form = ExpenseForm(data=data)

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['title'], 'Lunch')

    def test_zero_amount(self):
        data = {**self.valid_data, 'amount': '0'}

        form = ExpenseForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn('amount', form.errors)

    def test_negative_amount(self):
        data = {**self.valid_data, 'amount': '-100'}

        form = ExpenseForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn('amount', form.errors)

    def test_invalid_decimal_places(self):
        data = {**self.valid_data, 'amount': '125.567'}

        form = ExpenseForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn('amount', form.errors)

    def test_minimum_amount(self):
        data = {**self.valid_data, 'amount': '0.01'}

        form = ExpenseForm(data=data)

        self.assertTrue(form.is_valid(), form.errors)

        expense = form.save(commit=False)

        self.assertEqual(expense.amount_paise, 1)

    def test_amount_exceeds_maximum(self):
        data = {**self.valid_data, 'amount': '100000000.00'}

        form = ExpenseForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn('amount', form.errors)

    def test_invalid_category(self):
        data = {**self.valid_data, 'category': 'InvalidCategory'}

        form = ExpenseForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn('category', form.errors)

    def test_invalid_date(self):
        data = {**self.valid_data, 'expense_date': '2026-02-30'}

        form = ExpenseForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn('expense_date', form.errors)

    def test_optional_description(self):
        data = {**self.valid_data, 'description': ''}

        form = ExpenseForm(data=data)

        self.assertTrue(form.is_valid(), form.errors)

    def test_amount_conversion(self):
        form = ExpenseForm(data=self.valid_data)

        self.assertTrue(form.is_valid(), form.errors)

        expense = form.save(commit=False)

        self.assertEqual(expense.amount_paise, 15075)
        self.assertEqual(expense.amount, Decimal('150.75'))
        self.assertIsInstance(expense.amount, Decimal)

    def test_save_without_commit(self):
        form = ExpenseForm(data=self.valid_data)

        self.assertTrue(form.is_valid(), form.errors)

        expense = form.save(commit=False)

        self.assertIsNone(expense.pk)
        self.assertEqual(Expense.objects.count(), 0)

    def test_save_with_commit(self):
        form = ExpenseForm(data=self.valid_data)

        self.assertTrue(form.is_valid(), form.errors)

        form.instance.user = self.user

        expense = form.save()

        self.assertIsNotNone(expense.pk)
        self.assertEqual(Expense.objects.count(), 1)

        saved_expense = Expense.objects.get(pk=expense.pk)

        self.assertEqual(saved_expense.user, self.user)
        self.assertEqual(saved_expense.amount_paise, 15075)

    def test_edit_amount_initialization(self):
        expense = Expense.objects.create(
            user=self.user,
            title='Lunch',
            amount_paise=15075,
            category='Food',
            expense_date=date(2026, 12, 9)
        )

        form = ExpenseForm(instance=expense)

        self.assertEqual(
            form['amount'].value(),
            Decimal('150.75')
        )

    def test_edit_expense_amount(self):
        expense = Expense.objects.create(
            user=self.user,
            title='Lunch',
            amount_paise=15075,
            category='Food',
            expense_date=date(2026, 12, 9)
        )

        data = {**self.valid_data, 'amount': '200.50'}

        form = ExpenseForm(data=data, instance=expense)

        self.assertTrue(form.is_valid(), form.errors)

        form.save()

        expense.refresh_from_db()

        self.assertEqual(expense.amount_paise, 20050)
        self.assertEqual(expense.amount, Decimal('200.50'))
        self.assertEqual(expense.user, self.user)
        self.assertEqual(Expense.objects.count(), 1)

class AddExpenseViewTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='addexpenseuser',
            password='TestPass@2026!'
        )

        self.url = reverse('add_expense')

        self.valid_data = {
            'title': 'Lunch',
            'amount': '150.75',
            'category': 'Food',
            'expense_date': '2026-12-09',
            'description': 'Lunch at restaurant'
        }

    def test_guest_get_request(self):
        response = self.client.get(self.url)

        self.assertRedirects(
            response,
            '/login/?next=/expenses/add/'
        )

    def test_guest_post_request(self):
        response = self.client.post(
            self.url,
            self.valid_data
        )

        self.assertRedirects(
            response,
            '/login/?next=/expenses/add/'
        )

        self.assertEqual(Expense.objects.count(), 0)

    def test_authenticated_get_request(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            'expenses/expense_form.html'
        )

        self.assertIsInstance(
            response.context['form'],
            ExpenseForm
        )

    def test_valid_expense_submission(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.url,
            self.valid_data
        )

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        self.assertEqual(Expense.objects.count(), 1)

        expense = Expense.objects.get()

        self.assertEqual(expense.title, 'Lunch')
        self.assertEqual(expense.category, 'Food')
        self.assertEqual(
            expense.expense_date,
            date(2026, 12, 9)
        )
        self.assertEqual(
            expense.description,
            'Lunch at restaurant'
        )

    def test_expense_ownership(self):
        self.client.force_login(self.user)

        self.client.post(self.url, self.valid_data)

        expense = Expense.objects.get()

        self.assertEqual(expense.user, self.user)

    def test_amount_conversion(self):
        self.client.force_login(self.user)

        self.client.post(self.url, self.valid_data)

        expense = Expense.objects.get()

        self.assertEqual(expense.amount_paise, 15075)

        self.assertEqual(
            expense.amount,
            Decimal('150.75')
        )

    def test_invalid_amount(self):
        self.client.force_login(self.user)

        data = self.valid_data.copy()
        data['amount'] = '0'

        response = self.client.post(self.url, data)

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            'amount',
            response.context['form'].errors
        )
        self.assertEqual(Expense.objects.count(), 0)

    def test_empty_title(self):
        self.client.force_login(self.user)

        data = self.valid_data.copy()
        data['title'] = ''

        response = self.client.post(self.url, data)

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            'title',
            response.context['form'].errors
        )
        self.assertEqual(Expense.objects.count(), 0)

    def test_optional_description(self):
        self.client.force_login(self.user)

        data = self.valid_data.copy()
        data['description'] = ''

        response = self.client.post(self.url, data)

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        expense = Expense.objects.get()

        self.assertEqual(expense.description, '')

    def test_forged_user_id(self):
        self.client.force_login(self.user)

        other_user = get_user_model().objects.create_user(
            username='otherexpenseuser',
            password='TestPass@2026!'
        )

        data = self.valid_data.copy()
        data['user'] = other_user.pk

        response = self.client.post(self.url, data)

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        expense = Expense.objects.get()

        self.assertEqual(expense.user, self.user)
        self.assertNotEqual(expense.user, other_user)

    def test_missing_csrf_token(self):
        client = Client(enforce_csrf_checks=True)

        client.force_login(self.user)

        response = client.post(
            self.url,
            self.valid_data
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Expense.objects.count(), 0)

    def test_valid_csrf_token(self):
        client = Client(enforce_csrf_checks=True)

        client.force_login(self.user)

        client.get(self.url)

        csrf_token = client.cookies['csrftoken'].value

        data = self.valid_data.copy()
        data['csrfmiddlewaretoken'] = csrf_token

        response = client.post(self.url, data)

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        self.assertEqual(Expense.objects.count(), 1)

class ExpenseListViewTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='listuser',
            password='TestPass@2026!'
        )

        self.other_user = get_user_model().objects.create_user(
            username='otherlistuser',
            password='TestPass@2026!'
        )

        self.url = reverse('expense_list')

        self.older_expense = Expense.objects.create(
            user=self.user,
            title='Lunch',
            amount_paise=15075,
            category='Food',
            expense_date=date(2026, 12, 7),
            description='Lunch at restaurant'
        )

        self.newer_expense = Expense.objects.create(
            user=self.user,
            title='Dinner',
            amount_paise=35000,
            category='Food',
            expense_date=date(2026, 12, 9),
            description='Dinner at restaurant'
        )

        self.other_expense = Expense.objects.create(
            user=self.other_user,
            title='Shopping',
            amount_paise=150000,
            category='Shopping',
            expense_date=date(2026, 12, 8)
        )

    def test_guest_access(self):
        response = self.client.get(self.url)

        self.assertRedirects(
            response,
            '/login/?next=/expenses/'
        )

    def test_authenticated_access(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            'expenses/expense_list.html'
        )

    def test_user_expenses_displayed(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertContains(response, 'Lunch')
        self.assertContains(response, 'Dinner')

        self.assertEqual(
            response.context['expenses'].count(),
            2
        )

    def test_other_user_expenses_hidden(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertNotContains(response, 'Shopping')

        self.assertNotIn(
            self.other_expense,
            response.context['expenses']
        )

    def test_other_user_expense_isolation(self):
        self.client.force_login(self.other_user)

        response = self.client.get(self.url)

        self.assertContains(response, 'Shopping')
        self.assertNotContains(response, 'Lunch')
        self.assertNotContains(response, 'Dinner')

        self.assertEqual(
            list(response.context['expenses']),
            [self.other_expense]
        )

    def test_expenses_ordered_by_date(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(
            list(response.context['expenses']),
            [
                self.newer_expense,
                self.older_expense
            ]
        )

    def test_same_date_ordering(self):
        latest_expense = Expense.objects.create(
            user=self.user,
            title='Coffee',
            amount_paise=5000,
            category='Food',
            expense_date=date(2026, 12, 9)
        )

        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(
            list(response.context['expenses']),
            [
                latest_expense,
                self.newer_expense,
                self.older_expense
            ]
        )

    def test_amount_display(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertContains(response, '₹150.75')
        self.assertContains(response, '₹350.00')

    def test_empty_expense_list(self):
        empty_user = get_user_model().objects.create_user(
            username='emptylistuser',
            password='TestPass@2026!'
        )

        self.client.force_login(empty_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            'No expenses recorded yet.'
        )

        self.assertEqual(
            response.context['expenses'].count(),
            0
        )

    def test_navigation_links(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertContains(response, '+ Add Expense')
        self.assertContains(response, 'Back to Home')

        self.assertContains(
            response,
            f'href="{reverse("add_expense")}"'
        )

        self.assertContains(
            response,
            f'href="{reverse("home")}"'
        )
class EditExpenseViewTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='edituser',
            password='TestPass@2026!'
        )

        self.other_user = get_user_model().objects.create_user(
            username='otheredituser',
            password='TestPass@2026!'
        )

        self.expense = Expense.objects.create(
            user=self.user,
            title='Dinner',
            amount_paise=35000,
            category='Food',
            expense_date=date(2026, 12, 9),
            description='Dinner at restaurant'
        )

        self.url = reverse(
            'edit_expense',
            args=[self.expense.pk]
        )

        self.valid_data = {
            'title': 'Family Dinner',
            'amount': '450.75',
            'category': 'Food',
            'expense_date': '2026-12-08',
            'description': 'Dinner with family'
        }

    def test_guest_get_request(self):
        response = self.client.get(self.url)

        self.assertRedirects(
            response,
            f'/login/?next={self.url}'
        )

    def test_guest_post_request(self):
        response = self.client.post(
            self.url,
            self.valid_data
        )

        self.assertRedirects(
            response,
            f'/login/?next={self.url}'
        )

        self.expense.refresh_from_db()

        self.assertEqual(self.expense.amount_paise, 35000)

    def test_authenticated_get_request(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            'expenses/expense_form.html'
        )

    def test_existing_values_populated(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        form = response.context['form']

        self.assertEqual(form.instance.pk, self.expense.pk)
        self.assertEqual(form['title'].value(), 'Dinner')
        self.assertEqual(
            form['amount'].value(),
            Decimal('350.00')
        )
        self.assertEqual(form['category'].value(), 'Food')
        self.assertEqual(
            form['expense_date'].value(),
            date(2026, 12, 9)
        )
        self.assertEqual(
            form['description'].value(),
            'Dinner at restaurant'
        )

    def test_date_input_format(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        date_widget = str(
            response.context['form']['expense_date']
        )

        self.assertIn('type="date"', date_widget)
        self.assertIn('value="2026-12-09"', date_widget)

    def test_valid_expense_update(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.url,
            self.valid_data
        )

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        self.expense.refresh_from_db()

        self.assertEqual(self.expense.title, 'Family Dinner')
        self.assertEqual(self.expense.amount_paise, 45075)
        self.assertEqual(
            self.expense.amount,
            Decimal('450.75')
        )
        self.assertEqual(self.expense.category, 'Food')
        self.assertEqual(
            self.expense.expense_date,
            date(2026, 12, 8)
        )
        self.assertEqual(
            self.expense.description,
            'Dinner with family'
        )

    def test_expense_identity_preserved(self):
        self.client.force_login(self.user)

        original_id = self.expense.pk
        original_created_at = self.expense.created_at

        self.client.post(self.url, self.valid_data)

        self.expense.refresh_from_db()

        self.assertEqual(self.expense.pk, original_id)
        self.assertEqual(self.expense.user, self.user)
        self.assertEqual(
            self.expense.created_at,
            original_created_at
        )
        self.assertEqual(Expense.objects.count(), 1)

    def test_invalid_amount(self):
        self.client.force_login(self.user)

        data = self.valid_data.copy()
        data['amount'] = '-100'

        response = self.client.post(self.url, data)

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            'amount',
            response.context['form'].errors
        )

        self.expense.refresh_from_db()

        self.assertEqual(self.expense.amount_paise, 35000)
        self.assertEqual(self.expense.title, 'Dinner')

    def test_empty_title(self):
        self.client.force_login(self.user)

        data = self.valid_data.copy()
        data['title'] = ''

        response = self.client.post(self.url, data)

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            'title',
            response.context['form'].errors
        )

        self.expense.refresh_from_db()

        self.assertEqual(self.expense.title, 'Dinner')
        self.assertEqual(self.expense.amount_paise, 35000)

    def test_other_user_get_request(self):
        self.client.force_login(self.other_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_other_user_post_request(self):
        self.client.force_login(self.other_user)

        response = self.client.post(
            self.url,
            self.valid_data
        )

        self.assertEqual(response.status_code, 404)

        self.expense.refresh_from_db()

        self.assertEqual(self.expense.title, 'Dinner')
        self.assertEqual(self.expense.amount_paise, 35000)
        self.assertEqual(self.expense.user, self.user)

    def test_nonexistent_expense(self):
        self.client.force_login(self.user)

        url = reverse(
            'edit_expense',
            args=[self.expense.pk + 999]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    def test_forged_user_id(self):
        self.client.force_login(self.user)

        data = self.valid_data.copy()
        data['user'] = self.other_user.pk

        response = self.client.post(self.url, data)

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        self.expense.refresh_from_db()

        self.assertEqual(self.expense.user, self.user)
        self.assertEqual(self.expense.amount_paise, 45075)

    def test_missing_csrf_token(self):
        client = Client(enforce_csrf_checks=True)

        client.force_login(self.user)

        response = client.post(
            self.url,
            self.valid_data
        )

        self.assertEqual(response.status_code, 403)

        self.expense.refresh_from_db()

        self.assertEqual(self.expense.amount_paise, 35000)

    def test_valid_csrf_token(self):
        client = Client(enforce_csrf_checks=True)

        client.force_login(self.user)

        client.get(self.url)

        csrf_token = client.cookies['csrftoken'].value

        data = self.valid_data.copy()
        data['csrfmiddlewaretoken'] = csrf_token

        response = client.post(self.url, data)

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        self.expense.refresh_from_db()

        self.assertEqual(self.expense.amount_paise, 45075)

class DeleteExpenseViewTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='deleteuser',
            password='TestPass@2026!'
        )

        self.other_user = get_user_model().objects.create_user(
            username='otherdeleteuser',
            password='TestPass@2026!'
        )

        self.expense = Expense.objects.create(
            user=self.user,
            title='Dinner',
            amount_paise=45000,
            category='Food',
            expense_date=date(2026, 12, 9),
            description='Dinner with friends'
        )

        self.second_expense = Expense.objects.create(
            user=self.user,
            title='Bus Ticket',
            amount_paise=6000,
            category='Travel',
            expense_date=date(2026, 12, 8)
        )

        self.other_expense = Expense.objects.create(
            user=self.other_user,
            title='Shopping',
            amount_paise=100000,
            category='Shopping',
            expense_date=date(2026, 12, 9)
        )

        self.url = reverse(
            'delete_expense',
            args=[self.expense.pk]
        )

    def test_guest_get_request(self):
        response = self.client.get(self.url)

        self.assertRedirects(
            response,
            f'/login/?next={self.url}'
        )

        self.assertEqual(Expense.objects.count(), 3)

    def test_guest_post_request(self):
        response = self.client.post(self.url)

        self.assertRedirects(
            response,
            f'/login/?next={self.url}'
        )

        self.assertTrue(
            Expense.objects.filter(
                pk=self.expense.pk
            ).exists()
        )

        self.assertEqual(Expense.objects.count(), 3)

    def test_confirmation_page(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            'expenses/expense_confirm_delete.html'
        )

        self.assertEqual(
            response.context['expense'],
            self.expense
        )

    def test_confirmation_details(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertContains(response, 'Dinner')
        self.assertContains(response, '450.00')
        self.assertContains(response, 'Food')
        self.assertContains(response, '09 Dec 2026')
        self.assertContains(response, 'Dinner with friends')
        self.assertContains(response, 'Confirm Delete')

        self.assertContains(
            response,
            'This action cannot be undone.'
        )

    def test_get_does_not_delete_expense(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            Expense.objects.filter(
                pk=self.expense.pk
            ).exists()
        )

        self.assertEqual(Expense.objects.count(), 3)

    def test_cancel_navigation(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertContains(response, 'Cancel')

        self.assertContains(
            response,
            f'href="{reverse("expense_list")}"'
        )

        response = self.client.get(
            reverse('expense_list')
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            Expense.objects.filter(
                pk=self.expense.pk
            ).exists()
        )

        self.assertEqual(Expense.objects.count(), 3)

    def test_valid_expense_deletion(self):
        self.client.force_login(self.user)

        response = self.client.post(self.url)

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        self.assertFalse(
            Expense.objects.filter(
                pk=self.expense.pk
            ).exists()
        )

        self.assertEqual(Expense.objects.count(), 2)

    def test_other_expenses_preserved(self):
        self.client.force_login(self.user)

        response = self.client.post(self.url)

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        self.assertTrue(
            Expense.objects.filter(
                pk=self.second_expense.pk,
                user=self.user,
                amount_paise=6000
            ).exists()
        )

        self.assertTrue(
            Expense.objects.filter(
                pk=self.other_expense.pk,
                user=self.other_user,
                amount_paise=100000
            ).exists()
        )

        self.assertEqual(Expense.objects.count(), 2)

    def test_other_user_get_request(self):
        self.client.force_login(self.other_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(Expense.objects.count(), 3)

    def test_other_user_post_request(self):
        self.client.force_login(self.other_user)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Expense.objects.filter(
                pk=self.expense.pk,
                user=self.user
            ).exists()
        )

        self.assertEqual(Expense.objects.count(), 3)

    def test_nonexistent_expense(self):
        self.client.force_login(self.user)

        url = reverse(
            'delete_expense',
            args=[self.expense.pk + 999]
        )

        get_response = self.client.get(url)
        post_response = self.client.post(url)

        self.assertEqual(get_response.status_code, 404)
        self.assertEqual(post_response.status_code, 404)
        self.assertEqual(Expense.objects.count(), 3)

    def test_unsupported_http_methods(self):
        self.client.force_login(self.user)

        for method in ['PUT', 'PATCH', 'DELETE']:

            with self.subTest(method=method):

                response = self.client.generic(
                    method,
                    self.url
                )

                self.assertEqual(response.status_code, 405)

        self.assertEqual(Expense.objects.count(), 3)

    def test_missing_csrf_token(self):
        client = Client(enforce_csrf_checks=True)

        client.force_login(self.user)

        response = client.post(self.url)

        self.assertEqual(response.status_code, 403)

        self.assertTrue(
            Expense.objects.filter(
                pk=self.expense.pk
            ).exists()
        )

        self.assertEqual(Expense.objects.count(), 3)

    def test_valid_csrf_token(self):
        client = Client(enforce_csrf_checks=True)

        client.force_login(self.user)

        client.get(self.url)

        csrf_token = client.cookies['csrftoken'].value

        response = client.post(
            self.url,
            {'csrfmiddlewaretoken': csrf_token}
        )

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        self.assertFalse(
            Expense.objects.filter(
                pk=self.expense.pk
            ).exists()
        )

        self.assertEqual(Expense.objects.count(), 2)

    def test_delete_navigation_links(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse('expense_list')
        )

        self.assertContains(response, self.url)

        self.assertContains(
            response,
            reverse(
                'delete_expense',
                args=[self.second_expense.pk]
            )
        )

        self.assertNotContains(
            response,
            reverse(
                'delete_expense',
                args=[self.other_expense.pk]
            )
        )

class DuplicateExpenseServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = get_user_model().objects.create_user(
            username='duplicateuser',
            password='TestPass@2026!'
        )

        cls.other_user = get_user_model().objects.create_user(
            username='otherduplicateuser',
            password='TestPass@2026!'
        )

        cls.existing_expense = Expense.objects.create(
            user=cls.user,
            title='Lunch',
            amount_paise=15000,
            category='Food',
            expense_date=date(2026, 12, 9),
            description='Lunch at restaurant'
        )

    def create_candidate(self, **kwargs):

        data = {
            'user': self.user,
            'title': 'Lunch',
            'amount_paise': 15000,
            'category': 'Food',
            'expense_date': date(2026, 12, 9),
            'description': 'Lunch at restaurant'
        }

        data.update(kwargs)

        return Expense(**data)

    def test_exact_duplicate(self):

        candidate = self.create_candidate()

        duplicate = find_duplicate_expense(candidate)

        self.assertEqual(
            duplicate,
            self.existing_expense
        )

    def test_case_insensitive_title(self):

        candidate = self.create_candidate(
            title='LUNCH'
        )

        self.assertEqual(
            find_duplicate_expense(candidate),
            self.existing_expense
        )

    def test_title_whitespace(self):

        candidate = self.create_candidate(
            title='  Lunch  '
        )

        self.assertEqual(
            find_duplicate_expense(candidate),
            self.existing_expense
        )

    def test_different_title(self):

        candidate = self.create_candidate(
            title='Dinner'
        )

        self.assertIsNone(
            find_duplicate_expense(candidate)
        )

    def test_different_amount(self):

        candidate = self.create_candidate(
            amount_paise=15001
        )

        self.assertIsNone(
            find_duplicate_expense(candidate)
        )

    def test_different_date(self):

        candidate = self.create_candidate(
            expense_date=date(2026, 12, 8)
        )

        self.assertIsNone(
            find_duplicate_expense(candidate)
        )

    def test_different_category(self):

        candidate = self.create_candidate(
            category='Others'
        )

        self.assertEqual(
            find_duplicate_expense(candidate),
            self.existing_expense
        )

    def test_different_description(self):

        candidate = self.create_candidate(
            description='Different description'
        )

        self.assertEqual(
            find_duplicate_expense(candidate),
            self.existing_expense
        )

    def test_other_user_expense_ignored(self):

        candidate = self.create_candidate(
            user=self.other_user
        )

        self.assertIsNone(
            find_duplicate_expense(candidate)
        )

    def test_current_expense_excluded(self):

        self.assertIsNone(
            find_duplicate_expense(
                self.existing_expense
            )
        )

class AddExpenseDuplicateTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = get_user_model().objects.create_user(
            username='addduplicateuser',
            password='TestPass@2026!'
        )

        cls.other_user = get_user_model().objects.create_user(
            username='otheraddduplicateuser',
            password='TestPass@2026!'
        )

        cls.existing_expense = Expense.objects.create(
            user=cls.user,
            title='Lunch',
            amount_paise=15000,
            category='Food',
            expense_date=date(2026, 12, 9),
            description='Lunch at restaurant'
        )

    def setUp(self):

        self.client.force_login(self.user)

        self.url = reverse('add_expense')

        self.valid_data = {
            'title': 'Lunch',
            'amount': '150.00',
            'category': 'Food',
            'expense_date': '2026-12-09',
            'description': 'Lunch at restaurant'
        }

    def test_duplicate_warning(self):

        response = self.client.post(
            self.url,
            self.valid_data
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context['duplicate'],
            self.existing_expense
        )

        self.assertContains(
            response,
            'Possible Duplicate Expense'
        )

        self.assertContains(
            response,
            'Save Anyway'
        )

    def test_unconfirmed_duplicate_not_saved(self):

        self.client.post(
            self.url,
            self.valid_data
        )

        self.assertEqual(
            Expense.objects.count(),
            1
        )

    def test_confirmed_duplicate_saved(self):

        data = self.valid_data.copy()

        data['confirm_duplicate'] = 'yes'

        response = self.client.post(
            self.url,
            data
        )

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        self.assertEqual(
            Expense.objects.filter(
                user=self.user
            ).count(),
            2
        )

    def test_nonduplicate_saved_normally(self):

        data = self.valid_data.copy()

        data['amount'] = '200.00'

        response = self.client.post(
            self.url,
            data
        )

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        self.assertTrue(
            Expense.objects.filter(
                user=self.user,
                amount_paise=20000
            ).exists()
        )

    def test_other_user_duplicate_allowed(self):

        self.client.force_login(self.other_user)

        response = self.client.post(
            self.url,
            self.valid_data
        )

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        self.assertEqual(
            Expense.objects.filter(
                user=self.other_user
            ).count(),
            1
        )

class EditExpenseDuplicateTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = get_user_model().objects.create_user(
            username='editduplicateuser',
            password='TestPass@2026!'
        )

        cls.existing_expense = Expense.objects.create(
            user=cls.user,
            title='Lunch',
            amount_paise=15000,
            category='Food',
            expense_date=date(2026, 12, 9),
            description='Lunch at restaurant'
        )

        cls.target_expense = Expense.objects.create(
            user=cls.user,
            title='Dinner',
            amount_paise=30000,
            category='Food',
            expense_date=date(2026, 12, 9),
            description='Dinner at restaurant'
        )

    def setUp(self):

        self.client.force_login(self.user)

        self.url = reverse(
            'edit_expense',
            args=[self.target_expense.pk]
        )

        self.valid_data = {
            'title': 'Lunch',
            'amount': '150.00',
            'category': 'Food',
            'expense_date': '2026-12-09',
            'description': 'Lunch at restaurant'
        }

    def test_duplicate_edit_warning(self):

        response = self.client.post(
            self.url,
            self.valid_data
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context['duplicate'],
            self.existing_expense
        )

        self.assertContains(
            response,
            'Possible Duplicate Expense'
        )

        self.assertContains(
            response,
            'Save Anyway'
        )

    def test_unconfirmed_edit_not_saved(self):

        self.client.post(
            self.url,
            self.valid_data
        )

        self.target_expense.refresh_from_db()

        self.assertEqual(
            self.target_expense.title,
            'Dinner'
        )

        self.assertEqual(
            self.target_expense.amount_paise,
            30000
        )

        self.assertEqual(
            Expense.objects.count(),
            2
        )

    def test_confirmed_duplicate_edit(self):

        data = self.valid_data.copy()

        data['confirm_duplicate'] = 'yes'

        response = self.client.post(
            self.url,
            data
        )

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        self.target_expense.refresh_from_db()

        self.assertEqual(
            self.target_expense.title,
            'Lunch'
        )

        self.assertEqual(
            self.target_expense.amount_paise,
            15000
        )

        self.assertEqual(
            self.target_expense.user,
            self.user
        )

        self.assertEqual(
            Expense.objects.count(),
            2
        )

    def test_unchanged_expense_not_duplicate(self):

        data = {
            'title': 'Dinner',
            'amount': '300.00',
            'category': 'Food',
            'expense_date': '2026-12-09',
            'description': 'Dinner at restaurant'
        }

        response = self.client.post(
            self.url,
            data
        )

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        self.assertEqual(
            Expense.objects.count(),
            2
        )

    def test_nonduplicate_edit_saved_normally(self):

        data = self.valid_data.copy()

        data['title'] = 'Breakfast'
        data['amount'] = '100.00'

        response = self.client.post(
            self.url,
            data
        )

        self.assertRedirects(
            response,
            reverse('expense_list')
        )

        self.target_expense.refresh_from_db()

        self.assertEqual(
            self.target_expense.title,
            'Breakfast'
        )

        self.assertEqual(
            self.target_expense.amount_paise,
            10000
        )

        self.assertEqual(
            Expense.objects.count(),
            2
        )

class ExpenseModelTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = get_user_model().objects.create_user(
            username='modeltestuser',
            password='TestPass@2026!'
        )

    def create_expense(self, **kwargs):

        data = {
            'user': self.user,
            'title': 'Lunch',
            'amount_paise': 15075,
            'category': 'Food',
            'expense_date': date(2026, 12, 9),
            'description': 'Lunch at restaurant'
        }

        data.update(kwargs)

        return Expense.objects.create(**data)

    def test_valid_expense_creation(self):

        expense = self.create_expense()

        self.assertIsNotNone(expense.pk)

        self.assertEqual(
            Expense.objects.count(),
            1
        )

        self.assertEqual(
            expense.title,
            'Lunch'
        )

    def test_decimal_amount_conversion(self):

        expense = self.create_expense(
            amount_paise=15075
        )

        self.assertEqual(
            expense.amount,
            Decimal('150.75')
        )

        self.assertIsInstance(
            expense.amount,
            Decimal
        )

    def test_minimum_amount_conversion(self):

        expense = self.create_expense(
            amount_paise=1
        )

        self.assertEqual(
            expense.amount,
            Decimal('0.01')
        )

    def test_string_representation(self):

        expense = self.create_expense()

        self.assertEqual(
            str(expense),
            'Lunch'
        )

    def test_zero_amount_constraint(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                self.create_expense(
                    amount_paise=0
                )

        self.assertEqual(
            Expense.objects.count(),
            0
        )

    def test_negative_amount_constraint(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                self.create_expense(
                    amount_paise=-100
                )

        self.assertEqual(
            Expense.objects.count(),
            0
        )

    def test_invalid_category_constraint(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                self.create_expense(
                    category='Invalid'
                )

        self.assertEqual(
            Expense.objects.count(),
            0
        )

    def test_empty_category_constraint(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                self.create_expense(
                    category=''
                )

        self.assertEqual(
            Expense.objects.count(),
            0
        )

    def test_expense_user_relationship(self):

        expense = self.create_expense()

        self.assertEqual(
            expense.user,
            self.user
        )

        self.assertEqual(
            expense.user_id,
            self.user.pk
        )

    def test_user_deletion_cascades_expenses(self):

        self.create_expense()

        self.create_expense(
            title='Dinner',
            amount_paise=30000
        )

        self.assertEqual(
            Expense.objects.count(),
            2
        )

        self.user.delete()

        self.assertEqual(
            Expense.objects.count(),
            0
        )