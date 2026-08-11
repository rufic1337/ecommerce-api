import random

from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import Category, Product
from orders.models import Order, OrderItem
from reviews.models import Review
from users.models import User

CATEGORIES = ["Electronics", "Home & Kitchen", "Books", "Sportswear", "Toys"]

PRODUCT_NAMES = {
    "Electronics": ["Wireless Headphones", "4K Monitor", "Mechanical Keyboard", "USB-C Hub", "Smartwatch"],
    "Home & Kitchen": ["French Press", "Cast Iron Skillet", "Air Fryer", "Knife Set", "Blender"],
    "Books": ["Clean Code", "The Pragmatic Programmer", "Design Patterns", "Deep Work", "Atomic Habits"],
    "Sportswear": ["Running Shoes", "Yoga Mat", "Compression Shirt", "Water Bottle", "Gym Bag"],
    "Toys": ["Building Blocks", "RC Car", "Puzzle 1000pc", "Board Game", "Plush Bear"],
}

REVIEW_COMMENTS = [
    "Exactly as described, fast shipping.",
    "Good value for the price.",
    "Works great, would buy again.",
    "Decent, but packaging could be better.",
    "Exceeded my expectations!",
]


class Command(BaseCommand):
    help = "Populate the database with demo categories, products, users, orders and reviews."

    def add_arguments(self, parser):
        parser.add_argument("--flush", action="store_true", help="Delete existing demo data first.")

    @transaction.atomic
    def handle(self, *args, **options):
        if options["flush"]:
            Review.objects.all().delete()
            OrderItem.objects.all().delete()
            Order.objects.all().delete()
            Product.objects.all().delete()
            Category.objects.all().delete()
            User.objects.filter(is_superuser=False).delete()
            self.stdout.write(self.style.WARNING("Cleared existing demo data."))

        demo_user, created = User.objects.get_or_create(
            email="demo@example.com",
            defaults={"first_name": "Demo", "last_name": "User"},
        )
        if created:
            demo_user.set_password("demopass123")
            demo_user.save()

        categories = {}
        for name in CATEGORIES:
            categories[name], _ = Category.objects.get_or_create(name=name)

        products = []
        for cat_name, names in PRODUCT_NAMES.items():
            for name in names:
                product, _ = Product.objects.get_or_create(
                    name=name,
                    defaults={
                        "category": categories[cat_name],
                        "description": f"A great {name.lower()} for your everyday needs.",
                        "price": round(random.uniform(9.99, 299.99), 2),
                        "stock": random.randint(0, 50),
                    },
                )
                products.append(product)

        for product in random.sample(products, k=min(10, len(products))):
            Review.objects.get_or_create(
                product=product,
                user=demo_user,
                defaults={
                    "rating": random.randint(3, 5),
                    "comment": random.choice(REVIEW_COMMENTS),
                },
            )

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {len(categories)} categories, {len(products)} products. "
            f"Demo login: demo@example.com / demopass123"
        ))
