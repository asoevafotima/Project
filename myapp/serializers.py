from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import Transaction, Card, Deposit, Credit
from accounts.models import Account


class CardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Card
        fields = ('id', 'card_num', 'balance', 'account_id')
        read_only_fields = ('balance', 'card_num')  


class CardTopUpSerializer(serializers.Serializer):
    amount = serializers.IntegerField(min_value=1)


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = '__all__'
        read_only_fields = ('created_at', 'current_balance_account1', 'current_balance_account2', 'account_1', 'type', 'description')

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than zero.")
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        if not request:
            return attrs
            
        account = Account.objects.get(user_id=request.user)
        
        if attrs['account_2'] == account:
            raise serializers.ValidationError("You cannot transfer to yourself.")
        
        if account.balance < attrs['amount']:
            raise serializers.ValidationError(
                f"Insufficient funds. Your balance: {account.balance}"
            )
        return attrs


class DepositSerializer(serializers.ModelSerializer):
    earned_interest = serializers.SerializerMethodField()

    class Meta:
        model = Deposit
        fields = ('id', 'card_id', 'amount', 'procent', 'earned_interest')
        read_only_fields = ('earned_interest',)

    def get_earned_interest(self, obj):
        return int(obj.amount * obj.procent / 100)

    def validate_amount(self, value):
        if value < 1000:
            raise serializers.ValidationError("Minimum deposit amount is 1000.")
        return value

    def validate_procent(self, value):
        if not (1 <= value <= 30):
            raise serializers.ValidationError("Deposit rate must be between 1 and 30.")
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        if not request:
            return attrs
            
        account = Account.objects.get(user_id=request.user)
        card = attrs['card_id']
        
        if card.account_id != account:
            raise serializers.ValidationError("This card does not belong to you.")
        
        return attrs


class CreditSerializer(serializers.ModelSerializer):
    monthly_payment = serializers.SerializerMethodField()
    total_payment = serializers.SerializerMethodField()

    class Meta:
        model = Credit
        fields = ('id', 'card_id', 'amount', 'procent', 'monthly_payment', 'total_payment')

    def get_monthly_payment(self, obj):
        return int(obj.amount * (1 + obj.procent / 100) / 12)

    def get_total_payment(self, obj):
        return int(obj.amount * (1 + obj.procent / 100))

    def validate_amount(self, value):
        if value < 5000:
            raise serializers.ValidationError("Minimum credit amount is 5000.")
        if value > 10_000_000:
            raise serializers.ValidationError("Maximum credit amount is 10,000,000.")
        return value

    def validate_procent(self, value):
        if not (5 <= value <= 50):
            raise serializers.ValidationError("Credit rate must be between 5 and 50.")
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        if not request:
            return attrs
            
        account = Account.objects.get(user_id=request.user)
        card = attrs['card_id']
        
        if card.account_id != account:
            raise serializers.ValidationError("This card does not belong to you.")
        
        if Credit.objects.filter(card_id__account_id=account).count() >= 3:
            raise serializers.ValidationError("You cannot have more than 3 active credits.")
        return attrs
    
class CardTransferSerializer(serializers.Serializer):
    to_card_id = serializers.IntegerField()
    amount = serializers.IntegerField(min_value=1)
    
    def validate_to_card_id(self, value):
        try:
            card = Card.objects.get(pk=value)
        except Card.DoesNotExist:
            raise serializers.ValidationError("Target card not found.")
        return value