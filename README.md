# UrbanThread E-Commerce Platform

A full-stack e-commerce web application for the **UrbanThread** streetwear clothing brand, built with **Django 4.2**, **PostgreSQL**, and **Bootstrap 5**.

## Features
- **Storefront**: Hero banner, Bestsellers carousel, New Arrivals, Category spotlight, Product Listing Page (category/size/color/search filters), and Product Detail Page (multi-image gallery, size chart, variant stock check, Add to Cart & Buy Now).
- **Shopping Cart & Checkout**: Session-based cart with quantity updates, guest & logged-in checkout, saved shipping addresses, and Stripe Test Mode integration (with a built-in simulated test checkout when Stripe API keys are not set).
- **Accounts & Verified Reviews**: Registration, login, password reset (console email backend), customer dashboard with order tracking, wishlist, and verified-purchaser-only product reviews.
- **Superuser-Only Admin Panel**: Customized Django Admin (`/admin/`) restricted strictly to superusers, featuring live store analytics (total paid sales, order counts, low-stock alerts), inline multi-image & variant stock management, and bulk order status actions.

---

## Local Setup & Run Instructions

### 1. Prerequisites
- Python 3.8+ (3.11 recommended)
- PostgreSQL 15+

### 2. Create PostgreSQL Database
```sql
CREATE DATABASE urbanthread_db;
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and update values as needed:
```bash
cp .env.example .env
```

### 4. Install Dependencies & Run Migrations
```bash
python -m venv venv
# Windows:
.\venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
```

### 5. Run the Development Server
```bash
python manage.py runserver
```
- **Storefront**: `http://127.0.0.1:8000/`
- **Admin Panel**: `http://127.0.0.1:8000/admin/`
  - Seeded Superuser: `admin` / `AdminPass123!`
  - Seeded Customer: `alex` / `Customer123!`

---

## Production Deployment Notes
1. Set `DEBUG=False` and configure a strong `SECRET_KEY` and `ALLOWED_HOSTS` in `.env`.
2. Provide live/test `STRIPE_SECRET_KEY` and `STRIPE_PUBLIC_KEY` in `.env` and configure an SMTP `EMAIL_BACKEND`.
3. Run `python manage.py collectstatic --noinput` (served via WhiteNoise).
4. Serve the WSGI app (`urbanthread.wsgi:application`) behind Gunicorn/Waitress and Nginx/reverse proxy with HTTPS.
