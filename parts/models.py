from django.db import models
from django.utils.text import slugify

from django.contrib.auth.models import User

import uuid

from django.db.models.signals import pre_save
from django.dispatch import receiver


# =========================================================
# ABSTRACT BASE MODEL
# =========================================================

class TimeStampedModel(models.Model):
    """
    Reusable timestamp base model.
    """

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        abstract = True


# =========================================================
# CATEGORY
# =========================================================

class Category(TimeStampedModel):

    name = models.CharField(
        max_length=100,
        unique=True
    )

    slug = models.SlugField(
        blank=True,
        null=True
    )

    description = models.TextField(
        blank=True,
        null=True
    )

    brand_info = models.JSONField(
        blank=True,
        null=True
    )

    class Meta:

        verbose_name_plural = "Categories"

        ordering = ["name"]

        indexes = [
            models.Index(fields=["name"])
        ]

    def save(self, *args, **kwargs):

        if not self.slug:
            self.slug = slugify(self.name)

        original_slug = self.slug
        counter = 1

        while (
            Category.objects
            .filter(slug=self.slug)
            .exclude(pk=self.pk)
            .exists()
        ):
            self.slug = f"{original_slug}-{counter}"
            counter += 1

        super().save(*args, **kwargs)

    def __str__(self):

        return self.name


# =========================================================
# BRAND
# =========================================================

class Brand(TimeStampedModel):

    name = models.CharField(
        max_length=100,
        unique=True
    )

    slug = models.SlugField(
        blank=True,
        null=True
    )

    logo = models.ImageField(
        upload_to="brands/",
        null=True,
        blank=True
    )

    description = models.TextField(
        blank=True,
        null=True
    )

    class Meta:

        ordering = ["name"]

        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["slug"]),
        ]

    def save(self, *args, **kwargs):

        if not self.slug:

            self.slug = slugify(self.name)

        original_slug = self.slug
        counter = 1

        while (
            Brand.objects
            .filter(slug=self.slug)
            .exclude(pk=self.pk)
            .exists()
        ):
            self.slug = f"{original_slug}-{counter}"
            counter += 1

        super().save(*args, **kwargs)

    def __str__(self):

        return self.name


# =========================================================
# PART
# =========================================================

class Part(TimeStampedModel):

    CONDITION_CHOICES = (
        ('new', 'New'),
        ('used', 'Used'),
        ('refurbished', 'Refurbished'),
    )

    condition = models.CharField(
        max_length=20,
        choices=CONDITION_CHOICES,
        default='new'
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        related_name="parts"
    )

    brand = models.ForeignKey(
        Brand,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="parts"
    )

    part_number = models.CharField(
        max_length=50,
        unique=True
    )

    slug = models.SlugField(
        blank=True,
        null=True
    )

    name = models.CharField(
        max_length=255
    )

    description = models.TextField(
        blank=True,
        null=True
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    quantity = models.PositiveIntegerField(
        default=0
    )

    image = models.ImageField(
        upload_to="parts/",
        null=True,
        blank=True
    )

    is_active = models.BooleanField(
        default=True
    )

    class Meta:

        ordering = ["name"]

        indexes = [
            models.Index(fields=["part_number"]),
            models.Index(fields=["name"]),
            models.Index(fields=["price"]),
            models.Index(fields=["is_active"]),
        ]

    def save(self, *args, **kwargs):

        if not self.slug:

            self.slug = slugify(self.name)

        original_slug = self.slug
        counter = 1

        while (
            Part.objects
            .filter(slug=self.slug)
            .exclude(pk=self.pk)
            .exists()
        ):
            self.slug = f"{original_slug}-{counter}"
            counter += 1

        super().save(*args, **kwargs)

    @property
    def in_stock(self):

        return self.quantity > 0

    def __str__(self):

        return f"{self.name} ({self.part_number})"


# =========================================================
# SPECIFICATIONS
# =========================================================

class Specification(models.Model):

    part = models.ForeignKey(
        Part,
        on_delete=models.CASCADE,
        related_name="specifications"
    )

    name = models.CharField(
        max_length=100
    )

    value = models.CharField(
        max_length=255
    )

    class Meta:

        ordering = ["name"]

        indexes = [
            models.Index(fields=["name"]),
        ]

    def __str__(self):

        return f"{self.name}: {self.value}"


# =========================================================
# VEHICLES
# =========================================================

class Vehicle(TimeStampedModel):

    make = models.CharField(
        max_length=100
    )

    model = models.CharField(
        max_length=100
    )

    year_range = models.CharField(
        max_length=50
    )

    engine = models.CharField(
        max_length=100
    )

    class Meta:

        ordering = [
            "make",
            "model",
            "year_range"
        ]

        indexes = [
            models.Index(fields=["make"]),
            models.Index(fields=["model"]),
            models.Index(fields=["year_range"]),
        ]

    def __str__(self):

        return (
            f"{self.make} "
            f"{self.model} "
            f"{self.year_range}"
        )

# =========================================================
# SAVED VEHICLES (MY GARAGE)
# =========================================================

class SavedVehicle(TimeStampedModel):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="saved_vehicles"
    )

    make = models.CharField(
        max_length=100
    )

    model = models.CharField(
        max_length=100
    )

    year = models.CharField(
        max_length=50
    )

    engine = models.CharField(
        max_length=100,
        blank=True
    )

    class Meta:

        ordering = [

            "make",

            "model",

            "year"

        ]

        indexes = [

            models.Index(fields=["user"]),

            models.Index(fields=["make"]),

            models.Index(fields=["model"]),

            models.Index(fields=["year"]),

        ]

        constraints = [

            models.UniqueConstraint(

                fields=[
                    "user",
                    "make",
                    "model",
                    "year",
                    "engine",
                ],

                name="unique_saved_vehicle"

            )

        ]

    def __str__(self):

        if self.engine:

            return (
                f"{self.make} "
                f"{self.model} "
                f"{self.year} "
                f"({self.engine})"
            )

        return (
            f"{self.make} "
            f"{self.model} "
            f"{self.year}"
        )

