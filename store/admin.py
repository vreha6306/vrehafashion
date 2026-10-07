from django.contrib import admin
from django.utils.text import slugify
from django.urls import reverse
from django.http import HttpResponseRedirect

from .models import (
    Brand,
    Product,
    ProductImage,
    ProductColor,
    ProductSize,
    Order,
    OrderItem
)


# =========================
# BRAND
# =========================

@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

    exclude = ('slug',)

    def save_model(self, request, obj, form, change):
        if not obj.slug:
            obj.slug = slugify(obj.name)

        super().save_model(request, obj, form, change)


# =========================
# PRODUCT IMAGES
# =========================

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


# =========================
# PRODUCT COLORS
# =========================

class ProductColorInline(admin.TabularInline):
    model = ProductColor
    extra = 1


# =========================
# PRODUCT SIZES
# =========================

class ProductSizeInline(admin.TabularInline):
    model = ProductSize
    extra = 1


# =========================
# PRODUCT
# =========================

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'brand',
        'price',
        'is_available',
    )

    list_filter = (
        'brand',
        'is_available',
    )

    search_fields = (
        'name',
    )

    inlines = [
        ProductImageInline,
        ProductColorInline,
        ProductSizeInline,
    ]


# =========================
# ORDER ITEMS
# =========================

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0

    can_delete = False

    fields = (
        'product_name',
        'color',
        'size',
        'quantity',
        'price',
    )

    readonly_fields = (
        'product_name',
        'color',
        'size',
        'quantity',
        'price',
    )

    def product_name(self, obj):
        return obj.product.name

    product_name.short_description = 'Product'

    def has_add_permission(self, request, obj=None):
        return False


# =========================
# ORDERS
# =========================

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        'order_number',
        'customer_name',
        'shop_name',
        'phone',
        'items_summary',
        'total',
        'status',
        'created_at',
    )

    list_filter = (
        'status',
        'created_at',
    )

    search_fields = (
        'customer_name',
        'shop_name',
        'phone',
    )

    ordering = (
        '-created_at',
    )
    readonly_fields = (
        'total',
        'created_at',
    )

    fieldsets = (
        (
            'Customer Information',
            {
                'fields': (
                    ('customer_name', 'shop_name'),
                    ('phone', 'address'),
                )
            }
        ),
        (
            'Order Information',
            {
                'fields': (
                    ('status', 'total', 'created_at'),
                )
            }
        ),
    )
    actions = ['print_selected_orders']

    @admin.action(description='Print selected orders')
    def print_selected_orders(self, request, queryset):
        order_ids = ','.join(
            str(order.id) for order in queryset
        )

        url = reverse('print_orders')
        return HttpResponseRedirect(
            f"{url}?ids={order_ids}"
        )
    inlines = [
        OrderItemInline,
    ]

    def order_number(self, obj):
        return f"#{obj.id}"

    order_number.short_description = "Order"

    def items_summary(self, obj):
        item_count = obj.items.count()
        total_quantity = sum(
            item.quantity for item in obj.items.all()
        )

        return f"{item_count} products / {total_quantity} pcs"

    items_summary.short_description = "Items"