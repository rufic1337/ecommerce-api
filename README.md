# E-commerce REST API

![CI](https://github.com/rufic1337/ecommerce-api/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![DRF](https://img.shields.io/badge/DRF-3.15-A30000)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

A production-shaped Django REST Framework backend for an online store: browse products, manage a cart, check out into an order, and leave reviews. Built to demonstrate backend fundamentals a client can verify in minutes — JWT auth, real permission boundaries, a transactional checkout, automated tests, and a one-command Docker setup.

**Live demo:** _add your deployed URL here after following the [Deployment](#deployment) section_
**API docs (Swagger UI):** `/api/docs/`

## Features

- **JWT authentication** (`djangorestframework-simplejwt`) with a custom, email-based `User` model
- **Catalog**: categories, products, images, full-text search, filtering (price range, category, in-stock), pagination
- **Cart → Checkout → Order**: server-side stock validation, atomic checkout (`select_for_update`) that converts a cart into an order and decrements stock in one transaction
- **Reviews** with per-user uniqueness and average rating aggregated via the ORM (`Avg`/`Count` annotations, no N+1 queries)
- **Permissions**: read-only for anonymous users, write access scoped to owners or staff (`IsAdminOrReadOnly`, `IsOwnerOrReadOnly`)
- **OpenAPI schema + Swagger UI** via `drf-spectacular`
- **23 automated tests** (`pytest-django` + `factory_boy`) covering auth, permissions, the checkout flow, and rating aggregation
- **Dockerized**: multi-stage image, `docker-compose` with Postgres, non-root container user, `gunicorn` + `whitenoise`
- **CI**: GitHub Actions runs migration checks and the full test suite against Postgres on every push

## Architecture

```mermaid
erDiagram
    USER ||--o{ SHIPPING_ADDRESS : has
    USER ||--o| CART : owns
    USER ||--o{ ORDER : places
    USER ||--o{ REVIEW : writes
    CATEGORY ||--o{ PRODUCT : contains
    PRODUCT ||--o{ PRODUCT_IMAGE : has
    PRODUCT ||--o{ CART_ITEM : "referenced by"
    PRODUCT ||--o{ ORDER_ITEM : "referenced by"
    PRODUCT ||--o{ REVIEW : receives
    CART ||--o{ CART_ITEM : contains
    ORDER ||--o{ ORDER_ITEM : contains
```

Five focused Django apps: `users`, `catalog`, `cart`, `orders`, `reviews` — each owns its models, serializers, permissions and routes.

## Tech stack

Python · Django · Django REST Framework · PostgreSQL · Simple JWT · django-filter · drf-spectacular · Docker · GitHub Actions · pytest

## Quick start (Docker — recommended)

```bash
git clone https://github.com/rufic1337/ecommerce-api.git
cd ecommerce-api
cp .env.example .env
docker compose up --build
```

The API is now at `http://localhost:8000/api/`, docs at `http://localhost:8000/api/docs/`.

Seed some demo data (products, categories, a demo user):

```bash
docker compose exec web python manage.py seed_demo_data
# demo login: demo@example.com / demopass123
```

## Quick start (bare metal)

```bash
python -m venv .venv
source .venv/bin/activate   # .venv\Scripts\activate on Windows
pip install -r requirements.txt
cp .env.example .env        # remove/comment DATABASE_URL to use local SQLite
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

## Running tests

```bash
pytest -q
```

## API overview

All endpoints are prefixed with `/api/`. Full interactive docs at `/api/docs/`.

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | `/auth/register/` | Create an account | – |
| POST | `/auth/login/` | Obtain JWT access/refresh tokens | – |
| POST | `/auth/refresh/` | Refresh an access token | – |
| GET/PATCH | `/users/me/` | View/update current user | required |
| GET/POST | `/users/addresses/` | List/add shipping addresses | required |
| GET | `/categories/` | List categories | – |
| GET | `/products/` | List products (search, filter, paginate) | – |
| GET | `/products/{slug}/` | Product detail with rating | – |
| POST | `/products/` | Create product | staff |
| GET | `/cart/` | View current user's cart | required |
| POST | `/cart/items/` | Add item to cart | required |
| PATCH/DELETE | `/cart/items/{id}/` | Update/remove cart item | required (owner) |
| POST | `/orders/checkout/` | Convert cart into an order | required |
| GET | `/orders/` | List own orders (all orders for staff) | required |
| PATCH | `/orders/{id}/status_transition/` | Update order status | staff |
| GET/POST | `/reviews/?product={id}` | List/create reviews for a product | POST required |

## Deployment

The image is a standard `gunicorn` WSGI app with static files served by `whitenoise` — it deploys to any container platform. On **Render** or **Railway**:

1. Create a PostgreSQL instance and copy its connection string into `DATABASE_URL`.
2. Create a web service from this repo (Docker runtime), set `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS` and `DATABASE_URL` as environment variables.
3. The container runs migrations and `collectstatic` automatically on start (see `docker-compose.yml`'s `web` command).

## License

MIT — see [LICENSE](LICENSE).
