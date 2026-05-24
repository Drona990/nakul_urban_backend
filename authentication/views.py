import uuid
from datetime import timedelta
from django.contrib.auth import authenticate
from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from core.utils.email import send_otp_email
from core.utils.otp import generate_otp
from core.utils.permissions import IsAdminOrSuperuser, IsSuperuser
from core.utils.response import error_response, success_response
from .models import CustomUser, OTP, RecoveryContact, TechnicianProfile
from .serializers import *
import random
from django.db import IntegrityError

# ==========================================
# 🌟 CORE SERVICES & HEALTH CHECK
# ==========================================

class HealthCheckView(APIView):
    authentication_classes = [] 
    permission_classes = [] 

    def get(self, request):
        return Response(
            {
                "status": "ok",
                "message": "Urban Company Partner & Service Backend is running 🚀"
            },
            status=status.HTTP_200_OK
        )

# ==========================================
# 🛡️ ROLE MANAGEMENT VIEWS (URBAN COMPANY)
# ==========================================

class CreateFirstSuperuserView1(APIView):
    """ONLY ONCE: Creates the main platform owner/superuser"""
    permission_classes = [AllowAny]

    def post(self, request):
        if CustomUser.objects.filter(role='superuser').exists():
            return error_response("Superuser already exists. Action forbidden.", 403)

        serializer = CreateSuperuserSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(serializer.errors, 400)

        email = serializer.validated_data['email']
        username = email.split('@')[0]
        
        counter = 1
        original_username = username
        while CustomUser.objects.filter(username=username).exists():
            username = f"{original_username}{counter}"
            counter += 1

        user = CustomUser.objects.create_superuser(
            username=username,
            email=email,
            password=serializer.validated_data['password'],
            role='superuser',
            is_verified=True,
            is_password_set=True,
        )

        return success_response(
            "Platform Superuser created successfully",
            data={
                "user_id": str(user.id),
                "username": user.username,
                "email": user.email,
                "role": user.role,
            },
            status_code=201
        )


class CreateFirstSuperuserView(APIView):
    """ONLY ONCE: Creates the root platform owner/superuser with profile image mapping"""
    permission_classes = [AllowAny]

    def post(self, request):
        # Integrity Guard: Action forbidden if superuser already exists
        if CustomUser.objects.filter(role='superuser').exists():
            return error_response("Superuser mapping locked. Already exists.", 403)

        # Deserialize and Validate multipart/form data payload
        serializer = CreateSuperuserSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(serializer.errors, 400)

        # Extract Clean Validated Identity Fields
        first_name = serializer.validated_data['first_name'].strip()
        last_name = serializer.validated_data['last_name'].strip()
        email = serializer.validated_data['email']
        password = serializer.validated_data['password']

        # Combine names for Core CustomUser.name mapping
        full_name = f"{first_name} {last_name}".strip()

        # Automatic Unique Username Generation Matrix
        username = email.split('@')[0]
        while CustomUser.objects.filter(username=username).exists():
            username = f"{email.split('@')[0]}{random.randint(10, 99)}"

        profile_img = request.FILES.get('profile_image', None)

        try:
            user = CustomUser.objects.create_superuser(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                name=full_name,
                role='superuser',
                is_verified=True,
                is_password_set=True,
                profile_image=profile_img
            )

            # Fixed profile path traversal: access field directly on user model
            absolute_image_url = None
            if user.profile_image:
                absolute_image_url = request.build_absolute_uri(user.profile_image.url)

            return success_response(
                "Root Platform Superuser instantiated successfully.",
                data={
                    "user_id": str(user.id),
                    "username": user.username,
                    "email": user.email,
                    "compiled_name": user.name,
                    "role": user.role,
                    "profile_image_path": absolute_image_url
                },
                status_code=201
            )

        except Exception as e:
            return error_response(f"Internal Database Transaction Fault: {str(e)}", 500)


