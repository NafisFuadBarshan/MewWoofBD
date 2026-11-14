from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import CheckoutForm, ContactForm
from .models import CustomerOrder, Item, Order, OrderItem


# ----------------------------------------------------------------- helpers
def get_cart(user, create=False):
    """Return the user's open cart (an unordered Order), optionally creating it."""
    cart = Order.objects.filter(user=user, ordered=False).order_by("-pk").first()
    if cart is None and create:
        cart = Order.objects.create(user=user)
    return cart


def _cart_line(cart, item):
    if cart is None:
        return None
    return cart.items.filter(item=item, ordered=False).first()


# ------------------------------------------------------------------- store
def home(request):
    items = Item.objects.all()
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()

    if query:
        items = items.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(categories__icontains=query)
        )
    valid_categories = [c for c, _ in Item.CATEGORY_CHOICES]
    if category in valid_categories:
        items = items.filter(categories=category)
    else:
        category = ""

    page = Paginator(items, 12).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)

    return render(request, "store/home.html", {
        "page": page,
        "query": query,
        "category": category,
        "categories": valid_categories,
        "qs": params.urlencode(),
        "is_filtered": bool(query or category),
    })


def product_detail(request, slug):
    item = get_object_or_404(Item, slug=slug)
    line = None
    if request.user.is_authenticated:
        line = _cart_line(get_cart(request.user), item)
    variations = item.variation_set.prefetch_related("itemvariation_set")
    return render(request, "store/product.html", {
        "item": item,
        "variations": variations,
        "cart_line": line,
    })


def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Thanks for reaching out! We'll get back to you soon.")
        return redirect("store:contact")
    return render(request, "store/contact.html", {"form": form})


# -------------------------------------------------------------------- cart
@require_POST
def add_to_cart(request, slug):
    item = get_object_or_404(Item, slug=slug)
    if not request.user.is_authenticated:
        messages.info(request, "Please log in to add items to your cart.")
        return redirect(f"{reverse('accounts:login')}?next={item.get_absolute_url()}")

    if not item.in_stock:
        messages.error(request, f"Sorry, {item.title} is out of stock.")
        return redirect(item.get_absolute_url())

    cart = get_cart(request.user, create=True)
    line = _cart_line(cart, item)
    if line is None:
        line = OrderItem.objects.create(user=request.user, item=item, quantity=1)
        cart.items.add(line)
        messages.success(request, f"{item.title} was added to your cart.")
    elif line.quantity < item.stock:
        line.quantity += 1
        line.save(update_fields=["quantity"])
        messages.success(request, f"{item.title}'s quantity updated.")
    else:
        messages.warning(request, f"Only {item.stock} of {item.title} available.")
    return redirect(item.get_absolute_url())


@login_required
@require_POST
def remove_from_cart(request, slug):
    item = get_object_or_404(Item, slug=slug)
    line = _cart_line(get_cart(request.user), item)
    if line is None:
        messages.info(request, f"{item.title} is not in your cart.")
    else:
        line.delete()
        messages.success(request, f"{item.title} was removed from your cart.")
    return redirect(request.POST.get("next") or "store:cart")


@login_required
@require_POST
def change_quantity(request, slug, action):
    item = get_object_or_404(Item, slug=slug)
    line = _cart_line(get_cart(request.user), item)
    if line is None:
        return redirect("store:cart")
    if action == "increase":
        if line.quantity < item.stock:
            line.quantity += 1
            line.save(update_fields=["quantity"])
        else:
            messages.warning(request, f"Only {item.stock} of {item.title} available.")
    elif action == "decrease":
        if line.quantity > 1:
            line.quantity -= 1
            line.save(update_fields=["quantity"])
        else:
            line.delete()
            messages.success(request, f"{item.title} was removed from your cart.")
    return redirect("store:cart")


@login_required
def cart_summary(request):
    cart = get_cart(request.user)
    lines = cart.items.select_related("item") if cart else []
    return render(request, "store/cart.html", {"cart": cart, "lines": lines})


# ---------------------------------------------------------------- checkout
@login_required
def checkout(request):
    cart = get_cart(request.user)
    lines = list(cart.items.select_related("item")) if cart else []
    if not lines:
        messages.info(request, "Your cart is empty.")
        return redirect("store:home")

    initial = {"name": request.user.get_full_name(), "email": request.user.email}
    form = CheckoutForm(request.POST or None, initial=initial)

    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                # Re-read stock inside the transaction and lock rows where supported.
                locked = {
                    i.pk: i
                    for i in Item.objects.select_for_update().filter(pk__in=[l.item_id for l in lines])
                }
                for line in lines:
                    item = locked[line.item_id]
                    if line.quantity > item.stock:
                        raise ValueError(
                            f"Only {item.stock} of {item.title} left in stock. Please update your cart."
                        )

                customer_order = form.save(commit=False)
                customer_order.user = request.user
                customer_order.order = cart
                customer_order.order_total = cart.total()
                customer_order.save()

                for line in lines:
                    item = locked[line.item_id]
                    item.stock -= line.quantity
                    item.save(update_fields=["stock", "updated_at"])
                    line.unit_price = item.current_price
                    line.ordered = True
                    line.customer_order = customer_order
                    line.save(update_fields=["unit_price", "ordered", "customer_order"])

                cart.ordered = True
                cart.ordered_date = timezone.now()
                cart.save(update_fields=["ordered", "ordered_date"])
        except ValueError as exc:
            messages.error(request, str(exc))
            return redirect("store:cart")

        _send_confirmation_email(customer_order)
        return redirect("store:order_confirmation", pk=customer_order.pk)

    return render(request, "store/checkout.html", {
        "form": form, "cart": cart, "lines": lines,
        "bkash_number": settings.BKASH_MERCHANT_NUMBER,
    })


def _send_confirmation_email(customer_order):
    lines = "\n".join(
        f"  - {oi.quantity} x {oi.item.title}: BDT {oi.get_total()}"
        for oi in customer_order.orderitem_set.select_related("item")
    )
    body = (
        f"Hi {customer_order.name},\n\n"
        f"Thank you for shopping with MewWoofBD! Your order #{customer_order.pk} has been received.\n\n"
        f"{lines}\n\n"
        f"Total: BDT {customer_order.order_total}\n"
        f"Payment: {customer_order.get_payment_method_display()}\n"
        f"Delivery to: {customer_order.address}, {customer_order.city}\n\n"
        "Love. Care. Treats. Delivered.\n"
    )
    send_mail(
        subject=f"MewWoofBD order #{customer_order.pk} confirmed",
        message=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[customer_order.email],
        fail_silently=True,
    )


@login_required
def order_confirmation(request, pk):
    customer_order = get_object_or_404(CustomerOrder, pk=pk, user=request.user)
    return render(request, "store/order_confirmation.html", {"order": customer_order})


@login_required
def my_orders(request):
    orders = (
        CustomerOrder.objects.filter(user=request.user)
        .prefetch_related("orderitem_set__item")
    )
    return render(request, "store/my_orders.html", {"orders": orders})
