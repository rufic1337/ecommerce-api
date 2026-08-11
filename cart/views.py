from rest_framework import generics, permissions, serializers, viewsets

from .models import Cart, CartItem
from .serializers import CartItemSerializer, CartSerializer


class CartView(generics.RetrieveAPIView):
    serializer_class = CartSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        cart, _ = Cart.objects.get_or_create(user=self.request.user)
        return cart


class CartItemViewSet(viewsets.ModelViewSet):
    serializer_class = CartItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CartItem.objects.filter(cart__user=self.request.user).select_related("product")

    def perform_create(self, serializer):
        cart, _ = Cart.objects.get_or_create(user=self.request.user)
        product = serializer.validated_data["product"]
        existing = CartItem.objects.filter(cart=cart, product=product).first()
        if existing:
            new_quantity = existing.quantity + serializer.validated_data["quantity"]
            if new_quantity > product.stock:
                raise serializers.ValidationError(
                    {"quantity": f"Only {product.stock} unit(s) of {product.name} in stock."}
                )
            existing.quantity = new_quantity
            existing.save(update_fields=["quantity"])
            serializer.instance = existing
        else:
            serializer.save(cart=cart)
