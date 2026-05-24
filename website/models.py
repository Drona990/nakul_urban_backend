from django.db import models

class HeroCarousel(models.Model):
    title = models.CharField(max_length=150, help_text="e.g., Home Cleaning Specialists")
    subtitle = models.CharField(max_length=250, blank=True, null=True, help_text="e.g., Deep cleaning solutions starting from just ₹399")
    image = models.ImageField(upload_to='website/carousel/')
    discount_tag = models.CharField(max_length=50, blank=True, null=True, help_text="e.g., FLAT 20% OFF")
    promo_code = models.CharField(max_length=50, blank=True, null=True, help_text="e.g., WELCOME20")
    priority = models.IntegerField(default=0, help_text="Order of display")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"Carousel: {self.title}"


class TrustGuarantee(models.Model):
    title = models.CharField(max_length=100, help_text="e.g., Verified Specialists")
    description = models.TextField(help_text="Detailed trust text description")
    icon_name = models.CharField(max_length=50, default="verified", help_text="Material Icon string name")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class ContactInquiry(models.Model):
    name = models.CharField(max_length=100)
    email_or_phone = models.CharField(max_length=150)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Inquiry from {self.name} - {self.created_at.date()}"