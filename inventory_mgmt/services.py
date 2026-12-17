# inventory_mgmt/services.py
# Contains transaction processing and inventory-query service functions.

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models, transaction as db_transaction
from django.db.models import F, ExpressionWrapper, Value
from django.db.models.functions import Ceil, Floor

from .models import Inventory, Transaction, TransactionItem


@db_transaction.atomic
def record_transaction(transaction_type, transaction_date, items):
    """
    Record a purchase or sale and update inventory atomically.

    Args:
        transaction_type: Transaction.TransactionType.PURCHASE or .SALE
        transaction_date: Date for the transaction.
        items: Iterable of (Product instance, positive integer quantity).
               Example: [(product, 3), (another_product, 1)]

    Returns:
        The created Transaction instance.

    If validation fails, the database transaction rolls back, including
    any inventory changes made during this call.
    """

    # Reject transaction types other than purchase or sale.
    valid_types = {
        Transaction.TransactionType.PURCHASE,
        Transaction.TransactionType.SALE,
    }
    if transaction_type not in valid_types:
        raise ValidationError("Invalid transaction type.")

    # Materialize the iterable so it can be validated and then processed.
    items = list(items)
    if not items:
        raise ValidationError("A transaction must contain at least one item.")

    # Each product can appear only once because TransactionItem has a
    # database constraint on the transaction/product pair.
    product_ids = [product.pk for product, _ in items]
    if len(product_ids) != len(set(product_ids)):
        raise ValidationError(
            "Each product may appear only once per transaction."
        )

    # Create the transaction record. The Transaction model generates its ID.
    transaction_obj = Transaction.objects.create(
        transaction_type=transaction_type,
        transaction_date=transaction_date,
    )

    # Process each product line and adjust its inventory.
    for product, quantity in items:
        # bool is a subclass of int in Python, so reject it explicitly.
        if (
            isinstance(quantity, bool)
            or not isinstance(quantity, int)
            or quantity <= 0
        ):
            raise ValidationError("Quantity must be a positive integer.")

        # Ensure an inventory row exists for this product.
        inventory, _ = Inventory.objects.get_or_create(
            product=product,
            defaults={"quantity_on_hand": 0},
        )

        # Lock the row so concurrent transactions cannot both update the
        # same inventory quantity based on stale values.
        inventory = Inventory.objects.select_for_update().get(pk=inventory.pk)

        # Sales reduce stock; purchases add stock.
        if transaction_type == Transaction.TransactionType.SALE:
            if inventory.quantity_on_hand < quantity:
                raise ValidationError(
                    f"Insufficient stock for {product.name}: "
                    f"{inventory.quantity_on_hand} available, "
                    f"{quantity} requested."
                )
            new_quantity = inventory.quantity_on_hand - quantity
        else:  # Purchase
            new_quantity = inventory.quantity_on_hand + quantity

        # Enforce the product's maximum stock limit.
        if new_quantity > product.max_quantity:
            raise ValidationError(
                f"Stock for {product.name} would exceed its maximum "
                f"of {product.max_quantity}."
            )

        # Save the new inventory quantity.
        inventory.quantity_on_hand = new_quantity
        inventory.save(update_fields=["quantity_on_hand"])

        # Record the product and quantity on this transaction.
        TransactionItem.objects.create(
            transaction=transaction_obj,
            product=product,
            quantity=quantity,
        )

    return transaction_obj


def inventory_in_percentage_range(lower_percent, upper_percent):
    """
    Return inventory records whose quantity is within a percentage band
    of each product's max_quantity.

    Percentages are fractions: pass 0.40 for 40% and 0.80 for 80%.
    The lower bound is rounded up and the upper bound is rounded down
    because inventory quantities are whole numbers.
    """

    # Convert values such as floats or strings to Decimal for predictable
    # percentage arithmetic.
    lower = Decimal(str(lower_percent))
    upper = Decimal(str(upper_percent))

    # Require a valid, ordered range between 0% and 100%.
    if not (Decimal("0") <= lower <= upper <= Decimal("1")):
        raise ValueError(
            "Percentages must satisfy 0 <= lower <= upper <= 1."
        )

    # Build a queryset and calculate each product's integer quantity bounds
    # in the database.
    return (
        Inventory.objects
        .select_related("product")
        .annotate(
            # Minimum qualifying stock: round the percentage quantity up.
            lower_bound=Ceil(
                ExpressionWrapper(
                    F("product__max_quantity") * Value(lower),
                    output_field=models.DecimalField(
                        max_digits=12,
                        decimal_places=4,
                    ),
                )
            ),
            # Maximum qualifying stock: round the percentage quantity down.
            upper_bound=Floor(
                ExpressionWrapper(
                    F("product__max_quantity") * Value(upper),
                    output_field=models.DecimalField(
                        max_digits=12,
                        decimal_places=4,
                    ),
                )
            ),
        )
        # Keep inventory rows whose quantity falls within the calculated band.
        .filter(
            quantity_on_hand__gte=F("lower_bound"),
            quantity_on_hand__lte=F("upper_bound"),
        )
    )
