# UrbanThread — Technical Specification

## 1. Overview & Architecture

**UrbanThread** is a full-stack, production-ready e-commerce web application for an urban streetwear clothing brand. It is built as a monolithic **Django** application with **PostgreSQL** as the primary relational database and **Bootstrap 5** (via CDN) for a responsive, mobile-first frontend.

### Technology Stack
| Layer | Technology |
| :--- | :--- |
| **Backend Framework** | Python 3.11+, Django 5.x |
| **Database** | PostgreSQL 15+ (`psycopg[binary]`) |
| **Frontend** | Django Templates (HTML5), Bootstrap 5.3 (CDN), Bootstrap Icons (CDN), Custom CSS/JS |
| **Media & Images** | Pillow (`ImageField` for product/category imagery) |
| **Payments** | Stripe Python SDK (`stripe`) — Test Mode (with built-in simulated test checkout fallback when test API keys are not configured) |
| **Configuration & Secrets** | `python-dotenv` (`.env` environment variables) |
| **Email** | Django Console Email Backend (development) / SMTP-ready (production) |
| **Static Files (Prod)** | WhiteNoise |

---

## 2. Project Structure

```text
UrbanThrea/
├── manage.py
├── requirements.txt
├── .env.example
├── README.md
├── Technical_Specification.md
├── urbanthread/                  # Core Django project configuration
│   ├── __init__.py
│   ├── settings.py               # Environment-driven settings, DB, auth, email, Stripe
│   ├── urls.py                   # Root URL dispatcher + custom admin site
│   ├── wsgi.py
│   └── asgi.py
├── store/                        # Catalog, storefront, search, reviews, wishlist, static pages
│   ├── admin.py                  # Customized Product, Category, Review admin + analytics
│   ├── forms.py                  # ReviewForm, ContactForm
│   ├── management/
│   │   └── commands/
│   │       └── seed_data.py      # Seeds categories, products, variants, images, superuser
│   ├── migrations/
│   ├── models.py                 # Category, Product, ProductImage, ProductVariant, Review, WishlistItem
│   ├── urls.py
│   └── views.py                  # Home, PLP, PDP, Search, Wishlist, Static pages
├── cart/                         # Session-based shopping cart
│   ├── cart.py                   # Cart helper class (add, update, remove, totals)
│   ├── context_processors.py     # Global cart item count for navbar
│   ├── urls.py
│   └── views.py                  # Cart detail, add, update, remove
├── orders/                       # Checkout, Stripe test mode, order lifecycle
│   ├── admin.py                  # Order & OrderItem admin with status updates
│   ├── forms.py                  # CheckoutForm (guest + authenticated)
│   ├── migrations/
│   ├── models.py                 # Order, OrderItem
│   ├── urls.py
│   └── views.py                  # Checkout, simulated Stripe payment, confirmation, email
├── accounts/                     # User authentication, profiles, addresses, dashboard
│   ├── admin.py                  # UserProfile & Address admin
│   ├── forms.py                  # RegisterForm, UserProfileForm, AddressForm
│   ├── migrations/
│   ├── models.py                 # UserProfile, Address
│   ├── signals.py                # Auto-create UserProfile on User creation
│   ├── urls.py
│   └── views.py                  # Register, Login, Logout, Password Reset, Dashboard, Order Tracking
├── templates/
│   ├── base.html                 # Shared navbar, search bar, cart badge, footer, Bootstrap 5 CDN
│   ├── admin/
│   │   └── index.html            # Customized Django Admin dashboard with analytics & low-stock alerts
│   ├── store/                    # home.html, product_list.html, product_detail.html, wishlist.html, static pages
│   ├── cart/                     # cart_detail.html
│   ├── orders/                   # checkout.html, payment_simulate.html, order_success.html, emails/
│   └── accounts/                 # login.html, register.html, dashboard.html, order_detail.html, password_reset_*
├── static/
│   ├── css/
│   │   └── styles.css            # Brand theme, typography, card hover effects, responsive tweaks
│   └── js/
│       └── main.js               # Gallery switcher, variant stock check, cart quantity helpers
└── media/                        # Uploaded product & category images
```

---

## 3. Database Schema

### 3.1 `store` App Models

