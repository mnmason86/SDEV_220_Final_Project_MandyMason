# inventory_mgmt/management/commands/import_products.py
# Imports products and starting inventory quantities from a CSV file.

import csv
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from inventory_mgmt.models import Inventory, Product


class Command(BaseCommand):
    help = "Import products and starting inventory from a CSV file."

    def add_arguments(self, parser):
        parser.add_argument(
            "csv_file",
            help="Path to the CSV file.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        csv_path = Path(options["csv_file"])

        if not csv_path.is_file():
            raise CommandError(f"CSV file not found: {csv_path}")

        created_products = 0
        skipped_products = 0

        try:
            with csv_path.open("r", encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)

                required_columns = {
                    "name",
                    "category_code",
                    "max_quantity",
                    "quantity_on_hand",
                }
                if not reader.fieldnames or not required_columns.issubset(reader.fieldnames):
                    raise CommandError(
                        "CSV must have columns: "
                        "name, category_code, max_quantity, quantity_on_hand"
                    )

                for row_number, row in enumerate(reader, start=2):
                    name = row["name"].strip()
                    category_code = row["category_code"].strip()
                    max_quantity = int(row["max_quantity"])
                    quantity_on_hand = int(row["quantity_on_hand"])

                    if not name:
                        raise CommandError(f"Row {row_number}: product name is empty.")

                    if category_code not in Product.CategoryCode.values:
                        raise CommandError(
                            f"Row {row_number}: unknown category code {category_code!r}."
                        )

                    if max_quantity <= 0:
                        raise CommandError(
                            f"Row {row_number}: max_quantity must be positive."
                        )

                    if not 1 <= quantity_on_hand <= max_quantity:
                        raise CommandError(
                            f"Row {row_number}: quantity_on_hand must be between "
                            f"1 and {max_quantity}."
                        )

                    # Treat an already-imported product name as a duplicate.
                    existing_product = Product.objects.filter(name=name).first()
                    if existing_product:
                        skipped_products += 1
                        self.stdout.write(
                            f"Skipped existing product: {name}"
                        )
                        continue

                    product = Product(
                        name=name,
                        category_code=category_code,
                        max_quantity=max_quantity,
                    )
                    product.full_clean()
                    product.save()  # Generates the formatted product_id.

                    Inventory.objects.create(
                        product=product,
                        quantity_on_hand=quantity_on_hand,
                    )
                    created_products += 1

        except (ValueError, KeyError) as exc:
            raise CommandError(f"Invalid CSV data: {exc}") from exc

        self.stdout.write(
            self.style.SUCCESS(
                f"Import complete. Created {created_products} products; "
                f"skipped {skipped_products} existing products."
            )
        )
