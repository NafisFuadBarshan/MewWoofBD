from django.contrib import admin

from .models import (
    ContactMessage, CustomerOrder, Item, ItemVariation, Order, OrderItem, Variation,
)


class VariationInline(admin.TabularInline):
    model = Variation
    extra = 1


class ItemVariationInline(admin.TabularInline):
    model = ItemVariation
    extra = 1


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("user", "item", "quantity", "unit_price", "ordered")
    can_delete = False


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ("title", "categories", "label", "price", "discount_price", "stock", "updated_at")
    list_filter = ("categories", "label")
    search_fields = ("title", "description")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [VariationInline]


@admin.register(Variation)
class VariationAdmin(admin.ModelAdmin):
    list_display = ("name", "item")
    search_fields = ("name", "item__title")
    inlines = [ItemVariationInline]


@admin.register(ItemVariation)
class ItemVariationAdmin(admin.ModelAdmin):
    list_display = ("value", "variation")
    search_fields = ("value", "variation__name", "variation__item__title")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "ordered", "ordered_date")
    list_filter = ("ordered", "ordered_date")
    search_fields = ("user__username",)


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ("item", "user", "quantity", "ordered", "customer_order")
    list_filter = ("ordered",)
    search_fields = ("item__title", "user__username")


@admin.register(CustomerOrder)
class CustomerOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "phone", "city", "payment_method", "order_total", "status", "created_at")
    list_filter = ("status", "payment_method", "city", "created_at")
    list_editable = ("status",)
    search_fields = ("name", "email", "phone", "bkash_transaction")
    date_hierarchy = "created_at"
    inlines = [OrderItemInline]


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "created_at")
    search_fields = ("name", "email", "message")
    readonly_fields = ("name", "email", "message", "created_at")