#### `Category`
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary key |
| `name` | `CharField(120)` | Unique, e.g., *Oversized T-Shirts*, *Hoodies*, *Cargos* |
| `slug` | `SlugField(140)` | Unique, auto-populated from `name` |
| `description` | `TextField` | Optional |
| `image` | `ImageField` | Optional (`upload_to='categories/'`) |
| `is_active` | `BooleanField` | Default `True` |
| `created_at` | `DateTimeField` | `auto_now_add=True` |

#### `Product`
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary key |
| `category` | `ForeignKey(Category)` | `on_delete=models.PROTECT`, `related_name='products'` |
| `name` | `CharField(200)` | Required |
| `slug` | `SlugField(220)` | Unique |
| `description` | `TextField` | Rich product details, fabric, fit notes |
| `price` | `DecimalField(10, 2)` | Base price |
| `size_chart` | `TextField` | Optional structured size guide / measurements |
| `is_bestseller` | `BooleanField` | Default `False` (featured in Bestsellers carousel) |
| `is_new_arrival` | `BooleanField` | Default `False` (featured in New Arrivals section) |
| `is_active` | `BooleanField` | Default `True` |
| `created_at` | `DateTimeField` | `auto_now_add=True` |
| `updated_at` | `DateTimeField` | `auto_now=True` |

#### `ProductImage`
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary key |
| `product` | `ForeignKey(Product)` | `on_delete=models.CASCADE`, `related_name='images'` |
| `image` | `ImageField` | `upload_to='products/'` |
| `alt_text` | `CharField(200)` | Optional |
| `is_primary` | `BooleanField` | Default `False` |
| `display_order` | `PositiveIntegerField` | Default `0` |

#### `ProductVariant`
Tracks stock per `(product, size, color)` combination.
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary key |
| `product` | `ForeignKey(Product)` | `on_delete=models.CASCADE`, `related_name='variants'` |
| `size` | `CharField(10)` | Choices: `XS`, `S`, `M`, `L`, `XL`, `XXL` |
| `color` | `CharField(50)` | e.g., `Obsidian Black`, `Heather Grey`, `Olive` |
| `color_hex` | `CharField(7)` | Optional hex code (e.g., `#111111`) for color swatches |
| `sku` | `CharField(64)` | Unique |
| `stock_quantity` | `PositiveIntegerField` | Default `0` |
| **Meta** | `unique_together` | `('product', 'size', 'color')` |

#### `Review`
Only verified purchasers (users with a paid/non-cancelled order containing the product) may submit a review.
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary key |
| `product` | `ForeignKey(Product)` | `on_delete=models.CASCADE`, `related_name='reviews'` |
| `user` | `ForeignKey(User)` | `on_delete=models.CASCADE`, `related_name='reviews'` |
| `rating` | `PositiveSmallIntegerField` | Validators: `MinValueValidator(1)`, `MaxValueValidator(5)` |
| `title` | `CharField(120)` | Short review headline |
| `comment` | `TextField` | Review body |
| `is_verified_purchase` | `BooleanField` | Default `True` (verified at submission) |
| `created_at` | `DateTimeField` | `auto_now_add=True` |
| **Meta** | `unique_together` | `('product', 'user')` (one review per user per product) |

#### `WishlistItem`
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary key |
| `user` | `ForeignKey(User)` | `on_delete=models.CASCADE`, `related_name='wishlist_items'` |
| `product` | `ForeignKey(Product)` | `on_delete=models.CASCADE`, `related_name='wishlisted_by'` |
| `created_at` | `DateTimeField` | `auto_now_add=True` |
| **Meta** | `unique_together` | `('user', 'product')` |

---

### 3.2 `accounts` App Models

#### `UserProfile`
Extends Django's built-in `django.contrib.auth.models.User`.
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary key |
| `user` | `OneToOneField(User)` | `on_delete=models.CASCADE`, `related_name='profile'` |
| `phone` | `CharField(20)` | Optional |
| `newsletter_opt_in` | `BooleanField` | Default `False` |
| `created_at` | `DateTimeField` | `auto_now_add=True` |
| `updated_at` | `DateTimeField` | `auto_now=True` |

#### `Address`
Saved shipping addresses for logged-in users.
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary key |
| `user` | `ForeignKey(User)` | `on_delete=models.CASCADE`, `related_name='addresses'` |
| `full_name` | `CharField(150)` | Required |
| `phone` | `CharField(20)` | Required |
| `address_line_1` | `CharField(255)` | Required |
| `address_line_2` | `CharField(255)` | Optional |
| `city` | `CharField(100)` | Required |
| `state` | `CharField(100)` | Required |
| `postal_code` | `CharField(20)` | Required |
| `country` | `CharField(100)` | Default `'United States'` |
| `is_default` | `BooleanField` | Default `False` |

