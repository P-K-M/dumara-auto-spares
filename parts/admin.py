from django.contrib import admin
from .models import (
    Category, Part, Vehicle, Fitment,
    OENumber, Specification, ServiceStation,
    Order, OrderItem
)

from django.utils.html import format_html

from .models import (
    RequestPart,
)

from .models import SavedVehicle

# ================= BASIC MODELS =================
admin.site.register(Category)
admin.site.register(Part)
admin.site.register(Vehicle)
admin.site.register(Fitment)
admin.site.register(OENumber)
admin.site.register(Specification)


# ================= SERVICE STATIONS =================
@admin.register(ServiceStation)
class ServiceStationAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "is_active")
    list_filter = ("city", "is_active")


# ================= ORDER ITEMS INLINE =================
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("part_name", "part_number", "price", "quantity")


# ================= ORDERS =================
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        "invoice_number",
        "phone",
        "customer_name",
        "payment_method",
        "delivery_type",
        "location",
        "total",
        "colored_status",
        "created_at"
    )

    list_filter = (
        "status",
        "payment_method",
        "delivery_type",
        "city",
        "created_at"
    )

    search_fields = (
        "invoice_number",
        "phone",
        "first_name",
        "last_name",
        "mpesa_receipt"
    )

    readonly_fields = (
        "invoice_number",
        "mpesa_receipt",
        "created_at"
    )

    inlines = [OrderItemInline]

    ordering = ("-created_at",)

    # ================= CUSTOM DISPLAY =================

    def customer_name(self, obj):
        return f"{obj.first_name or ''} {obj.last_name or ''}"
    customer_name.short_description = "Customer"

    def location(self, obj):
        if obj.delivery_type == "delivery":
            return obj.address or "N/A"
        return obj.station or "Pickup"
    location.short_description = "Delivery"

    def colored_status(self, obj):
        colors = {
            "PENDING": "orange",
            "PAID": "green",
            "COD_PENDING": "blue",
            "CANCELLED": "red"
        }
        color = colors.get(obj.status, "black")
        return format_html(
            '<b style="color:{};">{}</b>',
            color,
            obj.status
        )
    colored_status.short_description = "Status"

    # ================= ADMIN ACTIONS =================

    actions = [
        "mark_as_paid",
        "mark_as_completed",
        "mark_as_cancelled"
    ]

    def mark_as_paid(self, request, queryset):
        queryset.update(status="PAID")
    mark_as_paid.short_description = "Mark selected as PAID"

    def mark_as_completed(self, request, queryset):
        queryset.update(status="COMPLETED")
    mark_as_completed.short_description = "Mark selected as COMPLETED"

    def mark_as_cancelled(self, request, queryset):
        queryset.update(status="CANCELLED")
    mark_as_cancelled.short_description = "Cancel selected orders"

@admin.register(RequestPart)
class RequestPartAdmin(admin.ModelAdmin):

    # ======================================================
    # LIST VIEW
    # ======================================================

    list_display = (
        "request_number",
        "customer_name",
        "vehicle",
        "requested_part",
        "status",
        "phone",
        "email",
        "urgency",
        "preferred_part",
        "created_at",
    )

    list_filter = (
        "status",
        "vehicle_make",
        "urgency",
        "preferred_part",
        "created_at",
    )

    search_fields = (
        "request_number",
        "customer_name",
        "phone",
        "email",
        "part_name",
        "vehicle_make",
        "vehicle_model",
        "oem_number",
    )

    ordering = (
        "-created_at",
    )

    # ======================================================
    # READ-ONLY FIELDS
    # ======================================================

    readonly_fields = (
        "request_number",
        "created_at",
        "updated_at",
        "part_photo_preview",
        "old_part_photo_preview",
        "vin_photo_preview",
    )

    # ======================================================
    # FORM SECTIONS
    # ======================================================

    fieldsets = (

        (
            "Request Information",
            {
                "fields": (
                    "request_number",
                    "status",
                    "created_at",
                    "updated_at",
                )
            }
        ),

        (
            "Customer Information",
            {
                "fields": (
                    "customer_name",
                    "phone",
                    "email",
                )
            }
        ),

        (
            "Vehicle Information",
            {
                "fields": (
                    "vehicle_make",
                    "vehicle_model",
                    "vehicle_year",
                    "engine_size",
                    "fuel_type",
                )
            }
        ),

        (
            "Requested Part",
            {
                "fields": (
                    "part_name",
                    "oem_number",
                    "quantity",
                    "urgency",
                    "preferred_part",
                )
            }
        ),

        (
            "Uploaded Photos",
            {
                "fields": (
                    "part_photo",
                    "part_photo_preview",
                    "old_part_photo",
                    "old_part_photo_preview",
                    "vin_photo",
                    "vin_photo_preview",
                )
            }
        ),

        (
            "Additional Notes",
            {
                "fields": (
                    "notes",
                )
            }
        ),
    )

    # ======================================================
    # CUSTOM COLUMNS
    # ======================================================

    @admin.display(description="Vehicle")
    def vehicle(self, obj):

        return (
            f"{obj.vehicle_make} "
            f"{obj.vehicle_model} "
            f"({obj.vehicle_year})"
        )

    @admin.display(description="Requested Part")
    def requested_part(self, obj):

        return obj.part_name

    # ======================================================
    # IMAGE PREVIEWS
    # ======================================================

    @admin.display(description="Part Photo Preview")
    def part_photo_preview(self, obj):

        if obj.part_photo:

            return format_html(
                '<a href="{0}" target="_blank">'
                '<img src="{0}" '
                'style="max-height:180px;'
                'border-radius:8px;'
                'border:1px solid #ddd;">'
                '</a>',
                obj.part_photo.url,
            )

        return "No Part Photo Uploaded"

    @admin.display(description="Old Part Preview")
    def old_part_photo_preview(self, obj):

        if obj.old_part_photo:

            return format_html(
                '<a href="{0}" target="_blank">'
                '<img src="{0}" '
                'style="max-height:180px;'
                'border-radius:8px;'
                'border:1px solid #ddd;">'
                '</a>',
                obj.old_part_photo.url,
            )

        return "No Old Part Photo Uploaded"

    @admin.display(description="VIN Plate Preview")
    def vin_photo_preview(self, obj):

        if obj.vin_photo:

            return format_html(
                '<a href="{0}" target="_blank">'
                '<img src="{0}" '
                'style="max-height:180px;'
                'border-radius:8px;'
                'border:1px solid #ddd;">'
                '</a>',
                obj.vin_photo.url,
            )

        return "No VIN Photo Uploaded"

# ==========================================================
# CATEGORY
# ==========================================================

class CategoryAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "slug",
    )

    search_fields = (
        "name",
    )

    prepopulated_fields = {
        "slug": ("name",)
    }


# ==========================================================
# PARTS
# ==========================================================

# @admin.register(Part)
class PartAdmin(admin.ModelAdmin):

    list_display = (
        "part_number",
        "name",
        "category",
        "price",
        "stock_quantity",
        "available",
    )

    list_filter = (
        "category",
        "available",
    )

    search_fields = (
        "part_number",
        "name",
    )


@admin.register(SavedVehicle)
class SavedVehicleAdmin(admin.ModelAdmin):

    list_display = (

        "user",

        "make",

        "model",

        "year",

        "engine",

        "created_at",

    )

    search_fields = (

        "user__username",

        "make",

        "model",

        "year",

    )

    list_filter = (

        "make",

        "year",

    )

    ordering = (

        "-created_at",

    )
