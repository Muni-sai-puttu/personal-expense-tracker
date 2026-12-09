from django.db import models


class ExpenseCategory(models.TextChoices):
    FOOD = 'Food', 'Food'
    TRAVEL = 'Travel', 'Travel'
    SHOPPING = 'Shopping', 'Shopping'
    BILLS = 'Bills', 'Bills'
    ENTERTAINMENT = 'Entertainment', 'Entertainment'
    OTHERS = 'Others', 'Others'