---

### 3.3 `orders` App Models

#### `Order`
Supports both authenticated users and guest checkout.
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary key |
| `order_number` | `CharField(32)` | Unique, auto-generated (e.g., `UT-20261204-XXXX`) |
| `user` | `ForeignKey(User)` | `null=True, blank=True, on_delete=models.SET_NULL` |
| `email` | `EmailField` | Required for order confirmation |
| `full_name` | `CharField(150)` | Required |
| `phone` | `CharField(20)` | Required |
| `address_line_1` | `CharField(255)` | Required |
| `address_line_2` | `CharField(255)` | Optional |
| `city` | `CharField(100)` | Required |
| `state` | `CharField(100)` | Required |
| `postal_code` | `CharField(20)` | Required |
| `country` | `CharField(100)` | Required |
| `status` | `CharField(20)` | Choices: `Processing`, `Shipped`, `Delivered`, `Cancelled` |
| `payment_status` | `CharField(20)` | Choices: `Pending`, `Paid`, `Failed` |
| `stripe_session_id` | `CharField(255)` | Optional (Stripe Checkout / PaymentIntent ID) |
| `subtotal` | `DecimalField(10, 2)` | Required |
| `shipping_cost` | `DecimalField(10, 2)` | Default `0.00` (e.g., free over threshold) |
| `total_amount` | `DecimalField(10, 2)` | Required |
| `created_at` | `DateTimeField` | `auto_now_add=True` |
| `updated_at` | `DateTimeField` | `auto_now=True` |

#### `OrderItem`
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary key |
| `order` | `ForeignKey(Order)` | `on_delete=models.CASCADE`, `related_name='items'` |
| `product` | `ForeignKey(Product)` | `on_delete=models.SET_NULL, null=True` |
| `variant` | `ForeignKey(ProductVariant)` | `on_delete=models.SET_NULL, null=True` |
| `product_name` | `CharField(200)` | Snapshot at purchase time |
| `size` | `CharField(10)` | Snapshot at purchase time |
| `color` | `CharField(50)` | Snapshot at purchase time |
| `unit_price` | `DecimalField(10, 2)` | Snapshot at purchase time |
| `quantity` | `PositiveIntegerField` | Default `1` |
| `line_total` | `DecimalField(10, 2)` | `unit_price * quantity` |

---

## 4. URL Routes

### 4.1 Root (`urbanthread/urls.py`)
| Path | Target | Notes |
| :--- | :--- | :--- |
| `/admin/` | Custom `UrbanThreadAdminSite` | Superuser-only access + analytics dashboard |
| `/` | `store.urls` | Storefront, PLP, PDP, search, wishlist, static pages |
| `/cart/` | `cart.urls` | Shopping cart operations |
| `/orders/` | `orders.urls` | Checkout, Stripe test payment, order confirmation |
| `/accounts/` | `accounts.urls` | Auth, password reset, user dashboard, addresses |

### 4.2 `store` App (`store/urls.py`)
| Path | Name | View | Description |
| :--- | :--- | :--- | :--- |
| `/` | `store:home` | `home_view` | Hero banner, Bestsellers carousel, New Arrivals |
| `/shop/` | `store:product_list` | `product_list_view` | PLP with category, size, color, and search query filters |
| `/product/<slug:slug>/` | `store:product_detail` | `product_detail_view` | PDP with gallery, variant selector, size chart, reviews |
| `/product/<slug:slug>/review/` | `store:submit_review` | `submit_review_view` | POST verified-purchaser review |
| `/wishlist/` | `store:wishlist` | `wishlist_view` | Logged-in user's saved items |
| `/wishlist/toggle/<int:product_id>/` | `store:toggle_wishlist` | `toggle_wishlist_view` | Add/remove product from wishlist |
| `/about/` | `store:about` | `TemplateView` | About Us page |
| `/contact/` | `store:contact` | `contact_view` | Contact page & inquiry form |
| `/faqs/` | `store:faqs` | `TemplateView` | FAQs page |
| `/return-policy/` | `store:return_policy` | `TemplateView` | Return Policy page |

