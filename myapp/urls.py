from django.urls import path
from .views import (
    CardListCreateView, CardDetailView, CardTopUpView,
    CardTransferView, CardBalanceView,
    TransactionListView, TransactionSentView,
    TransactionReceivedView, TransactionCreateView, TransactionDetailView,
    DepositListCreateView, DepositDetailView, 
    CreditListCreateView, CreditDetailView, 
    DashboardView,
)

urlpatterns = [
    path('dashboard/',                      DashboardView.as_view()),

    path('cards/',                          CardListCreateView.as_view()),
    path('cards/<int:pk>/',                 CardDetailView.as_view()),
    path('cards/<int:pk>/balance/',         CardBalanceView.as_view()),
    path('cards/<int:pk>/topup/',           CardTopUpView.as_view()),
    path('cards/<int:pk>/transfer/',        CardTransferView.as_view()),

    path('transactions/',                   TransactionListView.as_view()),
    path('transactions/send/',              TransactionCreateView.as_view()),
    path('transactions/sent/',              TransactionSentView.as_view()),
    path('transactions/received/',          TransactionReceivedView.as_view()),
    path('transactions/<int:pk>/',          TransactionDetailView.as_view()),

    path('deposits/',                       DepositListCreateView.as_view()),
    path('deposits/<int:pk>/',              DepositDetailView.as_view()),

    path('credits/',                        CreditListCreateView.as_view()),
    path('credits/<int:pk>/',               CreditDetailView.as_view()),
]

