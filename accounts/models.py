from django.db import models
from django.contrib.auth.models import AbstractUser
# Create your models here.

class User(AbstractUser):
    phone_number = models.IntegerField()


class Account(models.Model):
    user_id = models.OneToOneField(User, on_delete=models.CASCADE)
    first_name = models.CharField(max_length=100, blank=True, default='')
    last_name = models.CharField(max_length=100, blank=True, default='')
    passport_id = models.IntegerField(default=0) 
    balance = models.IntegerField(default=0)

    def __str__(self):
        return str(self.user_id)

