"""
Management command to seed UrbanThread with stylish streetwear demo products,
garment-silhouette studio images, variants, a superuser, and a sample order.
"""

from decimal import Decimal
from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw, ImageFont

from accounts.models import Address
from orders.models import Order, OrderItem
from store.models import Category, Product, ProductImage, ProductVariant, Review


def _draw_garment_silhouette(draw, garment_type, garment_color, accent_color, variant_view):
    """Draw a clean streetwear garment silhouette in the center of an 800x1000 canvas."""
    if garment_type == 'tee':
        # Oversized boxy t-shirt
        body = [(250, 260), (550, 260), (560, 740), (240, 740)]
        left_sleeve = [(250, 260), (120, 350), (165, 445), (250, 390)]
        right_sleeve = [(550, 260), (680, 350), (635, 445), (550, 390)]
        draw.polygon(left_sleeve, fill=garment_color)
        draw.polygon(right_sleeve, fill=garment_color)
        draw.polygon(body, fill=garment_color)
        # Ribbed crew neck
        draw.arc([340, 230, 460, 300], start=0, end=180, fill=accent_color, width=10)
        # Graphic print
        if variant_view == 1:
            draw.rectangle([320, 380, 480, 520], outline=accent_color, width=5)
            draw.line([(340, 430), (460, 430)], fill=accent_color, width=4)
            draw.line([(340, 470), (430, 470)], fill=accent_color, width=4)
        else:
            draw.ellipse([330, 360, 470, 500], outline=accent_color, width=5)
    elif garment_type == 'hoodie':
        # Boxy hoodie with hood & kangaroo pocket
        body = [(240, 280), (560, 280), (570, 750), (230, 750)]
        left_sleeve = [(240, 280), (110, 450), (170, 530), (245, 400)]
        right_sleeve = [(560, 280), (690, 450), (630, 530), (555, 400)]
        hood = [(310, 280), (340, 175), (460, 175), (490, 280)]
        draw.polygon(hood, fill=garment_color)
        draw.polygon(left_sleeve, fill=garment_color)
        draw.polygon(right_sleeve, fill=garment_color)
        draw.polygon(body, fill=garment_color)
        # Kangaroo pocket
        draw.polygon([(300, 560), (500, 560), (520, 680), (280, 680)], outline=accent_color, width=4)
        # Puff print chest bar
        draw.rectangle([340, 360, 460, 390], fill=accent_color)
    elif garment_type == 'cargo':
        # Wide-leg utility cargo pants
        waist = [(260, 220), (540, 220), (550, 290), (250, 290)]
        left_leg = [(250, 290), (395, 290), (370, 790), (210, 790)]
        right_leg = [(405, 290), (550, 290), (590, 790), (430, 790)]
        draw.polygon(waist, fill=garment_color)
        draw.polygon(left_leg, fill=garment_color)
        draw.polygon(right_leg, fill=garment_color)
        # Cargo pockets
        draw.rectangle([225, 430, 290, 540], outline=accent_color, width=4)
        draw.rectangle([510, 430, 575, 540], outline=accent_color, width=4)
        draw.line([(260, 255), (540, 255)], fill=accent_color, width=3)
    else:
        # Technical jacket
        body = [(240, 250), (560, 250), (565, 740), (235, 740)]
        left_sleeve = [(240, 250), (115, 460), (175, 530), (245, 380)]
        right_sleeve = [(560, 250), (685, 460), (625, 530), (555, 380)]
        collar = [(330, 250), (350, 195), (450, 195), (470, 250)]
        draw.polygon(collar, fill=garment_color)
        draw.polygon(left_sleeve, fill=garment_color)
        draw.polygon(right_sleeve, fill=garment_color)
        draw.polygon(body, fill=garment_color)
        # Center zip & chest pockets
        draw.line([(400, 250), (400, 740)], fill=accent_color, width=5)
        draw.rectangle([280, 350, 360, 430], outline=accent_color, width=4)
        draw.rectangle([440, 350, 520, 430], outline=accent_color, width=4)


