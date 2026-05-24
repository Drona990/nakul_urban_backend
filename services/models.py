from django.db import models

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    # Image media folder me upload hogi
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Categories"


class SubCategory(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='subcategories')
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.category.name} -> {self.name}"

    class Meta:
        unique_together = ('category', 'name')


class ServiceItem(models.Model):
    subcategory = models.ForeignKey(SubCategory, on_delete=models.CASCADE, related_name='services')
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    # Service Item ke liye bhi image local server par save hogi
    image = models.ImageField(upload_to='services/', blank=True, null=True)
    duration_hours = models.FloatField(default=1.0)
    is_available = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.title} (₹{self.price})"