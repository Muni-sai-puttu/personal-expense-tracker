from django.test import SimpleTestCase
from .models import ExpenseCategory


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