import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from catalog.factories import ProductFactory
from users.factories import UserFactory

from .models import Review

pytestmark = pytest.mark.django_db


def authed_client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


class TestReviews:
    def test_create_review(self):
        user = UserFactory()
        product = ProductFactory()
        client = authed_client(user)
        response = client.post(
            reverse("review-list"), {"product": product.id, "rating": 5, "comment": "Great!"}
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert Review.objects.filter(product=product, user=user).exists()

    def test_cannot_review_same_product_twice(self):
        user = UserFactory()
        product = ProductFactory()
        Review.objects.create(product=product, user=user, rating=4)
        client = authed_client(user)
        response = client.post(reverse("review-list"), {"product": product.id, "rating": 5})
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_average_rating_reflected_on_product_detail(self):
        product = ProductFactory()
        user_a, user_b = UserFactory(), UserFactory()
        Review.objects.create(product=product, user=user_a, rating=4)
        Review.objects.create(product=product, user=user_b, rating=2)

        client = APIClient()
        response = client.get(reverse("product-detail", kwargs={"slug": product.slug}))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["average_rating"] == 3.0
        assert response.data["review_count"] == 2

    def test_anon_cannot_create_review(self):
        product = ProductFactory()
        client = APIClient()
        response = client.post(reverse("review-list"), {"product": product.id, "rating": 5})
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
