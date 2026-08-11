from django.db import transaction
from django.db.models import F
from rest_framework import mixins, permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from cart.models import Cart
from catalog.models import Product

from .models import Order, OrderItem
from .serializers import CheckoutSerializer, OrderSerializer, OrderStatusUpdateSerializer


class OrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        base = Order.objects.prefetch_related("items")
        if user.is_staff:
            return base.all()
        return base.filter(user=user)

    @action(detail=False, methods=["post"])
    def checkout(self, request):
        cart = Cart.objects.filter(user=request.user).prefetch_related("items__product").first()
        if not cart or not cart.items.exists():
            raise serializers.ValidationError({"cart": "Your cart is empty."})

        shipping = CheckoutSerializer(data=request.data)
        shipping.is_valid(raise_exception=True)

        with transaction.atomic():
            cart_items = list(cart.items.select_for_update().select_related("product"))
            for item in cart_items:
                product = Product.objects.select_for_update().get(pk=item.product_id)
                if item.quantity > product.stock:
                    raise serializers.ValidationError(
                        {"cart": f"Only {product.stock} unit(s) of {product.name} in stock."}
                    )

            order = Order.objects.create(user=request.user, **shipping.validated_data)
            total = 0
            for item in cart_items:
                product = item.product
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    product_name=product.name,
                    unit_price=product.price,
                    quantity=item.quantity,
                )
                Product.objects.filter(pk=product.pk).update(stock=F("stock") - item.quantity)
                total += product.price * item.quantity

            order.total_price = total
            order.status = Order.Status.PAID
            order.save(update_fields=["total_price", "status"])
            cart.items.all().delete()

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["patch"], permission_classes=[permissions.IsAdminUser])
    def status_transition(self, request, pk=None):
        order = self.get_object()
        serializer = OrderStatusUpdateSerializer(order, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(OrderSerializer(order).data)