class CreateAdminView(APIView):
    """STRICT: Only Superuser can create Admins/Managers"""
    permission_classes = [IsSuperuser]

    def post(self, request):
        serializer = CreateAdminSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(serializer.errors, 400)

        email = serializer.validated_data['email']
        username = email.split('@')[0] 
        
        counter = 1
        original_username = username
        while CustomUser.objects.filter(username=username).exists():
            username = f"{original_username}{counter}"
            counter += 1

        # 🌟 CATCH IMAGE FILE FROM REQUEST
        profile_img = request.FILES.get('profile_image', None)

        user = CustomUser.objects.create_user(
            username=username,
            email=email,
            password=serializer.validated_data['password'],
            name=serializer.validated_data.get('name', ''),
            role='admin',
            profile_image=profile_img,
            created_by=request.user,
            is_verified=True,
            is_password_set=True,
        )

        if user.email:
            RecoveryContact.objects.create(user=user, contact_type="email", contact_value=user.email, is_verified=True)

        return success_response(
            "City Admin/Manager created successfully",
            data={
                "user_id": str(user.id),
                "username": user.username,
                "email": user.email,
                "role": user.role,
            },
            status_code=201
        )


class CreateTechnicianView(APIView):
    """STRICT: Only Superuser and Admin can onboard service Technicians/Partners"""
    permission_classes = [IsAdminOrSuperuser]

    def post(self, request):
        serializer = CreateStaffSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(serializer.errors, 400)

        email = serializer.validated_data['email']
        username = email.split('@')[0]
        
        counter = 1
        original_username = username
        while CustomUser.objects.filter(username=username).exists():
            username = f"{original_username}{counter}"
            counter += 1

        # 🌟 CATCH IMAGE FILE FROM REQUEST
        profile_img = request.FILES.get('profile_image', None)

        user = CustomUser.objects.create_user(
            username=username,
            email=email,
            password=serializer.validated_data['password'],
            name=serializer.validated_data.get('name', ''),
            role='technician',
            profile_image=profile_img, # 🌟 Image database me pass ki
            created_by=request.user,
            is_verified=True,
            is_password_set=True,
        )

        if user.email:
            RecoveryContact.objects.create(user=user, contact_type="email", contact_value=user.email, is_verified=True)

        return success_response(
            "Service Technician/Partner onboarded successfully",
            data={
                "user_id": str(user.id),
                "username": user.username,
                "role": user.role,
                "message": "Technician profile is now active on duty."
            },
            status_code=201
        )

# ==========================================
# ⚡ THE MAIN ENGINE: ROLE & DASHBOARD DETECTOR
# ==========================================

