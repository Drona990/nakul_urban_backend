from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from django.db.models import Prefetch

from core.utils.permissions import IsAdminOrSuperuser
from core.utils.response import success_response
from .models import Category, SubCategory, ServiceItem
from .serializers import CategorySerializer, SubCategorySerializer, ServiceItemSerializer
from rest_framework.decorators import action


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer

    def get_permissions(self):
        """
        🌟 Permisson Logic:
        Agar customer data maang rha hai (GET), toh AllowAny.
        Agar create, update, delete ho rha hai, toh strict admin permission check.
        """
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [IsAdminOrSuperuser()]

    def get_queryset(self):
        """
        🌟 Dynamic Filtering Logic:
        Flutter Admin panel se platform='admin' query parameter bhejenge.
        """
        is_admin_platform = self.request.query_params.get('platform') == 'admin'
        
        if is_admin_platform:
            # Admin Dashboard ke liye saari subcategories aur saare items (Chahe hidden ho ya available)
            return Category.objects.all().prefetch_related('subcategories__services')
        
        # User/Customer App ke liye STRICT nested filtering (Hidden items network response me leak nahi honge)
        return Category.objects.all().prefetch_related(
            Prefetch(
                'subcategories',
                queryset=SubCategory.objects.all().prefetch_related(
                    Prefetch(
                        'services',
                        queryset=ServiceItem.objects.filter(is_available=True) # Customer ko sirf true wale milenge
                    )
                )
            )
        )


class SubCategoryViewSet(viewsets.ModelViewSet):
    serializer_class = SubCategorySerializer

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [IsAdminOrSuperuser()]

    def get_queryset(self):
        is_admin_platform = self.request.query_params.get('platform') == 'admin'
        
        if is_admin_platform:
            return SubCategory.objects.all().prefetch_related('services')
            
        return SubCategory.objects.all().prefetch_related(
            Prefetch(
                'services',
                queryset=ServiceItem.objects.filter(is_available=True)
            )
        )



class ServiceItemViewSet(viewsets.ModelViewSet):
    serializer_class = ServiceItemSerializer

    def get_permissions(self):
        if self.action in ['list', 'retrieve', 'inactive']:
            return [AllowAny()]
        return [IsAdminOrSuperuser()]

    def get_queryset(self):
        """
        🌟 BEST PRACTICE QUERYSET:
        Base queryset hamesha saare objects ka hona chahiye, taaki router filters,
        pagination, aur individual PATCH/PUT requests kabhi block ya crash na hon.
        """
        return ServiceItem.objects.all()

    def list(self, request, *args, **kwargs):
        """
        🌟 ACTIVE ITEMS FILTER:
        Normal GET request (/api/services/items/) par hum data filter karke bhejenge.
        """
        is_admin_platform = request.query_params.get('platform') == 'admin'
        
        # Agar admin platform query search hai, toh hum active bhejenge (ya saare bhej sakte ho)
        # Abhi ke liye hum customer aur active board dono ke liye is_available=True hi rakhte hain
        queryset = self.get_queryset().filter(is_available=True)
        
        # Search query query_param filtering handle karne ke liye (Flutter search bar ke liye)
        search_query = request.query_params.get('search', None)
        if search_query:
            queryset = queryset.filter(title__icontains=search_query)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def inactive(self, request):
        """
        🌟 INACTIVE ITEMS ENDPOINT: /api/services/items/inactive/
        Yeh endpoint bina get_queryset ko cross-wire kiye, independent or clean tarike se 
        sirf Inactive (is_available=False) items return karega.
        """
        queryset = self.get_queryset().filter(is_available=False)
        
        # Side sheet ke search bar ke liye optional check
        search_query = request.query_params.get('search', None)
        if search_query:
            queryset = queryset.filter(title__icontains=search_query)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
