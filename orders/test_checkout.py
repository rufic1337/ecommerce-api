import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from catalog.factories import ProductFactory
from users.factories import UserFactory

from .models import Order

pytestmark = pytest.mark.django_db

SHIPPING = {
    "shipping_full_name": "Jane Doe",
    "shipping_line1": "123 Main St",
    "shipping_city": "Metropolis",
    "shipping_postal_code": "00001",
    "shipping_country": "USA",
}


def authed_client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


class TestCheckout:
    def test_checkout_empty_cart_fails(self):
        user = UserFactory()
        client = authed_client(user)
        response = client.post(reverse("order-checkout"), SHIPPING)
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_checkout_creates_order_and_decrements_stock(self):
        user = UserFactory()
        product = ProductFactory(stock=10, price="20.00")
        client = authed_client(user)

        client.post(reverse("cart-item-list"), {"product_id": product.id, "quantity": 3})
        response = client.post(reverse("order-checkout"), SHIPPING)

        assert response.status_code == status.HTTP_201_CREATED
        product.refresh_from_db()
        assert product.stock == 7

        order = Order.objects.get(user=user)
        assert order.status == Order.Status.PAID
        assert str(order.total_price) == "60.00"
        assert order.items.count() == 1

        cart_response = client.get(reverse("cart"))
        assert cart_response.data["total_items"] == 0

    def test_checkout_fails_when_quantity_exceeds_stock(self):
        user = UserFactory()
        product = ProductFactory(stock=2)
        client = authed_client(user)

        client.post(reverse("cart-item-list"), {"product_id": product.id, "quantity": 2})
        product.stock = 1
        product.save(update_fields=["stock"])

        response = client.post(reverse("order-checkout"), SHIPPING)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        product.refresh_from_db()
        assert product.stock == 1

    def test_user_only_sees_own_orders(self):
        user_a = UserFactory()
        user_b = UserFactory()
        product = ProductFactory(stock=10)

        client_a = authed_client(user_a)
        client_a.post(reverse("cart-item-list"), {"product_id": product.id, "quantity": 1})
        client_a.post(reverse("order-checkout"), SHIPPING)

        client_b = authed_client(user_b)
        response = client_b.get(reverse("order-list"))
        assert response.data["count"] == 0


class TestCart:
    def test_adding_same_product_twice_merges_quantity(self):
        user = UserFactory()
        product = ProductFactory(stock=10)
        client = authed_client(user)

        client.post(reverse("cart-item-list"), {"product_id": product.id, "quantity": 2})
        client.post(reverse("cart-item-list"), {"product_id": product.id, "quantity": 3})

        response = client.get(reverse("cart"))
        assert response.data["total_items"] == 5
        assert len(response.data["items"]) == 1

    def test_cannot_add_more_than_stock(self):
        user = UserFactory()
        product = ProductFactory(stock=2)
        client = authed_client(user)

        response = client.post(reverse("cart-item-list"), {"product_id": product.id, "quantity": 5})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
