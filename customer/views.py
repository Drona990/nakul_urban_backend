import math
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated

# 🌟 CROSS-APP & SPATIAL SYSTEM MODEL IMPORTS
from services.models import Category, ServiceItem
from authentication.models import TechnicianProfile
from websocket.models import LiveTelemetryNode  # Dedicated Geospatial DB Model

# 📦 IMMUTABLE ARCHITECTURAL IMPORTS LOCAL COUPLING
from .serializers import (
    CategorySerializer, 
    ServiceMatchingTechnicianSerializer, 
)

class CustomerServiceViewSet(viewsets.ViewSet):
    # 🔒 ENTERPRISE BOUNDS: Enforces token validation for tracking metrics endpoints
    permission_classes = [IsAuthenticated]

    # =========================================================================
    # 🌟 ENDPOINT 1: Fetch Nested Flow Matrix
    # GET /api/customer/customerservice/all-categories/
    # =========================================================================
    @action(detail=False, methods=['get'], url_path='all-categories', permission_classes=[AllowAny])
    def all_categories(self, request):
        categories = Category.objects.all().prefetch_related('subcategories__services')
        serializer = CategorySerializer(categories, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    # =========================================================================
    # 🌟 ENDPOINT 2: Fetch Technicians and inject Geospatial Matrix Live
    # GET /api/customer/customerservice/items/<item_id>/technicians/
    # =========================================================================
    @action(detail=False, methods=['get'], url_path='items/(?P<item_id>[^/.]+)/technicians')
    def fetch_technicians(self, request, item_id=None):
        customer_id = request.user.id
        service_item = get_object_or_404(ServiceItem, pk=item_id, is_available=True)
        target_subcategory = service_item.subcategory

        # 🅰️ Check tracking customer coordinates inside separate geo_spatial_db
        try:
            customer_node = LiveTelemetryNode.objects.using('geo_spatial_db').get(user_id=customer_id)
            c_lat, c_lon = customer_node.latitude, customer_node.longitude
        except LiveTelemetryNode.DoesNotExist:
            c_lat, c_lon = None, None

        # 🅱️ Filter active professionals matching current structural tree nodes
        matched_techs = TechnicianProfile.objects.filter(
            category=target_subcategory,
            user__role='technician',
            user__is_on_duty=True
        ).select_related('user')

        # 🧮 Compute Haversine distance bounds for active telemetry nodes mapping pass
        live_metrics_map = {}
        for tech in matched_techs:
            tech_id = tech.user.id
            distance_computed = "Calculating..."
            is_tech_online = False

            try:
                # Read background connection heartbeat logs from specialized spatial DB table
                tech_node = LiveTelemetryNode.objects.using('geo_spatial_db').get(user_id=tech_id)
                is_tech_online = tech_node.is_online

                if c_lat and c_lon:
                    R = 6371.0  # Precision radius Earth KM standard metrics
                    lat1, lon1 = math.radians(c_lat), math.radians(c_lon)
                    lat2, lon2 = math.radians(tech_node.latitude), math.radians(tech_node.longitude)

                    dlon = lon2 - lon1
                    dlat = lat2 - lat1
                    a = math.sin(dlat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2)**2
                    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
                    
                    distance_computed = f"{round(R * c, 1)} km away"
            except LiveTelemetryNode.DoesNotExist:
                pass

            # Bind values into context dictionary mapped by primary model profile ID key hash
            live_metrics_map[tech.id] = {
                "live_distance_string": distance_computed,
                "is_online": is_tech_online
            }

        # 🚀 EXECUTE MASTER SERIALIZATION MIXIN HANDSHAKE WITH REQUEST CONTEXT
        serializer = ServiceMatchingTechnicianSerializer(
            matched_techs, 
            many=True, 
            context={
                'request': request,          # 👈 CRITICAL: Attaches server metadata for absolute full URLs!
                'service_item': service_item,
                'live_metrics': live_metrics_map 
            }
        )
        return Response(serializer.data, status=status.HTTP_200_OK)