### 4.3 `cart` App (`cart/urls.py`)
| Path | Name | View | Description |
| :--- | :--- | :--- | :--- |
| `/cart/` | `cart:detail` | `cart_detail_view` | View cart items, subtotal, quantity controls |
| `/cart/add/` | `cart:add` | `cart_add_view` | Add variant to cart (supports Add to Cart & Buy Now redirect) |
| `/cart/update/<int:variant_id>/` | `cart:update` | `cart_update_view` | Update item quantity |
| `/cart/remove/<int:variant_id>/` | `cart:remove` | `cart_remove_view` | Remove item from cart |

### 4.4 `orders` App (`orders/urls.py`)
| Path | Name | View | Description |
| :--- | :--- | :--- | :--- |
| `/orders/checkout/` | `orders:checkout` | `checkout_view` | Shipping form (guest + logged-in saved address selection) |
| `/orders/payment/<str:order_number>/` | `orders:payment` | `payment_view` | Stripe Test Mode checkout / simulated test card gateway |
| `/orders/success/<str:order_number>/` | `orders:success` | `order_success_view` | Payment confirmation, stock deduction, confirmation email |
| `/orders/cancel/<str:order_number>/` | `orders:cancel` | `order_cancel_view` | Cancelled/failed payment handler |

### 4.5 `accounts` App (`accounts/urls.py`)
| Path | Name | View | Description |
| :--- | :--- | :--- | :--- |
| `/accounts/register/` | `accounts:register` | `register_view` | User registration |
| `/accounts/login/` | `accounts:login` | `LoginView` | User login |
| `/accounts/logout/` | `accounts:logout` | `LogoutView` | User logout |
| `/accounts/password-reset/` | `accounts:password_reset` | `PasswordResetView` | Password reset request (console email) |
| `/accounts/password-reset/done/` | `accounts:password_reset_done` | `PasswordResetDoneView` | Confirmation message |
| `/accounts/reset/<uidb64>/<token>/` | `accounts:password_reset_confirm` | `PasswordResetConfirmView` | Set new password |
| `/accounts/reset/done/` | `accounts:password_reset_complete` | `PasswordResetCompleteView` | Reset complete |
| `/accounts/dashboard/` | `accounts:dashboard` | `dashboard_view` | Profile, order history, order status tracking |
| `/accounts/orders/<str:order_number>/` | `accounts:order_detail` | `order_detail_view` | Detailed order view & tracking timeline |
| `/accounts/addresses/` | `accounts:address_list` | `address_list_view` | Manage saved shipping addresses (add/edit/delete/default) |

---

## 5. Key Functional & Security Details

1. **Superuser-Only Admin Panel**:
   - Custom `UrbanThreadAdminSite` overrides `has_permission(self, request)` to require `request.user.is_active and request.user.is_superuser`.
   - Custom admin index view injects live analytics:
     - **Total Sales** (sum of `total_amount` for paid orders)
     - **Total Orders** (count of orders + breakdown by status)
     - **Low-Stock Alerts** (`ProductVariant` records with `stock_quantity <= 5`)
   - `ProductAdmin` includes inline `ProductImageInline` (multiple image uploads) and `ProductVariantInline` (sizes, colors, SKU, stock).
   - `OrderAdmin` includes inline `OrderItemInline`, list filters (`status`, `payment_status`, `created_at`), and bulk status update actions (`Mark as Shipped`, `Mark as Delivered`).

2. **Verified-Purchaser-Only Reviews**:
   - Before displaying the review form on the PDP or accepting a POST to `store:submit_review`, the view checks whether `request.user` is authenticated and has at least one `OrderItem` where `order__user=request.user`, `order__payment_status='Paid'`, and `order__status != 'Cancelled'` for that product.

3. **Cart, Stock Validation & Checkout**:
   - Cart stores `variant_id` and `quantity` in Django's session.
   - Adding/updating checks `ProductVariant.stock_quantity`.
   - "Buy Now" adds the selected variant and redirects straight to `/orders/checkout/`.
   - On successful payment, stock is atomically decremented (`F('stock_quantity') - qty` inside `transaction.atomic()`), cart is cleared, and an order confirmation email is sent via Django's console email backend.

4. **Security & Standards**:
   - CSRF middleware enabled on all POST forms.
   - Django's default PBKDF2 password hashing.
   - All secrets (`SECRET_KEY`, `DB_*`, `STRIPE_*`) loaded from environment variables via `.env`.
   - PEP 8 compliant code with docstrings and inline comments.