# =========================================================
# FITMENTS
# =========================================================

class Fitment(models.Model):

    part = models.ForeignKey(
        Part,
        on_delete=models.CASCADE,
        related_name="fitments"
    )

    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        related_name="fitments"
    )

    capacity = models.CharField(
        max_length=50
    )

    model_type = models.CharField(
        max_length=50
    )

    class Meta:

        indexes = [
            models.Index(fields=["vehicle"]),
            models.Index(fields=["part"]),
        ]

    def __str__(self):

        return (
            f"{self.part.name} -> "
            f"{self.vehicle}"
        )


# =========================================================
# OE NUMBERS
# =========================================================

class OENumber(models.Model):

    part = models.ForeignKey(
        Part,
        on_delete=models.CASCADE,
        related_name="oe_numbers"
    )

    manufacturer = models.CharField(
        max_length=100
    )

    oe_number = models.CharField(
        max_length=100
    )

    class Meta:

        indexes = [
            models.Index(fields=["oe_number"]),
            models.Index(fields=["manufacturer"]),
        ]

    def __str__(self):

        return (
            f"{self.manufacturer} - "
            f"{self.oe_number}"
        )

# =====================================================
# Request Part
# =====================================================

class RequestPart(models.Model):
    """
    Stores customer requests for vehicle parts that
    are not currently available in inventory.
    """

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("reviewing", "Reviewing"),
        ("quoted", "Quoted"),
        ("approved", "Approved"),
        ("ordered", "Ordered"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    ]

    PART_TYPE_CHOICES = [
        ("oem", "Genuine OEM"),
        ("aftermarket", "Aftermarket"),
        ("either", "Either"),
    ]

    URGENCY_CHOICES = [
        ("low", "Not Urgent"),
        ("medium", "Within a Few Days"),
        ("high", "Urgent"),
    ]

    # =====================================================
    # Request Details
    # =====================================================

    request_number = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
    )

    # =====================================================
    # Vehicle Information
    # =====================================================

    vehicle_make = models.CharField(max_length=100)

    vehicle_model = models.CharField(max_length=100)

    vehicle_year = models.CharField(max_length=100, blank=True,)

    engine_size = models.CharField(
        max_length=50,
        blank=True,
    )

    fuel_type = models.CharField(
        max_length=50,
        blank=True,
    )

    # =====================================================
    # Part Information
    # =====================================================

    # =====================================================
    # Part Information
    # =====================================================

    part_name = models.CharField(max_length=255)

    oem_number = models.CharField(
        max_length=100,
        blank=True,
    )

    quantity = models.PositiveIntegerField(default=1)

    urgency = models.CharField(
        max_length=20,
        choices=URGENCY_CHOICES,
        default="medium",
    )

    preferred_part = models.CharField(
        max_length=20,
        choices=PART_TYPE_CHOICES,
        default="either",
    )

    # =====================================================
    # Uploads
    # =====================================================

    part_photo = models.ImageField(
        upload_to="request_parts/photos/",
        blank=True,
        null=True,
    )

    old_part_photo = models.ImageField(
        upload_to="request_parts/old_parts/",
        blank=True,
        null=True,
    )

    vin_photo = models.ImageField(
        upload_to="request_parts/vin/",
        blank=True,
        null=True,
    )

    # =====================================================
    # Customer Information
    # =====================================================

    customer_name = models.CharField(max_length=200)

    phone = models.CharField(max_length=30)

    email = models.EmailField()

    # =====================================================
    # Additional Notes
    # =====================================================

    notes = models.TextField(blank=True)

    # =====================================================
    # Dates
    # =====================================================

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Part Request"
        verbose_name_plural = "Part Requests"

    def __str__(self):
        return f"{self.request_number} - {self.part_name}"


