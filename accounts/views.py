from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.shortcuts import get_object_or_404
from .models import Account
from .serializers import RegisterSerializer, UserSerializer, AccountSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = (permissions.AllowAny,)

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Создаем аккаунт для пользователя
        account = Account.objects.create(
            user_id=user,
            balance=0,
            first_name='',
            last_name='',
            passport_id=0,
        )

        refresh = RefreshToken.for_user(user)
        
        # Возвращаем данные пользователя и его аккаунта
        return Response({
            "user": UserSerializer(user).data,
            "account": AccountSerializer(account).data,  # добавил account в ответ
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }, status=status.HTTP_201_CREATED)
    

class AccountDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = AccountSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_object(self):
        # Используем get_object_or_404 для обработки случая, когда аккаунт не найден
        return get_object_or_404(Account, user_id=self.request.user)
    
    def put(self, request, *args, **kwargs):
        # Частичное обновление лучше использовать PATCH, но PUT тоже работает
        return self.update(request, *args, **kwargs)
    
    def patch(self, request, *args, **kwargs):
        return self.partial_update(request, *args, **kwargs)