def _generate_product_image(label, garment_type, bg_hex, garment_hex, accent_hex, variant_view=1):
    """Generate a studio-style 800x1000 streetwear PNG using Pillow."""
    img = Image.new('RGB', (800, 1000), bg_hex)
    draw = ImageDraw.Draw(img)

    # Subtle studio grid lines
    for x in range(0, 800, 80):
        draw.line([(x, 0), (x, 1000)], fill='#e6e4dc', width=1)
    for y in range(0, 1000, 80):
        draw.line([(0, y), (800, y)], fill='#e6e4dc', width=1)

    # Soft studio pedestal oval
    draw.ellipse([180, 760, 620, 840], fill='#dcd9cf')

    # Draw garment silhouette
    _draw_garment_silhouette(draw, garment_type, garment_hex, accent_hex, variant_view)

    # Brand badge & product label
    font = ImageFont.load_default()
    draw.rectangle([40, 40, 230, 82], fill='#131814')
    draw.text((58, 55), 'URBANTHREAD', fill='#00e68a', font=font)
    draw.text((40, 920), label[:42].upper(), fill='#131814', font=font)

    buf = BytesIO()
    img.save(buf, format='PNG')
    return ContentFile(buf.getvalue())


class Command(BaseCommand):
    help = 'Populate the database with sample UrbanThread products and an admin user.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--refresh-images',
            action='store_true',
            help='Regenerate product images for existing seeded products.',
        )

    def handle(self, *args, **options):
        refresh_images = options.get('refresh_images', False)
        self.stdout.write('Seeding UrbanThread demo data...')

        # 1. Admin Superuser
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser(
                username='admin',
                email='admin@urbanthread.local',
                password='AdminPass123!',
            )
            self.stdout.write(
                self.style.SUCCESS('Created superuser: admin / AdminPass123!')
            )

        # 2. Sample Customer
        customer, created = User.objects.get_or_create(
            username='alex',
            defaults={
                'email': 'alex@example.com',
                'first_name': 'Alex',
                'last_name': 'Rivera',
            },
        )
        if created:
            customer.set_password('Customer123!')
            customer.save()
            Address.objects.create(
                user=customer,
                full_name='Alex Rivera',
                phone='555-0142',
                address_line_1='742 Evergreen Terrace',
                city='Brooklyn',
                state='NY',
                postal_code='11201',
                country='United States',
                is_default=True,
            )

        # 3. Categories
        categories_data = [
            ('Oversized T-Shirts', 'Heavyweight 320GSM boxy tees with dropped shoulders.'),
            ('Hoodies', '450GSM French terry hoodies built for structure and warmth.'),
            ('Cargos', 'Technical ripstop and relaxed-fit utility cargo pants.'),
            ('Jackets', 'Outerwear engineered for urban layering.'),
        ]
        categories = {}
        for name, desc in categories_data:
            cat, _ = Category.objects.get_or_create(
                name=name,
                defaults={'description': desc, 'is_active': True},
            )
            categories[name] = cat

        # 4. 12 Streetwear Demo Products
        products_data = [
            {
                'category': 'Oversized T-Shirts',
                'type': 'tee',
                'name': 'Concrete Heavyweight Boxy Tee',
                'price': Decimal('48.00'),
                'description': 'Cut from 320GSM combed organic cotton with a high-ribbed collar and dropped shoulders.',
                'is_bestseller': True,
                'is_new_arrival': False,
                'garment': '#18181b',
                'accent': '#00e68a',
                'colors': [('Obsidian Black', '#111111'), ('Washed Chalk', '#e5e5e0')],
                'stock': 18,
            },
            {
                'category': 'Oversized T-Shirts',
                'type': 'tee',
                'name': 'Metro Graphic Oversized Tee',
                'price': Decimal('54.00'),
                'description': 'Screen-printed back typography on pigment-dyed heavyweight jersey.',
                'is_bestseller': True,
                'is_new_arrival': True,
                'garment': '#2b2d42',
                'accent': '#edf2f4',
                'colors': [('Slate Navy', '#2b2d42'), ('Ash Grey', '#8d99ae')],
                'stock': 4,
            },
            {
                'category': 'Oversized T-Shirts',
                'type': 'tee',
                'name': 'Acid Wash Puff Print Tee',
                'price': Decimal('58.00'),
                'description': 'Vintage enzyme acid wash with raised 3D puff-ink chest artwork.',
                'is_bestseller': True,
                'is_new_arrival': True,
                'garment': '#3f3f46',
                'accent': '#f97316',
                'colors': [('Charcoal Wash', '#3f3f46'), ('Forest Sage', '#4d6b53')],
                'stock': 22,
            },
            {
                'category': 'Oversized T-Shirts',
                'type': 'tee',
                'name': 'Centre Stage Drop Shoulder Tee',
                'price': Decimal('52.00'),
                'description': 'Relaxed streetwear silhouette with tonal back embroidery.',
                'is_bestseller': False,
                'is_new_arrival': True,
                'garment': '#1e3a2f',
                'accent': '#00e68a',
                'colors': [('Pine Green', '#1e3a2f'), ('Off White', '#f3f2ed')],
                'stock': 16,
            },
            {
                'category': 'Hoodies',
                'type': 'hoodie',
                'name': 'Apex 450GSM Pullover Hoodie',
                'price': Decimal('115.00'),
                'description': 'Double-lined hood, no-drawstring minimalist neckline, and kangaroo pocket.',
                'is_bestseller': True,
                'is_new_arrival': False,
                'garment': '#1f2937',
                'accent': '#00e68a',
                'colors': [('Charcoal', '#222222'), ('Heather Grey', '#9ca3af')],
                'stock': 12,
            },
            {
                'category': 'Hoodies',
                'type': 'hoodie',
                'name': 'District Zip-Up Boxy Hoodie',
                'price': Decimal('125.00'),
                'description': 'Two-way metal zipper with vintage enzyme wash and cropped boxy fit.',
                'is_bestseller': True,
                'is_new_arrival': True,
                'garment': '#3a4a3b',
                'accent': '#fafafa',
                'colors': [('Forest Olive', '#3a4a3b'), ('Washed Black', '#1c1c1e')],
                'stock': 10,
            },
            {
                'category': 'Hoodies',
                'type': 'hoodie',
                'name': 'Wicked Soul Puff Hoodie',
                'price': Decimal('129.00'),
                'description': 'Heavyweight brushed fleece with multi-layer back puff graphic.',
                'is_bestseller': False,
                'is_new_arrival': True,
                'garment': '#312e81',
                'accent': '#ec4899',
                'colors': [('Deep Indigo', '#312e81'), ('Jet Black', '#111111')],
                'stock': 9,
            },
            {
                'category': 'Cargos',
                'type': 'cargo',
                'name': 'Utility Ripstop Cargo Pants',
                'price': Decimal('110.00'),
                'description': 'Articulated knees, gusseted side pockets, and adjustable ankle bungees.',
                'is_bestseller': True,
                'is_new_arrival': False,
                'garment': '#354f52',
                'accent': '#cad2c5',
                'colors': [('Tactical Olive', '#354f52'), ('Jet Black', '#111111')],
                'stock': 15,
            },
            {
                'category': 'Cargos',
                'type': 'cargo',
                'name': 'Wide-Leg Parachute Cargos',
                'price': Decimal('98.00'),
                'description': 'Lightweight nylon-cotton blend with relaxed drape and drawstring waist.',
                'is_bestseller': False,
                'is_new_arrival': True,
                'garment': '#4a4e69',
                'accent': '#f2e9e4',
                'colors': [('Phantom Grey', '#4a4e69'), ('Sandstone', '#c9ada7')],
                'stock': 3,
            },
            {
                'category': 'Cargos',
                'type': 'cargo',
                'name': '6-Pocket Street Cargo Trousers',
                'price': Decimal('105.00'),
                'description': 'Relaxed straight cut with reinforced cargo flaps and D-ring hardware.',
                'is_bestseller': True,
                'is_new_arrival': False,
                'garment': '#1c1917',
                'accent': '#00e68a',
                'colors': [('Carbon Black', '#1c1917'), ('Khaki', '#a89f91')],
                'stock': 14,
            },
            {
                'category': 'Jackets',
                'type': 'jacket',
                'name': 'Transit Canvas Work Jacket',
                'price': Decimal('165.00'),
                'description': '12oz brushed duck canvas with quilted lining and storm welt pockets.',
                'is_bestseller': True,
                'is_new_arrival': True,
                'garment': '#3d2c2e',
                'accent': '#f4edea',
                'colors': [('Espresso', '#3d2c2e'), ('Pitch Black', '#111111')],
                'stock': 9,
            },
            {
                'category': 'Jackets',
                'type': 'jacket',
                'name': 'Shell Technical Windbreaker',
                'price': Decimal('140.00'),
                'description': 'Water-repellent matte shell with concealed zip pockets and packable hood.',
                'is_bestseller': False,
                'is_new_arrival': True,
                'garment': '#14213d',
                'accent': '#00e68a',
                'colors': [('Midnight Blue', '#14213d'), ('Stealth Black', '#111111')],
                'stock': 14,
            },
        ]

        created_products = []
        for idx, pdata in enumerate(products_data, start=1):
            product, p_created = Product.objects.get_or_create(
                name=pdata['name'],
                defaults={
                    'category': categories[pdata['category']],
                    'price': pdata['price'],
                    'description': pdata['description'],
                    'is_bestseller': pdata['is_bestseller'],
                    'is_new_arrival': pdata['is_new_arrival'],
                    'is_active': True,
                },
            )
            created_products.append(product)

            if p_created or refresh_images:
                if refresh_images:
                    product.images.all().delete()
                for img_idx in range(1, 3):
                    img_file = _generate_product_image(
                        product.name,
                        pdata['type'],
                        '#f3f1ea' if img_idx == 1 else '#eae7dd',
                        pdata['garment'],
                        pdata['accent'],
                        variant_view=img_idx,
                    )
                    pi = ProductImage(
                        product=product,
                        alt_text=f'{product.name} view {img_idx}',
                        is_primary=(img_idx == 1),
                        display_order=img_idx,
                    )
                    pi.image.save(
                        f'product_{idx}_{img_idx}.png', img_file, save=True
                    )

            for color_idx, (color_name, color_hex) in enumerate(pdata['colors'], start=1):
                for size in ('S', 'M', 'L', 'XL'):
                    sku = f'UT-{product.id:02d}-C{color_idx}-{size}'
                    if not ProductVariant.objects.filter(
                        product=product, size=size, color=color_name
                    ).exists() and not ProductVariant.objects.filter(sku=sku).exists():
                        ProductVariant.objects.create(
                            product=product,
                            size=size,
                            color=color_name,
                            color_hex=color_hex,
                            sku=sku,
                            stock_quantity=pdata['stock'],
                        )

        # 5. Sample Paid Order & Verified Review
        if not Order.objects.exists() and created_products:
            first_product = created_products[0]
            first_variant = first_product.variants.first()
            if first_variant:
                order = Order.objects.create(
                    user=customer,
                    email=customer.email,
                    full_name='Alex Rivera',
                    phone='555-0142',
                    address_line_1='742 Evergreen Terrace',
                    city='Brooklyn',
                    state='NY',
                    postal_code='11201',
                    country='United States',
                    status=Order.STATUS_DELIVERED,
                    payment_status=Order.PAYMENT_PAID,
                    stripe_session_id='sim_seed_demo_001',
                    subtotal=first_product.price * 2,
                    shipping_cost=Decimal('9.99'),
                    total_amount=(first_product.price * 2) + Decimal('9.99'),
                )
                OrderItem.objects.create(
                    order=order,
                    product=first_product,
                    variant=first_variant,
                    product_name=first_product.name,
                    size=first_variant.size,
                    color=first_variant.color,
                    unit_price=first_product.price,
                    quantity=2,
                    line_total=first_product.price * 2,
                )
                Review.objects.get_or_create(
                    product=first_product,
                    user=customer,
                    defaults={
                        'rating': 5,
                        'title': 'Heavyweight perfection',
                        'comment': 'Thick fabric, drapes cleanly, and holds its shape after washing.',
                        'is_verified_purchase': True,
                    },
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'UrbanThread demo data ready ({len(created_products)} products).'
            )
        )
