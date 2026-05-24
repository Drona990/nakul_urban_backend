from django.db import models
from django.conf import settings
from authentication.models import TechnicianProfile
from services.models import ServiceItem

class BookingRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]

    # 🔗 CROSS-APP RELATIONAL FIELDS
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='customer_bookings',
        null=True, blank=True
    )
    service_item = models.ForeignKey(
        ServiceItem, 
        on_delete=models.CASCADE, 
        related_name='item_bookings'
    )
    technician = models.ForeignKey(
        TechnicianProfile, 
        on_delete=models.CASCADE, 
        related_name='technician_bookings'
    )

    # 📊 TRANSACTION DATA FIELDS
    final_price = models.DecimalField(max_digits=10, decimal_places=2)
    duration_hours = models.FloatField(default=1.0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # ⏱️ TIMESTAMPS
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'booking_requests'
        ordering = ['-created_at']

    def __str__(self):
        return f"BKG-{self.id} | {self.service_item.title} - {self.status}"