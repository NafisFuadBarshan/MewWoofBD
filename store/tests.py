from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from .models import ContactMessage, CustomerOrder, Item, Order

User = get_user_model()

CHECKOUT_DATA = {
    "name": "Rifat", "email": "rifat@example.com", "phone": "01712345678",
    "address": "74/A Green Rd", "city": "Dhaka", "payment_method": "COD",
    "bkash_number": "", "bkash_transaction": "",
}


class BaseCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("rifat", "rifat@example.com", "pass12345!")
        self.item = Item.objects.create(
            title="Cat Bag", categories="Cat", price=Decimal("1500"),
            discount_price=Decimal("1400"), stock=5, description="A bag",
        )
        self.other = Item.objects.create(title="Dog Collar", categories="Dog", price=Decimal("250"), stock=2)


class ItemModelTests(BaseCase):
    def test_slug_and_pricing(self):
        self.assertEqual(self.item.slug, "cat-bag")
        self.assertEqual(self.item.current_price, Decimal("1400"))
        self.assertEqual(self.item.discount_percent, 7)
        self.assertEqual(self.other.current_price, Decimal("250"))

    def test_duplicate_titles_get_unique_slugs(self):
        dup = Item.objects.create(title="Cat Bag", categories="Cat", price=Decimal("10"), stock=1)
        self.assertEqual(dup.slug, "cat-bag-2")


class CatalogueTests(BaseCase):
    def test_home_lists_items_and_search_filters(self):
        r = self.client.get(reverse("store:home"))
        self.assertContains(r, "Cat Bag")
        self.assertContains(r, "Dog Collar")
        r = self.client.get(reverse("store:home"), {"q": "collar"})
        self.assertNotContains(r, "Cat Bag")
        self.assertContains(r, "Dog Collar")

    def test_category_filter(self):
        r = self.client.get(reverse("store:home"), {"category": "Cat"})
        self.assertContains(r, "Cat Bag")
        self.assertNotContains(r, "Dog Collar")

    def test_product_page(self):
        self.assertContains(self.client.get(self.item.get_absolute_url()), "In Stock (5 available)")


class CartTests(BaseCase):
    def test_anonymous_add_redirects_to_login(self):
        r = self.client.post(reverse("store:add_to_cart", args=[self.item.slug]))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse("accounts:login"), r.url)
        self.assertEqual(Order.objects.count(), 0)

    def test_add_increase_decrease_remove(self):
        self.client.login(username="rifat", password="pass12345!")
        self.client.post(reverse("store:add_to_cart", args=[self.item.slug]))
        cart = Order.objects.get(user=self.user, ordered=False)
        self.assertEqual(cart.items.get().quantity, 1)
        self.client.post(reverse("store:increase_quantity", args=[self.item.slug]))
        self.assertEqual(cart.items.get().quantity, 2)
        self.client.post(reverse("store:decrease_quantity", args=[self.item.slug]))
        self.assertEqual(cart.items.get().quantity, 1)
        self.client.post(reverse("store:remove_from_cart", args=[self.item.slug]))
        self.assertEqual(cart.items.count(), 0)

    def test_quantity_capped_at_stock(self):
        self.client.login(username="rifat", password="pass12345!")
        self.client.post(reverse("store:add_to_cart", args=[self.other.slug]))
        for _ in range(5):
            self.client.post(reverse("store:increase_quantity", args=[self.other.slug]))
        self.assertEqual(Order.objects.get(user=self.user).items.get().quantity, 2)

    def test_summary_totals(self):
        self.client.login(username="rifat", password="pass12345!")
        self.client.post(reverse("store:add_to_cart", args=[self.item.slug]))
        self.client.post(reverse("store:increase_quantity", args=[self.item.slug]))
        cart = Order.objects.get(user=self.user)
        self.assertEqual(cart.subtotal(), Decimal("2800.00"))
        self.assertEqual(cart.tax(), Decimal("140.00"))
        self.assertEqual(cart.total(), Decimal("2940.00"))

    def test_cart_requires_login(self):
        self.assertEqual(self.client.get(reverse("store:cart")).status_code, 302)


class CheckoutTests(BaseCase):
    def setUp(self):
        super().setUp()
        self.client.login(username="rifat", password="pass12345!")
        self.client.post(reverse("store:add_to_cart", args=[self.item.slug]))
        self.client.post(reverse("store:increase_quantity", args=[self.item.slug]))

    def test_cod_checkout_creates_order_and_reduces_stock(self):
        r = self.client.post(reverse("store:checkout"), CHECKOUT_DATA)
        co = CustomerOrder.objects.get()
        self.assertRedirects(r, reverse("store:order_confirmation", args=[co.pk]))
        self.assertEqual(co.order_total, Decimal("2940.00"))
        self.assertEqual(co.status, "PENDING")
        self.item.refresh_from_db()
        self.assertEqual(self.item.stock, 3)
        self.assertTrue(Order.objects.get().ordered)
        self.assertEqual(co.orderitem_set.get().unit_price, Decimal("1400.00"))
        self.assertEqual(len(mail.outbox), 1)

    def test_bkash_requires_number_and_transaction(self):
        data = dict(CHECKOUT_DATA, payment_method="BKASH")
        r = self.client.post(reverse("store:checkout"), data)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(CustomerOrder.objects.count(), 0)
        data.update(bkash_number="01812345678", bkash_transaction="9A8B7C6D5E")
        self.client.post(reverse("store:checkout"), data)
        self.assertEqual(CustomerOrder.objects.get().bkash_transaction, "9A8B7C6D5E")

    def test_invalid_phone_rejected(self):
        r = self.client.post(reverse("store:checkout"), dict(CHECKOUT_DATA, phone="12345"))
        self.assertEqual(CustomerOrder.objects.count(), 0)
        self.assertContains(r, "valid Bangladeshi mobile number")

    def test_insufficient_stock_blocks_order(self):
        Item.objects.filter(pk=self.item.pk).update(stock=1)
        self.client.post(reverse("store:checkout"), CHECKOUT_DATA)
        self.assertEqual(CustomerOrder.objects.count(), 0)

    def test_confirmation_only_visible_to_owner(self):
        self.client.post(reverse("store:checkout"), CHECKOUT_DATA)
        co = CustomerOrder.objects.get()
        User.objects.create_user("other", password="pass12345!")
        self.client.login(username="other", password="pass12345!")
        self.assertEqual(self.client.get(reverse("store:order_confirmation", args=[co.pk])).status_code, 404)

    def test_empty_cart_redirects(self):
        self.client.post(reverse("store:checkout"), CHECKOUT_DATA)  # empties the cart
        self.assertRedirects(self.client.get(reverse("store:checkout")), reverse("store:home"))


class ContactTests(TestCase):
    def test_contact_form_saves_message(self):
        r = self.client.post(reverse("store:contact"), {"name": "A", "email": "a@b.com", "message": "Hello"})
        self.assertRedirects(r, reverse("store:contact"))
        self.assertEqual(ContactMessage.objects.count(), 1)
