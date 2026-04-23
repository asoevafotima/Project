from rest_framework import generics, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, NotFound, ValidationError
from django.utils import timezone
from django.db import transaction
from .models import Transaction, Card, Deposit, Credit
from .serializers import TransactionSerializer, CardSerializer, CardTopUpSerializer, DepositSerializer, CreditSerializer, CardTransferSerializer
from accounts.models import Account
import random


def get_user_account(request):
    try:
        return Account.objects.get(user_id=request.user)
    except Account.DoesNotExist:
        raise NotFound("Account not found.")


def get_own_card(pk, account):
    try:
        card = Card.objects.get(pk=pk)
    except Card.DoesNotExist:
        raise NotFound("Card not found.")
    if card.account_id != account:
        raise PermissionDenied("This card does not belong to you.")
    return card


def get_card_by_id(card_id):
    try:
        return Card.objects.get(pk=card_id)
    except Card.DoesNotExist:
        raise NotFound("Card not found.")


class CardListCreateView(generics.ListCreateAPIView):
    serializer_class = CardSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return Card.objects.filter(account_id=get_user_account(self.request))

    def perform_create(self, serializer):
        account = get_user_account(self.request)
        if Card.objects.filter(account_id=account).count() >= 5:
            raise ValidationError("You cannot have more than 5 cards.")
        
        card_num = random.randint(1000000000000000, 9999999999999999)
        
        serializer.save(
            account_id=account,
            balance=0,
            card_num=card_num
        )


class CardDetailView(generics.RetrieveDestroyAPIView):
    serializer_class = CardSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_object(self):
        return get_own_card(self.kwargs['pk'], get_user_account(self.request))


class CardBalanceView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, pk):
        card = get_own_card(pk, get_user_account(request))
        return Response({"card_id": card.id, "balance": card.balance})


class CardTopUpView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @transaction.atomic
    def post(self, request, pk):
        account = get_user_account(request)
        card = get_own_card(pk, account)
        serializer = CardTopUpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        amount = serializer.validated_data['amount']

        card.balance += amount
        account.balance += amount
        card.save()
        account.save()

        return Response({
            "message": f"Card topped up by {amount}.",
            "card_balance": card.balance,
            "account_balance": account.balance,
        })


class CardTransferView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @transaction.atomic
    def post(self, request, pk):
        account = get_user_account(request)
        from_card = get_own_card(pk, account)
        
        serializer = CardTransferSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        to_card_id = serializer.validated_data['to_card_id']
        amount = serializer.validated_data['amount']
        
        if from_card.pk == to_card_id:
            raise ValidationError("Cannot transfer to the same card.")
        
        if from_card.balance < amount:
            raise ValidationError(f"Insufficient funds. Balance: {from_card.balance}")

        to_card = Card.objects.get(pk=to_card_id)

        from_card.balance -= amount
        to_card.balance += amount
        from_card.save()
        to_card.save()

        Transaction.objects.create(
            account_1=account,
            account_2=to_card.account_id,
            amount=amount,
            created_at=timezone.now(),
            type='card_transfer',
            description=f"Transfer from card {from_card.id} to card {to_card.id}",
            current_balance_account1=from_card.balance,
            current_balance_account2=to_card.balance,
        )

        return Response({
            "message": f"Transferred {amount} from card {from_card.id} to card {to_card.id}.",
            "from_card_balance": from_card.balance,
            "to_card_balance": to_card.balance,
        })

class TransactionListView(generics.ListAPIView):
    serializer_class = TransactionSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        account = get_user_account(self.request)
        return Transaction.objects.filter(account_1=account) | Transaction.objects.filter(account_2=account)


class TransactionSentView(generics.ListAPIView):
    serializer_class = TransactionSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return Transaction.objects.filter(account_1=get_user_account(self.request))


class TransactionReceivedView(generics.ListAPIView):
    serializer_class = TransactionSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return Transaction.objects.filter(account_2=get_user_account(self.request))


