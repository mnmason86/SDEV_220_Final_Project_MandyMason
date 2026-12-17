# inventory_mgmt/tests.py

from datetime import date

from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import Inventory, Product, Transaction, TransactionItem
from .services import record_transaction


class ProductModelTests(TestCase):
    def test_product_id_uses_category_code_and_four_digits(self):
        # Create a board-game product and verify that its generated ID has
        # the category prefix followed by four digits.
        product = Product.objects.create(
            name="Test Board Game",
            category_code=Product.CategoryCode.BOARD_GAME,
            max_quantity=10,
        )

        self.assertRegex(product.product_id, r"^BDG\d{4}$")

    def test_threshold_quantities_are_rounded_up(self):
        # Verify that percentage-based reorder thresholds round up.
        product = Product.objects.create(
            name="Test Puzzle",
            category_code=Product.CategoryCode.PUZZLE,
            max_quantity=5,
        )

        # Defaults: reorder is 25%, low stock is 10%.
        self.assertEqual(product.reorder_threshold_quantity, 2)
        self.assertEqual(product.low_stock_threshold_quantity, 1)


class InventoryModelTests(TestCase):
    def setUp(self):
        # Create a low-stock inventory record shared by the test methods.
        self.product = Product.objects.create(
            name="Test Paint",
            category_code=Product.CategoryCode.PAINT,
            max_quantity=20,
        )
        self.inventory = Inventory.objects.create(
            product=self.product,
            quantity_on_hand=2,
        )

    def test_low_stock_and_reorder_flags_are_independent(self):
        # At 2 of 20, the inventory is low and needs reorder.
        self.assertTrue(self.inventory.is_low_stock)
        self.assertTrue(self.inventory.needs_reorder)

        # Increasing the quantity removes low-stock status but not reorder
        # status until the reorder threshold is also reached.
        self.inventory.quantity_on_hand = 4
        self.assertFalse(self.inventory.is_low_stock)
        self.assertTrue(self.inventory.needs_reorder)


class RecordTransactionTests(TestCase):
    def setUp(self):
        # Set up an inventory with five units and a fixed transaction date.
        self.product = Product.objects.create(
            name="Test Card Game",
            category_code=Product.CategoryCode.CARD_GAME,
            max_quantity=10,
        )
        self.inventory = Inventory.objects.create(
            product=self.product,
            quantity_on_hand=5,
        )
        self.transaction_date = date(2026, 12, 16)

    def test_sale_reduces_inventory_and_creates_transaction_item(self):
        # A sale should decrement stock and create one matching transaction item.
        transaction_obj = record_transaction(
            transaction_type=Transaction.TransactionType.SALE,
            transaction_date=self.transaction_date,
            items=[(self.product, 2)],
        )

        self.inventory.refresh_from_db()

        # Verify the inventory update and the generated transaction details.
        self.assertEqual(self.inventory.quantity_on_hand, 3)
        self.assertEqual(transaction_obj.transaction_type, "S")
        self.assertEqual(transaction_obj.transaction_date, self.transaction_date)
        self.assertRegex(transaction_obj.transaction_id, r"^S12162026\d{4}$")
        self.assertEqual(
            TransactionItem.objects.get(transaction=transaction_obj).quantity,
            2,
        )

    def test_purchase_increases_inventory(self):
        # A purchase should add the purchased quantity to inventory.
        record_transaction(
            transaction_type=Transaction.TransactionType.PURCHASE,
            transaction_date=self.transaction_date,
            items=[(self.product, 3)],
        )

        self.inventory.refresh_from_db()
        self.assertEqual(self.inventory.quantity_on_hand, 8)

    def test_sale_cannot_exceed_stock(self):
        # Selling more units than are available must be rejected atomically.
        with self.assertRaises(ValidationError):
            record_transaction(
                transaction_type=Transaction.TransactionType.SALE,
                transaction_date=self.transaction_date,
                items=[(self.product, 6)],
            )

        self.inventory.refresh_from_db()
        # Confirm that no stock or transaction data changed after the failure.
        self.assertEqual(self.inventory.quantity_on_hand, 5)
        self.assertEqual(Transaction.objects.count(), 0)

    def test_purchase_cannot_exceed_max_quantity(self):
        # A purchase must not raise inventory above the product maximum.
        with self.assertRaises(ValidationError):
            record_transaction(
                transaction_type=Transaction.TransactionType.PURCHASE,
                transaction_date=self.transaction_date,
                items=[(self.product, 6)],
            )

        self.inventory.refresh_from_db()
        # Confirm that no stock or transaction data changed after the failure.
        self.assertEqual(self.inventory.quantity_on_hand, 5)
        self.assertEqual(Transaction.objects.count(), 0)

    def test_zero_quantity_is_rejected(self):
        # Transaction lines with zero units must be invalid.
        with self.assertRaises(ValidationError):
            record_transaction(
                transaction_type=Transaction.TransactionType.SALE,
                transaction_date=self.transaction_date,
                items=[(self.product, 0)],
            )

        self.inventory.refresh_from_db()
        # Confirm that no stock or transaction data changed after the failure.
        self.assertEqual(self.inventory.quantity_on_hand, 5)
        self.assertEqual(Transaction.objects.count(), 0)

    def test_duplicate_product_lines_are_rejected(self):
        # A transaction cannot contain the same product more than once.
        with self.assertRaises(ValidationError):
            record_transaction(
                transaction_type=Transaction.TransactionType.SALE,
                transaction_date=self.transaction_date,
                items=[
                    (self.product, 1),
                    (self.product, 1),
                ],
            )

        self.inventory.refresh_from_db()
        # Confirm that no stock or transaction data changed after the failure.
        self.assertEqual(self.inventory.quantity_on_hand, 5)
        self.assertEqual(Transaction.objects.count(), 0)

