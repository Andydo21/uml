from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PaymentViewSet, health_check

router = DefaultRouter()
router.register(r'payments', PaymentViewSet, basename='payment')

urlpatterns = [
    path('', include(router.urls)),
    path('health/', health_check, name='health'),
]
