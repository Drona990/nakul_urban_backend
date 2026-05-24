from django.urls import path
from .views import (
    DynamicLandingLayoutView, 
    SubmitContactInquiryView, 
    AdminCarouselManageView, 
    AdminContactInquiryListView
)

urlpatterns = [
    path('landing/blueprint/', DynamicLandingLayoutView.as_view(), name='public-landing-blueprint'),
    path('landing/contact/submit/', SubmitContactInquiryView.as_view(), name='public-contact-submit'),
    path('admin/carousel/manage/', AdminCarouselManageView.as_view(), name='admin-carousel-add'),
    path('admin/carousel/manage/<int:pk>/', AdminCarouselManageView.as_view(), name='admin-carousel-actions'),
    path('admin/inquiries/list/', AdminContactInquiryListView.as_view(), name='admin-inquiries-combined-list'),
]