class UserDashboardView(APIView):
    """
    🌟 CORE ARCHITECTURE FIX: 
    Tokens ke basis par call hota hai aur yahan se user type filter karke 
    sahi dynamic dashboard layout payloads distribute kiye jaate hain.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user = request.user
            role = user.role

            # Standard User Profile Payload mapping wrapper
            base_data = {
                "user": {
                    "user_id": str(user.id),
                    "username": user.username,
                    "email": user.email,
                    "phone": user.phone_number,
                    "name": user.name or user.username,
                    "role": role,
                    "fcm_status": bool(user.fcm_token)
                }
            }

            # 🏢 --- SUPERUSER (Platform Owner Dashboard) ---
            if role == 'superuser':
                base_data["dashboard_type"] = "SUPERUSER_WORKSPACE"
                base_data["stats"] = {
                    "total_city_managers": CustomUser.objects.filter(role='admin').count(),
                    "total_verified_technicians": CustomUser.objects.filter(role='technician').count(),
                    "total_registered_customers": CustomUser.objects.filter(role='customer').count(),
                    "platform_total_revenue": 0.0,
                }

            # 🌆 --- ADMIN / CITY MANAGER (Operational Dashboard) ---
            elif role == 'admin':
                base_data["dashboard_type"] = "ADMIN_WORKSPACE"
                base_data["stats"] = {
                    "my_onboarded_technicians": CustomUser.objects.filter(created_by=user, role='technician').count(),
                    "active_service_bookings_count": 0,
                    "pending_complaints": 0
                }

            # 🛠️ --- TECHNICIAN / SERVICE PARTNER (Provider Dashboard) ---
            elif role == 'technician':
                base_data["dashboard_type"] = "TECHNICIAN_WORKSPACE"
                base_data["partner_profile"] = {
                    "is_on_duty": user.is_on_duty,
                    "verification_status": user.is_verified
                }
                base_data["task_stats"] = {
                    "assigned_jobs_today": 0,  # e.g., AC repair bookings assigned
                    "completed_jobs_count": 0,
                    "wallet_earnings_rs": 0.0,
                }

            # 👤 --- CUSTOMER (Client Mobile App Home Dashboard) ---
            elif role == 'customer':
                base_data["dashboard_type"] = "CUSTOMER_WORKSPACE"
                base_data["customer_profile"] = {
                    "is_verified_user": user.is_verified
                }
                base_data["booking_stats"] = {
                    "active_service_requests": 0,  # Ongoing cleaning/plumbing services
                    "total_past_bookings": 0,
                }

            return Response({
                "success": True,
                "message": "Dashboard metrics routed successfully.",
                "data": base_data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({"success": False, "message": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==========================================
# 🔑 LOGIN VIEW (ONLY RETURNS TOKENS)
# ==========================================

class LoginView(APIView):
    """
    🌟 AS PER YOUR PRINCIPLE: 
    Yeh login view kisi bhi user object database metadata ko return nahi karega, 
    sirf standard JWT access aur refresh tokens supply karega.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        login_input = request.data.get("login")
        password_input = request.data.get("password")

        if not login_input or not password_input:
            return error_response("Both identifier and password credentials are required.", 400)

        # Uses custom model backend authentication validation pipelines
        user = authenticate(request, username=login_input, password=password_input)

        if not user:
            return error_response("Invalid login credentials supplied.", 401)
            
        if not user.is_active:
            return error_response("This account partition profile has been deactivated.", 403)

        refresh = RefreshToken.for_user(user)
        return success_response(
            "Authentication successful. Session keys distributed.",
            data={
                "access": str(refresh.access_token),
                "refresh": str(refresh)
            }
        )


# ==========================================
# 📨 CUSTOMER SIGNUP FLOW (EMAIL OTP BASED)
# ==========================================



