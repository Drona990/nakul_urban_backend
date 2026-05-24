from rest_framework import serializers
from booking.models import BookingRequest
from services.models import ServiceItem
from authentication.models import TechnicianProfile
from django.shortcuts import get_object_or_404

class BookingCreateSerializer(serializers.Serializer):
    service_item_id = serializers.CharField()
    technician_id = serializers.CharField()
    final_price = serializers.DecimalField(max_digits=10, decimal_places=2)
    duration_hours = serializers.FloatField()

    def create(self, validated_data):
        service_item_instance = get_object_or_404(ServiceItem, pk=validated_data['service_item_id'])
        technician_instance = get_object_or_404(TechnicianProfile, pk=validated_data['technician_id'])

        request = self.context.get('request')
        customer_user = request.user if request and request.user.is_authenticated else None

        return BookingRequest.objects.using('default').create(
            customer=customer_user,
            service_item=service_item_instance,
            technician=technician_instance,
            final_price=validated_data['final_price'],
            duration_hours=validated_data['duration_hours'],
            status='pending'
        )