@receiver(pre_save, sender=RequestPart)
def generate_request_number(sender, instance, **kwargs):

    if not instance.request_number:

        last_id = (
            RequestPart.objects.order_by("-id")
            .values_list("id", flat=True)
            .first()
            or 0
        )

        instance.request_number = f"REQ{last_id + 1:06d}"

# =========================================================
# WISHLIST
# =========================================================

class Wishlist(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="wishlist"
    )

    part = models.ForeignKey(
        Part,
        on_delete=models.CASCADE
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        unique_together = (
            "user",
            "part",
        )

# =========================================================
# PAYMENT SESSION
# =========================================================

class PaymentSession(models.Model):

    STATUS_CHOICES = [

        ("PENDING", "Pending"),

        ("SUCCESS", "Success"),

        ("FAILED", "Failed"),

        ("CANCELLED", "Cancelled"),

    ]

    order_number = models.CharField(
        max_length=100,
        unique=True
    )

    phone = models.CharField(
        max_length=20
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    checkout_request_id = models.CharField(
        max_length=255,
        null=True,
        blank=True
    )

    merchant_request_id = models.CharField(
        max_length=255,
        null=True,
        blank=True
    )

    mpesa_receipt = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:

        ordering = ["-created_at"]

        indexes = [

            models.Index(fields=["order_number"]),

            models.Index(fields=["phone"]),

            models.Index(fields=["status"]),

            models.Index(fields=["created_at"]),
        ]

    def __str__(self):

        return (
            f"{self.order_number} - "
            f"{self.status}"
        )

# =========================================================
# ORDER SYSTEM
# =========================================================

STATUS_CHOICES = [

    ("PENDING", "Pending"),

    ("CONFIRMED", "Confirmed"),

    ("PROCESSING", "Processing"),

    ("SHIPPED", "Shipped"),

    ("DELIVERED", "Delivered"),

    ("CANCELLED", "Cancelled"),
]


PAYMENT_METHOD_CHOICES = [

    ("mpesa", "M-Pesa"),

    ("cod", "Cash on Delivery"),
]


PAYMENT_STATUS_CHOICES = [

    ("PENDING", "Pending"),

    ("PAID", "Paid"),

    ("FAILED", "Failed"),

    ("REFUNDED", "Refunded"),
]


class Order(TimeStampedModel):
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders"
    )

    first_name = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    last_name = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    email = models.EmailField(
        blank=True,
        null=True
    )

    phone = models.CharField(
        max_length=15
    )

    payment_phone = models.CharField(
        max_length=15,
        null=True,
        blank=True
    )

    total = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING"
    )

    payment_method = models.CharField(
        max_length=10,
        choices=PAYMENT_METHOD_CHOICES,
        default="mpesa"
    )

    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default="PENDING"
    )

    mpesa_receipt = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    checkout_request_id = models.CharField(
        max_length=255,
        null=True,
        blank=True
    )

    merchant_request_id = models.CharField(
        max_length=255,
        null=True,
        blank=True
    )

    delivery_type = models.CharField(
        max_length=20,
        choices=[
            ("pickup", "Pickup"),
            ("delivery", "Delivery")
        ],
        default="pickup"
    )

    station = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    address = models.TextField(
        null=True,
        blank=True
    )

    city = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    estimated_delivery = models.DateField(
        null=True,
        blank=True
    )

    tracking_notes = models.TextField(
        null=True,
        blank=True
    )

    invoice_number = models.CharField(
        max_length=50,
        unique=True,
        blank=True
    )

    class Meta:

        ordering = ["-created_at"]

        indexes = [
            models.Index(fields=["phone"]),
            models.Index(fields=["payment_phone"]),
            models.Index(fields=["status"]),
            models.Index(fields=["payment_status"]),
            models.Index(fields=["invoice_number"]),
            models.Index(fields=["created_at"]),
        ]

    def save(self, *args, **kwargs):

        if not self.invoice_number:

            self.invoice_number = (
                f"INV-{uuid.uuid4().hex[:8].upper()}"
            )

        super().save(*args, **kwargs)

    @property
    def customer_name(self):

        return (
            f"{self.first_name or ''} "
            f"{self.last_name or ''}"
        ).strip()

    def __str__(self):

        return (
            f"{self.invoice_number} - "
            f"{self.customer_name or self.phone}"
        )


