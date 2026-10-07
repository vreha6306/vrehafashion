from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse

from .models import Brand, Product, CartItem, Order, OrderItem

import json


def get_cart_session_key(request):
    if not request.session.session_key:
        request.session.create()

    return request.session.session_key

def get_cart_quantity(request):
    session_key = get_cart_session_key(request)

    return sum(
        item.quantity
        for item in CartItem.objects.filter(
            session_key=session_key
        )
    )

def home(request):
    brands = Brand.objects.all()

    return render(request, 'home.html', {
        'brands': brands,
        'cart_quantity': get_cart_quantity(request)
    })


def brand_detail(request, slug):
    brand = get_object_or_404(Brand, slug=slug)

    return render(request, 'brand.html', {
        'brand': brand,
        'cart_quantity': get_cart_quantity(request)
    })


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)

    return render(request, 'product_detail.html', {
        'product': product,
        'cart_quantity': get_cart_quantity(request)
    })


def cart(request):
    session_key = get_cart_session_key(request)

    cart_items = CartItem.objects.filter(
        session_key=session_key
    ).select_related('product')

    total_items = cart_items.count()

    total_quantity = sum(
        item.quantity for item in cart_items
    )

    total = sum(
        (item.product.price or 0) * item.quantity
        for item in cart_items
    )

    has_unavailable_items = cart_items.filter(
        product__is_available=False
    ).exists()

    return render(
        request,
        'cart.html',
        {
            'cart_items': cart_items,
            'total_items': total_items,
            'total_quantity': total_quantity,
            'total': total,
            'has_unavailable_items': has_unavailable_items,
            'cart_quantity': total_quantity,
        }
    )


def remove_from_cart(request, pk):
    session_key = get_cart_session_key(request)

    cart_item = get_object_or_404(
        CartItem,
        pk=pk,
        session_key=session_key
    )

    cart_item.delete()

    return redirect('cart')


def update_cart_quantity(request, pk):
    session_key = get_cart_session_key(request)

    cart_item = get_object_or_404(
        CartItem,
        pk=pk,
        session_key=session_key
    )

    # Do not allow quantity changes for unavailable products
    if not cart_item.product.is_available:
        return redirect('cart')

    action = request.POST.get('action')

    if action == 'increase':
        cart_item.quantity += 1

    elif action == 'decrease':
        if cart_item.quantity > 1:
            cart_item.quantity -= 1

    cart_item.save()

    return redirect('cart')


def add_to_cart(request, pk):
    product = get_object_or_404(Product, pk=pk)

    # Backend protection:
    # unavailable products cannot be added to cart
    if not product.is_available:
        return redirect(
            f"{reverse('product', kwargs={'pk': product.pk})}?unavailable=1"
        )

    session_key = get_cart_session_key(request)

    cart_data = request.POST.get('cart_data', '[]')

    try:
        cart_items = json.loads(cart_data)
    except json.JSONDecodeError:
        cart_items = []

    for item in cart_items:

        quantity = int(item.get('quantity', 1))

        if quantity < 1:
            quantity = 1

        cart_item, created = CartItem.objects.get_or_create(
            session_key=session_key,
            product=product,
            color=item.get('color'),
            size=item.get('size'),
            defaults={
                'quantity': quantity
            }
        )

        if not created:
            cart_item.quantity += quantity
            cart_item.save()

    return redirect(
        f"{reverse('product', kwargs={'pk': product.pk})}?added=1"
    )


def place_order(request):
    if request.method == 'POST':

        customer_name = request.POST.get('customer_name')
        shop_name = request.POST.get('shop_name')
        phone = request.POST.get('phone')
        address = request.POST.get('address')

        session_key = get_cart_session_key(request)

        cart_items = CartItem.objects.filter(
            session_key=session_key
        ).select_related('product')

        if not cart_items.exists():
            return redirect('cart')

        # Backend protection:
        # stop order if any cart product became unavailable
        if cart_items.filter(
            product__is_available=False
        ).exists():
            return redirect('cart')

        total = sum(
            (item.product.price or 0) * item.quantity
            for item in cart_items
        )

        order = Order.objects.create(
            customer_name=customer_name,
            shop_name=shop_name,
            phone=phone,
            address=address,
            total=total,
            status='New'
        )

        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=item.product,
                color=item.color,
                size=item.size,
                quantity=item.quantity,
                price=item.product.price or 0
            )

        cart_items.delete()

        return redirect(
            'order_success',
            pk=order.pk
        )

    return redirect('cart')


def order_success(request, pk):
    order = get_object_or_404(Order, pk=pk)

    return render(
        request,
        'order_success.html',
        {
            'order': order
        }
    )

def print_orders(request):
    ids = request.GET.get('ids', '')

    if not ids:
        return redirect('admin:store_order_changelist')

    order_ids = [
        int(order_id)
        for order_id in ids.split(',')
        if order_id.isdigit()
    ]

    orders = Order.objects.filter(
        id__in=order_ids
    ).prefetch_related(
        'items__product'
    ).order_by('created_at')

    prepared_orders = []

    size_columns = [
        ('S', '28'),
        ('M', '30'),
        ('L', '32'),
        ('XL', '34'),
        ('XXL', '36'),
        ('3XL', '38'),
        ('4XL', '40'),
        ('5XL', '42'),
        ('6XL', '44'),
    ]

    size_map = {
        'S': 'S',
        '28': '28',

        'M': 'M',
        '30': '30',

        'L': 'L',
        '32': '32',

        'XL': 'XL',
        '34': '34',

        'XXL': 'XXL',
        '36': '36',

        '3XL': '3XL',
        '38': '38',

        '4XL': '4XL',
        '40': '40',

        '5XL': '5XL',
        '42': '42',

        '6XL': '6XL',
        '44': '44',
    }

    for order in orders:

        rows = []

        size_totals = {
            'S': 0,
            'M': 0,
            'L': 0,
            'XL': 0,
            'XXL': 0,
            '3XL': 0,
            '4XL': 0,
            '5XL': 0,
            '6XL': 0,
        }

        for item in order.items.all():

            quantities = {
                'S': 0,
                'M': 0,
                'L': 0,
                'XL': 0,
                'XXL': 0,
                '3XL': 0,
                '4XL': 0,
                '5XL': 0,
                '6XL': 0,
            }

            size = item.size.strip().upper()

            if size in size_map:

                mapped_size = size_map[size]

                if mapped_size in quantities:
                    quantities[mapped_size] = item.quantity
                    size_totals[mapped_size] += item.quantity

            rows.append({
                'shop_name': order.shop_name if not rows else '',
                'product': item.product.name,
                'color': item.color,
                'quantities': quantities,
                'total': item.quantity,
            })

        prepared_orders.append({
            'order': order,
            'rows': rows,
            'size_totals': size_totals,
            'total_quantity': sum(size_totals.values()),
        })

    return render(
        request,
        'admin/print_orders.html',
        {
            'prepared_orders': prepared_orders,
        }
    )