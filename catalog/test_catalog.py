import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from users.factories import UserFactory

from .factories import CategoryFactory, ProductFactory
from .models import Product

pytestmark = pytest.mark.django_db


class TestProductList:
    def test_list_only_shows_active_products_to_anon(self):
        ProductFactory(is_active=True)
        ProductFactory(is_active=False)
        client = APIClient()
        response = client.get(reverse("product-list"))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1

    def test_filter_by_category(self):
        cat_a = CategoryFactory(name="A")
        cat_b = CategoryFactory(name="B")
        ProductFactory(category=cat_a)
        ProductFactory(category=cat_b)
        client = APIClient()
        response = client.get(reverse("product-list"), {"category": cat_a.slug})
        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1

    def test_price_range_filter(self):
        ProductFactory(price="10.00")
        ProductFactory(price="100.00")
        client = APIClient()
        response = client.get(reverse("product-list"), {"min_price": 50})
        assert response.data["count"] == 1


class TestProductPermissions:
    def test_anon_cannot_create_product(self):
        category = CategoryFactory()
        client = APIClient()
        response = client.post(
            reverse("product-list"),
            {"name": "New", "category_id": category.id, "price": "9.99", "stock": 5},
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_regular_user_cannot_create_product(self):
        user = UserFactory()
        category = CategoryFactory()
        client = APIClient()
        client.force_authenticate(user=user)
        response = client.post(
            reverse("product-list"),
            {"name": "New", "category_id": category.id, "price": "9.99", "stock": 5},
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_staff_can_create_product(self):
        staff = UserFactory(is_staff=True)
        category = CategoryFactory()
        client = APIClient()
        client.force_authenticate(user=staff)
        response = client.post(
            reverse("product-list"),
            {"name": "New Product", "category_id": category.id, "price": "9.99", "stock": 5},
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert Product.objects.filter(name="New Product").exists()
