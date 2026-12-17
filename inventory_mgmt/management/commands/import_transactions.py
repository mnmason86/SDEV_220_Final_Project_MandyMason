import csv
from datetime import date
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from inventory_mgmt.models import Product, Transaction
from inventory_mgmt.services import record_transaction


class Command(BaseCommand):
    help = "Import purchase and sale transactions from a CSV file."

    def add_arguments(self, parser):
        parser.add_argument("csv_file", help="Path to the transaction CSV file.")

    @transaction.atomic
    def handle(self, *args, **options):
        csv_path = Path(options["csv_file"])

        if not csv_path.is_file():
            raise CommandError(f"CSV file not found: {csv_path}")

        required_columns = {
            "transaction_type",
            "transaction_date",
            "product_name",
            "category_code",
            "quantity",
        }
        imported = 0

        try:
            with csv_path.open("r", encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)

                if not reader.fieldnames or not required_columns.issubset(reader.fieldnames):
                    raise CommandError(
                        "CSV must contain these columns: "
                        "transaction_type, transaction_date, product_name, "
                        "category_code, quantity"
                    )

                for row_number, row in enumerate(reader, start=2):
                    try:
                        transaction_type = row["transaction_type"].strip().upper()
                        transaction_date = date.fromisoformat(
                            row["transaction_date"].strip()
                        )
                        product_name = row["product_name"].strip()
                        category_code = row["category_code"].strip().upper()
                        quantity = int(row["quantity"])

                        product = Product.objects.get(
                            name=product_name,
                            category_code=category_code,
                        )

                        if transaction_type not in {
                            Transaction.TransactionType.PURCHASE,
                            Transaction.TransactionType.SALE,
                        }:
                            raise ValueError("transaction_type must be P or S")

                        record_transaction(
                            transaction_type=transaction_type,
                            transaction_date=transaction_date,
                            items=[(product, quantity)],
                        )
                        imported += 1

                    except Product.DoesNotExist as exc:
                        raise CommandError(
                            f"Row {row_number}: product not found: "
                            f"{row.get('product_name')} "
                            f"({row.get('category_code')})."
                        ) from exc
                    except Product.MultipleObjectsReturned as exc:
                        raise CommandError(
                            f"Row {row_number}: multiple products match "
                            f"{row.get('product_name')} "
                            f"({row.get('category_code')})."
                        ) from exc
                    except (ValueError, KeyError) as exc:
                        raise CommandError(f"Row {row_number}: {exc}") from exc
                    except Exception as exc:
                        raise CommandError(
                            f"Row {row_number}: could not record transaction: {exc}"
                        ) from exc

        except csv.Error as exc:
            raise CommandError(f"Could not read CSV: {exc}") from exc

        self.stdout.write(
            self.style.SUCCESS(f"Successfully imported {imported} transactions.")
        )
