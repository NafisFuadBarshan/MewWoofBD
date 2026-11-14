from decimal import Decimal

from django.core.management.base import BaseCommand

from store.models import Item, ItemVariation, Variation

DEMO_ITEMS = [
    ("Cute Cartoon Cat Carrier Travel Bag", "Cat", "Sale", "1500", "1400", 104,
     "Transparent, breathable space-capsule backpack for carrying cats safely.",
     ("Colour", ["Pink", "Yellow", "Grey", "Blue", "Red", "Green"])),
    ("Cat Dewormer Tablets (Pack of 10)", "Medicine", "Best Seller", "350", "320", 80,
     "Broad-spectrum dewormer for cats. Consult your vet for dosage.", None),
    ("Dog Flea & Tick Spot-On", "Medicine", "", "650", None, 60,
     "Monthly spot-on treatment against fleas and ticks for medium dogs.",
     ("Size", ["Small", "Medium", "Large"])),
    ("Premium Adult Cat Food 2kg", "Food", "New", "1800", "1650", 45,
     "Complete and balanced dry food with real chicken.", None),
    ("Puppy Starter Kibble 3kg", "Food", "", "2200", None, 30,
     "High-protein kibble for growing puppies.", None),
    ("Adjustable Nylon Dog Collar", "Accessories", "", "250", None, 120,
     "Durable reflective collar with quick-release buckle.",
     ("Size", ["S", "M", "L"])),
    ("Retractable Dog Leash 5m", "Dog", "Sale", "900", "750", 50,
     "Tangle-free retractable leash with anti-slip handle.", None),
    ("Catnip Feather Teaser Toy", "Cat", "New", "180", None, 200,
     "Interactive wand toy to keep your cat active.", None),
    ("Pet Multivitamin Syrup 100ml", "Medicine", "", "480", "430", 70,
     "Daily multivitamin support for cats and dogs.", None),
    ("Orthopedic Dog Bed", "Dog", "", "3200", "2900", 15,
     "Memory-foam bed with washable cover.",
     ("Size", ["Medium", "Large"])),
    ("Stainless Steel Pet Bowl", "Accessories", "", "300", None, 0,
     "Non-slip stainless steel bowl. (Out of stock demo item.)", None),
    ("Cat Litter Clumping 10L", "Cat", "Best Seller", "850", None, 90,
     "Low-dust, odour-control clumping litter.", None),
]


class Command(BaseCommand):
    help = "Load a small demo catalogue (safe to run more than once)."

    def handle(self, *args, **options):
        created = 0
        for title, cat, label, price, disc, stock, desc, variation in DEMO_ITEMS:
            item, was_created = Item.objects.get_or_create(
                title=title,
                defaults=dict(
                    categories=cat, label=label, price=Decimal(price),
                    discount_price=Decimal(disc) if disc else None,
                    stock=stock, description=desc,
                ),
            )
            created += was_created
            if was_created and variation:
                name, values = variation
                var = Variation.objects.create(item=item, name=name)
                for v in values:
                    ItemVariation.objects.create(variation=var, value=v)
        self.stdout.write(self.style.SUCCESS(f"Demo catalogue ready ({created} new items)."))
