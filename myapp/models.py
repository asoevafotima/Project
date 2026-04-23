from django.db import models
from accounts.models import User, Account
# Create your models here.


class Transaction(models.Model):
    account_1 = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='account_1')
    account_2 = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='account_2')
    amount = models.IntegerField()
    created_at = models.DateTimeField()
    type = models.CharField()
    description = models.CharField()
    current_balance_account1 = models.IntegerField()
    current_balance_account2 = models.IntegerField()


class Card(models.Model):
    card_num = models.IntegerField()
    balance = models.IntegerField()
    account_id = models.ForeignKey(Account, on_delete=models.CASCADE)

class Deposit(models.Model):
    card_id = models.ForeignKey(Card, on_delete=models.CASCADE)
    amount = models.IntegerField()
    procent = models.IntegerField()

class Credit(models.Model):
    card_id = models.ForeignKey(Card, on_delete=models.CASCADE)
    amount = models.IntegerField()
    procent = models.IntegerField()