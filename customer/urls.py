from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CustomerServiceViewSet

router = DefaultRouter()

router.register(r'customerservice', CustomerServiceViewSet, basename='customer-flow')

urlpatterns = [
    path('', include(router.urls)),
]