from rest_framework import serializers

# 🌟 CROSS-APP IMPORTS: Points strictly to authentication and services base apps
from authentication.models import CustomUser, TechnicianProfile
from services.models import Category, SubCategory, ServiceItem

# =========================================================================
# 👤 1. USER PROFILE NESTED ENGINES (Triggers DRF Native Absolute URL Magic)
# =========================================================================
class TechnicianUserFieldsSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        # Enforces DRF to automatically build the full absolute URL for profile_image
        fields = ['name', 'phone_number', 'profile_image']


# =========================================================================
# 🛰️ 2. MATCHING TECHNICIAN SERIALIZER (Dynamic Matrix Integration)
# =========================================================================
class ServiceMatchingTechnicianSerializer(serializers.ModelSerializer):
    # Standard nested user model mapping
    user = TechnicianUserFieldsSerializer(read_only=True)
    
    service_charge = serializers.SerializerMethodField()
    expected_duration = serializers.SerializerMethodField()
    
    # Live Spatial Fields mapping directly via injected view context
    live_distance_string = serializers.SerializerMethodField()
    is_online = serializers.SerializerMethodField()

    class Meta:
        model = TechnicianProfile
        fields = [
            'id', 
            'user',  # Contains nested name, phone, and auto absolute profile_image
            'experience_years', 
            'city', 
            'service_charge', 
            'expected_duration',
            'live_distance_string', 
            'is_online'
        ]

    def get_service_charge(self, obj):
        service_item = self.context.get('service_item')
        if service_item:
            duration = float(service_item.duration_hours or 1.0)
            base_rate = float(obj.base_rate_per_hour or 0.0)
            if base_rate > 0:
                return round(base_rate * duration, 2)
            return float(service_item.price)
        return 0.0

    def get_expected_duration(self, obj):
        service_item = self.context.get('service_item')
        return service_item.duration_hours if service_item else 1.0

    def get_live_distance_string(self, obj):
        # Extracts calculation matrix passed by the view controller context
        live_metrics = self.context.get('live_metrics', {})
        tech_data = live_metrics.get(obj.id, {})
        return tech_data.get('live_distance_string', "Calculating...")

    def get_is_online(self, obj):
        # Extracts live heartbeat node state from telemetry mapping pool
        live_metrics = self.context.get('live_metrics', {})
        tech_data = live_metrics.get(obj.id, {})
        return tech_data.get('is_online', False)


# =========================================================================
# 🗂️ 4. HIERARCHY NESTED SERVERS FLOW (Category -> Sub -> Items)
# =========================================================================
class ServiceItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceItem
        fields = ['id', 'title', 'description', 'price', 'image', 'duration_hours', 'is_available']


class SubCategorySerializer(serializers.ModelSerializer):
    services = ServiceItemSerializer(many=True, read_only=True)

    class Meta:
        model = SubCategory
        fields = ['id', 'name', 'category', 'services', 'created_at']


class CategorySerializer(serializers.ModelSerializer):
    subcategories = SubCategorySerializer(many=True, read_only=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'image', 'subcategories', 'created_at']