class TransactionCreateView(generics.CreateAPIView):
    serializer_class = TransactionSerializer
    permission_classes = (permissions.IsAuthenticated,)

    @transaction.atomic
    def perform_create(self, serializer):
        account = get_user_account(self.request)
        to_account = serializer.validated_data['account_2']
        amount = serializer.validated_data['amount']

        if to_account == account:
            raise ValidationError("You cannot transfer to yourself.")
        
        if account.balance < amount:
            raise ValidationError(f"Insufficient funds. Balance: {account.balance}")

        account.balance -= amount
        to_account.balance += amount
        account.save()
        to_account.save()

        serializer.save(
            account_1=account,
            type='transfer',
            created_at=timezone.now(),
            current_balance_account1=account.balance,
            current_balance_account2=to_account.balance,
        )


class TransactionDetailView(generics.RetrieveAPIView):
    serializer_class = TransactionSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_object(self):
        account = get_user_account(self.request)
        try:
            t = Transaction.objects.get(pk=self.kwargs['pk'])
        except Transaction.DoesNotExist:
            raise NotFound("Transaction not found.")
        if t.account_1 != account and t.account_2 != account:
            raise PermissionDenied("You do not have access to this transaction.")
        return t


class DepositListCreateView(generics.ListCreateAPIView):
    serializer_class = DepositSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        cards = Card.objects.filter(account_id=get_user_account(self.request))
        return Deposit.objects.filter(card_id__in=cards)

    @transaction.atomic
    def perform_create(self, serializer):
        card = serializer.validated_data['card_id']
        amount = serializer.validated_data['amount']
        
        if card.balance < amount:
            raise ValidationError(f"Insufficient funds on card. Balance: {card.balance}")
        
        card.balance -= amount
        card.save()
        
        serializer.save()


class DepositDetailView(generics.RetrieveDestroyAPIView):
    serializer_class = DepositSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_object(self):
        account = get_user_account(self.request)
        try:
            deposit = Deposit.objects.get(pk=self.kwargs['pk'])
        except Deposit.DoesNotExist:
            raise NotFound("Deposit not found.")
        if deposit.card_id.account_id != account:
            raise PermissionDenied("This deposit does not belong to you.")
        return deposit

    @transaction.atomic
    def perform_destroy(self, instance):
        payout = instance.amount + int(instance.amount * instance.procent / 100)
        instance.card_id.balance += payout
        instance.card_id.save()
        instance.delete()


class CreditListCreateView(generics.ListCreateAPIView):
    serializer_class = CreditSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        cards = Card.objects.filter(account_id=get_user_account(self.request))
        return Credit.objects.filter(card_id__in=cards)

    @transaction.atomic
    def perform_create(self, serializer):
        card = serializer.validated_data['card_id']
        amount = serializer.validated_data['amount']
        
        card.balance += amount
        card.save()
        
        serializer.save()


class CreditDetailView(generics.RetrieveDestroyAPIView):
    serializer_class = CreditSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_object(self):
        account = get_user_account(self.request)
        try:
            credit = Credit.objects.get(pk=self.kwargs['pk'])
        except Credit.DoesNotExist:
            raise NotFound("Credit not found.")
        if credit.card_id.account_id != account:
            raise PermissionDenied("This credit does not belong to you.")
        return credit

    @transaction.atomic
    def perform_destroy(self, instance):
        total = int(instance.amount * (1 + instance.procent / 100))
        card = instance.card_id
        if card.balance < total:
            raise ValidationError(f"Insufficient funds. Required: {total}, on card: {card.balance}")
        card.balance -= total
        card.save()
        instance.delete()


class DashboardView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        account = get_user_account(request)
        cards = Card.objects.filter(account_id=account)
        user_cards_ids = cards.values_list('id', flat=True)
        transactions = Transaction.objects.filter(account_1=account) | Transaction.objects.filter(account_2=account)

        return Response({
            "account_balance": account.balance,
            "cards_count": cards.count(),
            "cards": CardSerializer(cards, many=True).data,
            "active_deposits": Deposit.objects.filter(card_id__in=user_cards_ids).count(),
            "active_credits": Credit.objects.filter(card_id__in=user_cards_ids).count(),
            "last_transactions": TransactionSerializer(transactions.order_by('-created_at')[:10], many=True).data,
        })


class ChangePasswordView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        from accounts.serializers import ChangePasswordSerializer
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        return Response({"message": "Password changed successfully."})


class DeleteAccountView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def delete(self, request):
        request.user.delete()
        return Response({"message": "Account deleted."}, status=status.HTTP_204_NO_CONTENT)