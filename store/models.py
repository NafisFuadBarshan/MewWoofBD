"""Data model, following the project's ER diagram:

Item -< Variation -< ItemVariation
User -< Order >-< OrderItem >- Item
User -< CustomerOrder >- Order ;  OrderItem >- CustomerOrder

Prices are DecimalFields (the ER sketch used floats) so money maths is exact.
"""
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

User = get_user_model()
TWOPLACES = Decimal("0.01")


class Item(models.Model):
    CATEGORY_CHOICES = [
        ("Dog", "Dog"),
        ("Cat", "Cat"),
        ("Medicine", "Medicine"),
        ("Food", "Food"),
        ("Accessories", "Accessories"),
    ]
    LABEL_CHOICES = [
        ("New", "New"),
        ("Sale", "Sale"),
        ("Best Seller", "Best Seller"),
    ]

    title = models.CharField(max_length=150)
    slug = models.SlugField(max_length=170, unique=True, blank=True)
    categories = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    label = models.CharField(max_length=20, choices=LABEL_CHOICES, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    stock = models.PositiveIntegerField(default=0)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="items/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "title"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title) or "item"
            slug, n = base, 2
            while Item.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{n}"
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.discount_price is not None and self.price is not None:
            if self.discount_price >= self.price:
                raise ValidationError({"discount_price": "Discount price must be lower than the price."})

    def get_absolute_url(self):
        return reverse("store:product", kwargs={"slug": self.slug})

    @property
    def has_discount(self):
        return self.discount_price is not None and self.discount_price < self.price

    @property
    def current_price(self):
        return self.discount_price if self.has_discount else self.price

    @property
    def discount_percent(self):
        if not self.has_discount:
            return 0
        return int(round((self.price - self.discount_price) / self.price * 100))

    @property
    def in_stock(self):
        return self.stock > 0


class Variation(models.Model):
    """A kind of variation for an item, e.g. 'Colour' or 'Size'."""

    item = models.ForeignKey(Item, on_delete=models.CASCADE)
    name = models.CharField(max_length=50)

    class Meta:
        unique_together = ("item", "name")

    def __str__(self):
        return f"{self.item.title} - {self.name}"


class ItemVariation(models.Model):
    """A value of a Variation, e.g. 'Pink', optionally with its own image."""

    variation = models.ForeignKey(Variation, on_delete=models.CASCADE)
    value = models.CharField(max_length=50)
    attachment = models.ImageField(upload_to="variations/", blank=True, null=True)

    class Meta:
        unique_together = ("variation", "value")

    def __str__(self):
        return self.value


class OrderItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    item = models.ForeignKey(Item, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    ordered = models.BooleanField(default=False)
    customer_order = models.ForeignKey(
        "CustomerOrder", on_delete=models.SET_NULL, null=True, blank=True
    )
    # Price per unit at the time of purchase; filled in at checkout so past
    # orders keep their price if the catalogue changes later.
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"{self.quantity} x {self.item.title}"

    def get_unit_price(self):
        if self.ordered and self.unit_price is not None:
            return self.unit_price
        return self.item.current_price

    def get_total(self):
        return self.get_unit_price() * self.quantity


class Order(models.Model):
    """A user's cart (ordered=False) or a completed order (ordered=True)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    items = models.ManyToManyField(OrderItem, blank=True)
    ordered = models.BooleanField(default=False)
    ordered_date = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Order #{self.pk} ({self.user})"

    def item_count(self):
        return self.items.count()

    def subtotal(self):
        total = sum((oi.get_total() for oi in self.items.select_related("item")), Decimal("0"))
        return Decimal(total).quantize(TWOPLACES)

    def shipping(self):
        return Decimal(settings.SHIPPING_FEE).quantize(TWOPLACES)

    def tax(self):
        return (self.subtotal() * Decimal(settings.TAX_RATE)).quantize(TWOPLACES, rounding=ROUND_HALF_UP)

    def total(self):
        return (self.subtotal() + self.shipping() + self.tax()).quantize(TWOPLACES)


class CustomerOrder(models.Model):
    PAYMENT_COD = "COD"
    PAYMENT_BKASH = "BKASH"
    PAYMENT_CHOICES = [
        (PAYMENT_COD, "Cash on Delivery"),
        (PAYMENT_BKASH, "bKash"),
    ]
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("CONFIRMED", "Confirmed"),
        ("SHIPPED", "Shipped"),
        ("DELIVERED", "Delivered"),
        ("CANCELLED", "Cancelled"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    address = models.TextField()
    city = models.CharField(max_length=60)
    payment_method = models.CharField(max_length=10, choices=PAYMENT_CHOICES, default=PAYMENT_COD)
    bkash_number = models.CharField(max_length=20, blank=True)
    bkash_transaction = models.CharField(max_length=40, blank=True)
    order_total = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Customer order #{self.pk} - {self.name}"


class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name}: {self.message[:40]}"
