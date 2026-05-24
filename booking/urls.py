from django.urls import path
from booking.views import BookTechnicianAPIView

urlpatterns = [
    path('book-technician/', BookTechnicianAPIView.as_view(), name='book-technician'),
]