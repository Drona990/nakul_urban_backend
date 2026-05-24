from rest_framework import serializers
from .models import Category, SubCategory, ServiceItem

class ServiceItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceItem
        fields = '__all__'

class SubCategorySerializer(serializers.ModelSerializer):
    # Is subcategory ke andar jitni services hain unka nested data milega
    services = ServiceItemSerializer(many=True, read_only=True)

    class Meta:
        model = SubCategory
        fields = ['id', 'name', 'category', 'services', 'created_at']

class CategorySerializer(serializers.ModelSerializer):
    # Category ke andar saari subcategories automatic aa jayengi
    subcategories = SubCategorySerializer(many=True, read_only=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'image', 'subcategories', 'created_at']