# =========================================================
# ORDER ITEMS
# =========================================================

class OrderItem(models.Model):

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items"
    )

    part = models.ForeignKey(
        Part,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items"
    )

    part_name = models.CharField(
        max_length=255
    )

    part_number = models.CharField(
        max_length=100
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    quantity = models.PositiveIntegerField()

    class Meta:

        indexes = [
            models.Index(fields=["part_number"]),
        ]

    @property
    def subtotal(self):

        return self.price * self.quantity

    def __str__(self):

        return (
            f"{self.part_name} x "
            f"{self.quantity}"
        )


# =========================================================
# NOTIFICATION LOGS
# =========================================================

NOTIFICATION_CHANNELS = [

    ("EMAIL", "Email"),

    ("SMS", "SMS"),

    ("WHATSAPP", "WhatsApp"),
]


NOTIFICATION_TYPES = [

    ("ORDER_CREATED", "Order Created"),

    ("PAYMENT_CONFIRMED", "Payment Confirmed"),

    ("ORDER_SHIPPED", "Order Shipped"),

    ("ORDER_DELIVERED", "Order Delivered"),

    ("ORDER_CANCELLED", "Order Cancelled"),
]


class NotificationLog(models.Model):

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="notifications"
    )

    notification_type = models.CharField(
        max_length=50,
        choices=NOTIFICATION_TYPES
    )

    channel = models.CharField(
        max_length=20,
        choices=NOTIFICATION_CHANNELS
    )

    recipient = models.CharField(
        max_length=255
    )

    status = models.CharField(
        max_length=20,
        choices=[
            ("PENDING", "Pending"),
            ("SENT", "Sent"),
            ("FAILED", "Failed"),
        ],
        default="PENDING"
    )

    error_message = models.TextField(
        null=True,
        blank=True
    )

    sent_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        ordering = ["-sent_at"]

        indexes = [
            models.Index(fields=["notification_type"]),
            models.Index(fields=["channel"]),
            models.Index(fields=["status"]),
            models.Index(fields=["sent_at"]),
        ]

    def __str__(self):

        return (
            f"{self.order.invoice_number} - "
            f"{self.notification_type} - "
            f"{self.channel}"
        )


# =========================================================
# ORDER TIMELINE
# =========================================================

TIMELINE_EVENT_TYPES = [

    ("ORDER_CREATED", "Order Created"),

    ("STK_PUSH_SENT", "STK Push Sent"),

    ("PAYMENT_CONFIRMED", "Payment Confirmed"),

    ("PAYMENT_FAILED", "Payment Failed"),

    ("INVOICE_GENERATED", "Invoice Generated"),

    ("ADMIN_EMAIL_SENT", "Admin Email Sent"),

    ("CUSTOMER_EMAIL_SENT", "Customer Email Sent"),

    ("ORDER_PROCESSING", "Order Processing"),

    ("ORDER_SHIPPED", "Order Shipped"),

    ("ORDER_DELIVERED", "Order Delivered"),

    ("ORDER_CANCELLED", "Order Cancelled"),
]


class OrderTimeline(models.Model):

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="timeline"
    )

    event_type = models.CharField(
        max_length=50,
        choices=TIMELINE_EVENT_TYPES
    )

    description = models.TextField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        ordering = ["-created_at"]

        indexes = [
            models.Index(fields=["event_type"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):

        return (
            f"{self.order.invoice_number} - "
            f"{self.event_type}"
        )


# =========================================================
# SERVICE STATIONS
# =========================================================

class ServiceStation(TimeStampedModel):

    name = models.CharField(
        max_length=100
    )

    city = models.CharField(
        max_length=100
    )

    address = models.CharField(
        max_length=255
    )

    is_active = models.BooleanField(
        default=True
    )

    class Meta:

        ordering = ["name"]

        indexes = [
            models.Index(fields=["city"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):

        return f"{self.name} - {self.city}"