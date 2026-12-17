# inventory_mgmt/models.py
# Defines the database models and generated identifiers used by the application.

import secrets
from decimal import Decimal, ROUND_CEILING

from django.db import models, transaction as db_transaction
from django.utils import timezone


class Product(models.Model):
    # Category choices used by product forms and validation.
    class CategoryCode(models.TextChoices):
        BOARD_GAME = "BDG", "Board Game"
        CARD_GAME = "CDG", "Card Game"
        OTHER_GAME = "OTG", "Other Game"
        PUZZLE = "PUZ", "Puzzle"
        MINIATURE = "MIN", "Miniature"
        PAINT = "PNT", "Paint"
        PAINTING_ACCESSORY = "PAC", "Painting Accessory"

    # Django's internal primary key. Other models use this for relationships.
    id = models.AutoField(primary_key=True)

    # User-facing product ID: three-letter category code plus four random digits.
    product_id = models.CharField(max_length=7, unique=True, editable=False)

    name = models.CharField(max_length=100)
    category_code = models.CharField(max_length=3, choices=CategoryCode.choices)

    # Maximum allowed inventory for this product.
    max_quantity = models.PositiveIntegerField()

    # Thresholds are fractions of max_quantity: 0.25 means 25%.
    reorder_threshold_percent = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal("0.25"),
        help_text="Fraction of max quantity; 0.25 means 25%.",
    )
    low_stock_threshold_percent = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal("0.10"),
        help_text="Fraction of max quantity; 0.10 means 10%.",
    )

    @property
    def reorder_threshold_quantity(self):
        """Return the whole-unit quantity corresponding to the reorder threshold."""
        return int(
            (Decimal(self.max_quantity) * self.reorder_threshold_percent)
            .to_integral_value(rounding=ROUND_CEILING)
        )

    @property
    def low_stock_threshold_quantity(self):
        """Return the whole-unit quantity corresponding to the low-stock threshold."""
        return int(
            (Decimal(self.max_quantity) * self.low_stock_threshold_percent)
            .to_integral_value(rounding=ROUND_CEILING)
        )

    def save(self, *args, **kwargs):
        # Keep an existing generated ID when updating the product.
        if self.product_id:
            return super().save(*args, **kwargs)

        # Generate a category-prefixed ID, retrying if the random suffix
        # collides with an existing product ID.
        for _ in range(10):
            suffix = f"{secrets.randbelow(10_000):04d}"
            self.product_id = f"{self.category_code}{suffix}"

            try:
                # The unique database constraint is the final protection
                # against duplicate IDs, including concurrent inserts.
                with db_transaction.atomic():
                    return super().save(*args, **kwargs)
            except models.IntegrityError:
                self.product_id = ""

        raise RuntimeError("Could not generate a unique product ID.")

    def __str__(self):
        return f"{self.product_id} - {self.name}"


class Transaction(models.Model):
    # Identifies whether a transaction adds stock or removes stock.
    class TransactionType(models.TextChoices):
        PURCHASE = "P", "Purchase"
        SALE = "S", "Sale"

    transaction_type = models.CharField(
        max_length=1,
        choices=TransactionType.choices,
    )
    transaction_date = models.DateField(default=timezone.localdate)

    # User-facing transaction ID: type, MMDDYYYY date, and four random digits.
    transaction_id = models.CharField(
        max_length=13,
        unique=True,
        editable=False,
    )

    # Products and their quantities are stored in TransactionItem.
    products = models.ManyToManyField(
        Product,
        through="TransactionItem",
        related_name="transactions",
    )

    def save(self, *args, **kwargs):
        # Preserve the generated ID when updating an existing transaction.
        if self.transaction_id:
            return super().save(*args, **kwargs)

        date_part = self.transaction_date.strftime("%m%d%Y")

        # Generate an ID and retry if its random suffix collides.
        for _ in range(10):
            suffix = f"{secrets.randbelow(10_000):04d}"
            self.transaction_id = f"{self.transaction_type}{date_part}{suffix}"

            try:
                with db_transaction.atomic():
                    return super().save(*args, **kwargs)
            except models.IntegrityError:
                self.transaction_id = ""

        raise RuntimeError("Could not generate a unique transaction ID.")

    def __str__(self):
        return self.transaction_id


class TransactionItem(models.Model):
    # The transaction this line belongs to.
    transaction = models.ForeignKey(
        Transaction,
        on_delete=models.CASCADE,
        related_name="items",
    )

    # The product on this transaction line.
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="transaction_items",
    )

    # Number of units purchased or sold.
    quantity = models.PositiveIntegerField()

    class Meta:
        constraints = [
            # Prevent the same product appearing twice on one transaction.
            models.UniqueConstraint(
                fields=["transaction", "product"],
                name="unique_product_per_transaction",
            ),
            # Require each line to have a quantity greater than zero.
            models.CheckConstraint(
                check=models.Q(quantity__gt=0),
                name="transaction_item_quantity_gt_zero",
            ),
        ]

    def __str__(self):
        return (
            f"{self.transaction.transaction_id} - "
            f"{self.product.name} - {self.quantity}"
        )


class Inventory(models.Model):
    # Each product has one inventory record.
    product = models.OneToOneField(
        Product,
        on_delete=models.CASCADE,
        related_name="inventory",
    )

    # Current number of units available.
    quantity_on_hand = models.PositiveIntegerField(default=0)

    @property
    def is_low_stock(self):
        """True when quantity is at or below the low-stock threshold."""
        return self.quantity_on_hand <= self.product.low_stock_threshold_quantity

    @property
    def needs_reorder(self):
        """True when quantity is at or below the reorder threshold."""
        return self.quantity_on_hand <= self.product.reorder_threshold_quantity

    def __str__(self):
        return f"{self.product.name}: {self.quantity_on_hand}"