class SendSignupOTP(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        # 🌟 Create a mutable copy of request data to inject generated username
        data = request.data.copy()
        email_input = data.get("email")

        if not email_input:
            return error_response("Email identifier field is required.", 400)

        # Pre-check if email already exists in system mapping
        if CustomUser.objects.filter(email=email_input).exists():
            return error_response("A profile account with this email already exists.", 400)

        # 🌟 AUTOMATIC UNIQUE USERNAME GENERATION
        # Extract everything before '@' (e.g., drona.tandi@gmail.com -> drona.tandi)
        base_username = email_input.split('@')[0]
        username = base_username

        # Loop until we find a completely unique username slot in the database
        while CustomUser.objects.filter(username=username).exists():
            username = f"{base_username}{random.randint(100, 999)}"

        # Inject back into the mutable dictionary data payload for serializer parsing
        data["username"] = username

        serializer = SignupSendOTPSerializer(data=data)
        serializer.is_valid(raise_exception=True)

        otp = generate_otp()

        OTP.objects.update_or_create(
            email=email_input,
            purpose="signup",
            defaults={"otp": otp, "verified": False}
        )

        send_otp_email(email_input, otp)

        return success_response("Verification validation OTP sent successfully to email.")


class VerifySignupOTP(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data.get("email")
        otp = serializer.validated_data["otp"]

        otp_obj = OTP.objects.filter(email=email, otp=otp, purpose="signup").first()

        if not otp_obj:
            return error_response("Invalid OTP specification supplied.", 400)

        if otp_obj.is_expired():
            otp_obj.delete()
            return error_response("Validation OTP session token expired.", 400)

        otp_obj.verified = True
        otp_obj.save()

        return success_response("OTP verified successfully. Proceed to finalize profile.")


class CompleteSignup(APIView):
    """Finalizes customer account profile registration with auto-generated username persistence"""
    permission_classes = [AllowAny]

    def post(self, request):
        data = request.data.copy()
        email = data.get("email")

        if not email:
            return error_response("Email tracking configuration context missing.", 400)

        # 🌟 FALLBACK SECURITY: Re-generate the unique username mapping if not present
        if not data.get("username"):
            base_username = email.split('@')[0]
            username = base_username
            while CustomUser.objects.filter(username=username).exists():
                username = f"{base_username}{random.randint(100, 999)}"
            data["username"] = username

        serializer = CompleteSignupSerializer(data=data)
        serializer.is_valid(raise_exception=True)

        email_clean = serializer.validated_data.get("email")

        # Verify the session token object has actually successfully cleared step 2 validation
        otp_obj = OTP.objects.filter(email=email_clean, verified=True, purpose="signup").first()
        if not otp_obj:
            return error_response("Email registration validation tokens not verified.", 400)

        # Prevent duplicate phone errors before creating DB rows
        phone_input = serializer.validated_data.get("phone_number")
        if phone_input and CustomUser.objects.filter(phone_number=phone_input).exists():
            return error_response("This phone number is already registered with another account.", 400)

        try:
            # Create user model instantiation using the clean generated username matrix
            user = CustomUser.objects.create_user(
                username=data["username"], 
                email=email_clean,
                phone_number=phone_input,
                password=serializer.validated_data["password"],
                role='customer',  # Public signups default lock to Customer panel workspace
                is_verified=True,
                is_password_set=True,
            )

            # Build recovery contacts tables logging indices
            RecoveryContact.objects.create(user=user, contact_type="email", contact_value=user.email, is_verified=True)
            if user.phone_number:
                RecoveryContact.objects.create(user=user, contact_type="phone", contact_value=user.phone_number, is_verified=True)

            otp_obj.delete()  # Clear temporary verification database track metrics
            
            # Generate JWT credentials payload
            refresh = RefreshToken.for_user(user)

            return success_response(
                "Customer account profile created completely.",
                data={
                    "access": str(refresh.access_token),
                    "refresh": str(refresh)
                },
                status_code=201
            )

        except IntegrityError as integrity_err:
            print(f"🚨 DB Unique constraint execution fault race condition: {str(integrity_err)}")
            return error_response("Username or database allocation token index clash.", 400)



class UpdateFCMTokenView(APIView):
    """
    🌟 SECURE ENDPOINT: 
    Updates the Firebase Cloud Messaging (FCM) token for the authenticated user/partner.
    Used for triggering real-time job push notifications on mobile devices.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        token = request.data.get('fcm_token')
        
        if not token:
            return error_response("fcm_token field is required in the request body.", 400)
            
        user = request.user
        user.fcm_token = token
        user.save()
        
        return success_response(
            "FCM Push Notification token updated successfully",
            data={
                "user_id": str(user.id),
                "fcm_status": True
            },
            status_code=200
        )

# ==========================================
# 📊 STAFF UTILITY VIEWS
# ==========================================

class ListStaffView(APIView):
    permission_classes = [IsAdminOrSuperuser]

    def get(self, request):
        if request.user.role == 'superuser':
            staff = CustomUser.objects.filter(role='technician')
        else:
            staff = CustomUser.objects.filter(created_by=request.user, role='technician')

        data = [
            {
                "user_id": str(user.id),
                "username": user.username,
                "email": user.email,
                "name": user.name,
                "is_active": user.is_active,
                "is_on_duty": user.is_on_duty,
                "role": user.role, 
                # 🌟 ABSOLUTE MEDIA URL PATH FOR FLUTTER
                "profile_image": request.build_absolute_uri(user.profile_image.url) if user.profile_image else None,
            }
            for user in staff
        ]
        return success_response("Technicians partner ecosystem list retrieved.", data=data)
    

    #...........................................................................................
    #...........................................................................................

    # ==========================================
# 📊 UNIFIED UNIVERSE DIRECTORY MATRIX
# ==========================================

class ListUsersProfileView(APIView):
    """
    🌟 INDUSTRIAL ENGINE: 
    Returns data directory profiles of ALL roles (Admin, Technicians, Customers)
    Supports parameter filters e.g. /api/users/directory/?role=technician
    """
    permission_classes = [IsAdminOrSuperuser]

    def get(self, request):
        role_filter = request.query_params.get('role', None)
        search_query = request.query_params.get('search', None)

        # Base filter structure
        if request.user.role == 'superuser':
            queryset = CustomUser.objects.exclude(role='superuser')
        else:
            # City Managers see profiles created by them directly
            queryset = CustomUser.objects.filter(created_by=request.user)

        # Apply parameters injection logic filters
        if role_filter and role_filter != 'All Roles':
            queryset = queryset.filter(role=role_filter.lower())
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) | 
                Q(email__icontains=search_query) |
                Q(username__icontains=search_query)
            )

        data = []
        for user in queryset:
            profile_payload = {
                "user_id": str(user.id),
                "username": user.username,
                "email": user.email or "N/A",
                "phone": user.phone_number or "N/A",
                "name": user.name or user.username,
                "is_active": user.is_active,
                "role": user.role, 
                "profile_image": request.build_absolute_uri(user.profile_image.url) if user.profile_image else None,
                "created_at": user.date_joined.date(),
            }

            # 🛠️ If partner is a service professional, append metadata bundle automatically
            if user.role == 'technician' and hasattr(user, 'tech_profile'):
                profile_payload["meta_specs"] = {
                    "skill": user.tech_profile.skill_category,
                    "experience": f"{user.tech_profile.experience_years} Yrs",
                    "age": user.tech_profile.age or "N/A",
                    "base_rate": float(user.tech_profile.base_rate_per_hour)
                }
            else:
                profile_payload["meta_specs"] = None

            data.append(profile_payload)

        return success_response("Ecosystem Master directory profiles array synchronized.", data=data)


# ==========================================
# 🛠️ SPECIALIZED PARTNER ONBOARDING CREATOR
# ==========================================

class CreateTechnicianView(APIView):
    """
    🌟 ENTERPRISE CREATOR LAYER:
    Extracts explicit category relational IDs alongside custom text field skillset entries.
    """
    permission_classes = [IsAdminOrSuperuser]

    def post(self, request):
        data = request.data
        email = data.get('email')
        category_id = data.get('category_id')
        
        # 🌟 CATCHES THE CUSTOM ENTERED TEXT VALUE DIRECT FROM FRONTEND
        custom_skill_text = data.get('skill', '').strip() 

        if not email or not data.get('password'):
            return error_response("Email and password credentials are mandatory inputs.", 400)

        if not category_id:
            return error_response("Please map a valid relational framework app filter category.", 400)

        username = email.split('@')[0]
        counter = 1
        original_username = username
        while CustomUser.objects.filter(username=username).exists():
            username = f"{original_username}{counter}"
            counter += 1

        profile_img = request.FILES.get('profile_image', None)

        # 1. Transactional core auth setup
        user = CustomUser.objects.create_user(
            username=username,
            email=email,
            password=data.get('password'),
            name=data.get('name', ''),
            role='technician',
            profile_image=profile_img,
            created_by=request.user,
            is_verified=True,
            is_password_set=True,
        )

        # 2. Populate Technician profile with relational ID and explicit custom text textfield entry
        TechnicianProfile.objects.create(
            user=user,
            category_id=category_id, # Dropdown mapped ID
            skill_category=custom_skill_text, # 🌟 Mapped directly to textfield input
            experience_years=int(data.get('experience', 0)),
            age=int(data.get('age', 18)),
            base_rate_per_hour=float(data.get('base_rate', 499.0))
        )

        if user.email:
            RecoveryContact.objects.create(user=user, contact_type="email", contact_value=user.email, is_verified=True)

        return success_response("Ecosystem professional partner onboarded completely with specific skills.", status_code=201)

