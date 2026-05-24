from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from core.utils.permissions import IsAdminOrSuperuser
from core.utils.response import error_response, success_response
from services.models import SubCategory 
from .models import HeroCarousel, TrustGuarantee, ContactInquiry

# =========================================================================
# 🔓 PUBLIC CATALOG LAYER: WEBSITE ENGINE READ BYPASS
# =========================================================================


class DynamicLandingLayoutView(APIView):
    """
    🔓 GET: Completely protected from 400 validation crashes.
    """
    permission_classes = [AllowAny]

    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAdminOrSuperuser()]

    def get(self, request, *args, **kwargs):
        try:
            # 1. Safe Banner Fetch
            carousel_data = []
            try:
                banners = HeroCarousel.objects.filter(is_active=True).order_by('priority')
                carousel_data = [
                    {
                        "id": b.id,
                        "title": b.title,
                        "subtitle": b.subtitle,
                        "image": request.build_absolute_uri(b.image.url) if b.image else None,
                        "tag": b.discount_tag,
                        "promo_code": b.promo_code,
                        "is_active": b.is_active
                    } for b in banners
                ]
            except Exception as banner_err:
                print(f"⚠️ Banner fetch layout bypass: {str(banner_err)}")

            # 2. Safe SubCategory Fetch (Handles Empty Tables)
            featured_services = []
            try:
                featured_queryset = SubCategory.objects.filter(is_active=True)[:6]
                featured_services = [
                    {
                        "id": sub.id,
                        "name": sub.name,
                        "icon_or_image": request.build_absolute_uri(sub.image.url) if hasattr(sub, 'image') and sub.image else None
                    } for sub in featured_queryset
                ]
            except Exception as sub_err:
                print(f"⚠️ Subcategory table query skip: {str(sub_err)}")

            # 3. Safe Trust Guarantees Fetch (Handles Empty Rows safely)
            trust_data = []
            try:
                trust_items = TrustGuarantee.objects.filter(is_active=True)
                trust_data = [
                    {
                        "title": t.title,
                        "description": t.description,
                        "icon": t.icon_name
                    } for t in trust_items
                ]
            except Exception as trust_err:
                print(f"⚠️ Trust items missing or empty: {str(trust_err)}")

            # 🌟 ALWAYS RETURN 200 OK WITH WHAT WE HAVE
            return success_response(
                "Dynamic website blueprint layout synced successfully.",
                data={
                    "carousel": carousel_data,
                    "featured_services": featured_services,
                    "trust_guarantees": trust_data
                }
            )
        except Exception as main_e:
            # Catch-all safety net: logs on python terminal but returns fallback schema to Flutter
            print(f"🚨 Main Loop Integrity Exception: {str(main_e)}")
            return success_response(
                "Fallback response triggered due to server state initialization.",
                data={"carousel": [], "featured_services": [], "trust_guarantees": []}
            )
# =========================================================================
# 📩 PUBLIC CUSTOMER FEEDBACK GATEWAY
# =========================================================================
class SubmitContactInquiryView(APIView):
    """🔓 AllowAny: Public lead submission desk view controller"""
    permission_classes = [AllowAny]

    def post(self, request):
        name = request.data.get('name')
        contact = request.data.get('contact')
        message = request.data.get('message')

        if not name or not contact or not message:
            return error_response("All fields (name, contact, message) are strictly mandatory.", 400)

        ContactInquiry.objects.create(
            name=name,
            email_or_phone=contact,
            message=message
        )
        return success_response("Your message has been safely logged. Helpdesk will contact you soon.", status_code=201)


# =========================================================================
# 🎪 ADMIN BANNER WORKSPACE MANAGER: POST, PUT (TOGGLE), DELETE (SOFT)
# =========================================================================
class AdminCarouselManageView(APIView):
    """
    🔒 CONTROL PANEL: Admin/Superuser operations pipeline
    """
    permission_classes = [IsAdminOrSuperuser]

    def post(self, request):
        """Pushes brand new marketing layout campaign blueprints"""
        title = request.data.get('title')
        if not title:
            return error_response("Banner title is strictly required.", 400)
            
        img = request.FILES.get('image')
        if not img:
            return error_response("Please upload a carousel banner image.", 400)

        banner = HeroCarousel.objects.create(
            title=title,
            subtitle=request.data.get('subtitle', ''),
            image=img,
            discount_tag=request.data.get('tag', ''),
            promo_code=request.data.get('promo_code', ''),
            priority=int(request.data.get('priority', 0))
        )
        return success_response("Marketing banner pushed successfully.", data={"id": banner.id}, status_code=201)

    def put(self, request, pk):
        """🌟 VISIBILITY TOGGLE (HIDE/UNHIDE ENGINE): Controlled by Dashboard switches"""
        try:
            banner = HeroCarousel.objects.get(pk=pk)
            banner.is_active = not banner.is_active  # Flips state value
            banner.save()
            status_text = "Visible" if banner.is_active else "Hidden"
            return success_response(f"Campaign banner is now configured as {status_text}.")
        except HeroCarousel.DoesNotExist:
            return error_response("Requested campaign context not found.", 404)

    def delete(self, request, pk):
        """🌟 SAFE SOFT DELETE IMPLEMENTATION: Keeps structural mapping safe"""
        try:
            banner = HeroCarousel.objects.get(pk=pk)
            banner.is_active = False # Deactivates without dropping indices
            banner.save()
            return success_response("Banner unlinked from layout safely without table drops.")
        except HeroCarousel.DoesNotExist:
            return error_response("Requested banner slot not found.", 404)


# =========================================================================
# 📬 ADMIN OPERATIONS PANEL COMBINED METRICS DESK
# =========================================================================
class AdminContactInquiryListView(APIView):
    """
    🔒 VIEW LAYER: Serves both Banners index maps and leads direct to Flutter BLoC
    """
    permission_classes = [IsAdminOrSuperuser]

    def get(self, request):
        try:
            # 🌟 Fetch ALL campaign items (Active + Deactivated) for Admin view metrics control
            all_banners = HeroCarousel.objects.all().order_by('priority')
            banners_data = [
                {
                    "id": b.id,
                    "title": b.title,
                    "subtitle": b.subtitle,
                    "image": request.build_absolute_uri(b.image.url) if b.image else None,
                    "tag": b.discount_tag,
                    "promo_code": b.promo_code,
                    "is_active": b.is_active,
                    "priority": b.priority
                } for b in all_banners
            ]

            # Fetch incoming lead logs
            inquiries = ContactInquiry.objects.all().order_by('-created_at')
            inquiries_data = [
                {
                    "id": i.id,
                    "name": i.name,
                    "contact": i.email_or_phone,
                    "message": i.message,
                    "date": i.created_at.strftime("%d %b %Y, %I:%M %p")
                } for i in inquiries
            ]

            return success_response(
                "Admin operational dashboard payload synced.",
                data={
                    "banners": banners_data,
                    "inquiries": inquiries_data
                }
            )
        except Exception as e:
            return error_response(f"Dashboard structural collection failure: {str(e)}", 500)