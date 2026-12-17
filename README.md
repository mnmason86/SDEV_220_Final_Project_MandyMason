# SDEV_220_Final_Project_MandyMason

## Project Proposal

#### Idea:
Inventory and reorder assistant

#### Company or Org:
The Game Preserve (Indianapolis)

#### What the System Does:
Track products, quantities, and transactions, flag low stock, and record stock changes.

#### Possible Features:
•	Add, edit, and remove products.
•	Record incoming or outgoing stock.
•	Search or filter the inventory.
•	Flag products for reorder below a chosen threshold.
•	Display a low-stock report.
#### Possible classes:
•	Product — stores a product’s name, ID, price, quantity, and reorder level.
•	Inventory — holds and manages products.
•	Transaction — records stock being added or removed.
•	InventoryApp — manages the graphical interface and user actions.
#### A description of the workflow management plan
I will manage the project independently using a Lucid Spark* board with columns: To Do, In Progress, Testing, and Done.
I will break the work into epics: requirements, interface design, implementation, testing, and documentation. 
I will commit progress regularly to GitHub and make the repository accessible to the instructor. 

#### The URL to your GitHub repository (ensure permissions allow instructor access):

https://github.com/mnmason86/SDEV_220_Final_Project_MandyMason 


#### The URL to your Trello / Kanban Board:

https://lucid.app/lucidspark/ef94bf75-80ad-4947-aedb-24e24f133232/edit?invitationId=inv_308a416a-5534-4721-bf72-36579e7cc975&page=0_0#

#### A summary of your project ownership and workflow areas:

I am responsible for all project areas, including system design, Python implementation, testing, the class diagram, and the final report.


## Class Diagram

<img src="project_resources/class_diag_image.png" alt="Description" style="width: 50%; height: auto;">

---

# Running the Inventory Management Project

Project setup and CSV data import guide  
December 2026

## 1. Open the project directory

Open a terminal and change to the directory containing `manage.py`:

```bash
cd path/to/SDEV_220_Final_Project_MandyMason
```

The CSV files should be accessible from this directory, or you should provide their paths when running the import commands.

## 2. Activate the virtual environment

Activate the project’s virtual environment before running Django commands.

**macOS / Linux:**

```bash
source venv/bin/activate
```

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

Your prompt should indicate that the virtual environment is active. Use `python -m pip show django` to confirm Django is installed in the active environment.

## 3. Apply database migrations

Run these commands from the directory containing `manage.py`:

```bash
python manage.py makemigrations
python manage.py migrate
```

`makemigrations` creates migration files from model changes. `migrate` applies pending migrations to the configured database. Usually, after the first setup, rerun `makemigrations` only when models change; rerun `migrate` whenever a new migration is created.

## 4. Populate products and starting inventory

Place `products_inventory.csv` in the project root (beside `manage.py`), or note its full path. The CSV should contain these columns:

```text
name,category_code,max_quantity,quantity_on_hand
```

Import it with the management command created for products:

```bash
python manage.py import_products products_inventory.csv
```

If the file is elsewhere, provide its path, for example:

```bash
python manage.py import_products /path/to/products_inventory.csv
```

The command creates each product and its initial inventory record. The `Product.save()` method generates each formatted product ID. The importer described for this project skips products already present by name, so it is safe to check for existing records before deciding whether to rerun it; verify the command’s behavior in your local code if it was modified.

## 5. Populate sample purchases and sales

After products and their inventory rows are loaded, import the sample transactions:

```bash
python manage.py import_transactions sample_transactions.csv
```

Or provide the CSV’s full path:

```bash
python manage.py import_transactions /path/to/sample_transactions.csv
```

This command calls `record_transaction()` for each row, creating transaction and transaction-item records and updating inventory. The sample CSV has 10 purchases and 20 sales.

> **Important:** Run the transaction import only once against a freshly populated database. The importer creates new transactions each time it runs; rerunning it will create duplicate transaction records and apply the stock changes again. The command is atomic, so a validation failure (such as insufficient stock or exceeding a product’s maximum) should roll back the import. If it reports an error, correct the CSV or reset the development database before retrying, rather than blindly running the import again.

## 6. Start the development server

```bash
python manage.py runserver
```

Open the local address printed in the terminal, usually:

```text
http://127.0.0.1:8000/
```

Keep the terminal open while using the site. Stop the server with `Ctrl+C`.

## 7. Run unit tests

To run tests for the inventory app:

```bash
python manage.py test inventory_mgmt
```

To run all project tests:

```bash
python manage.py test
```

Django uses a separate temporary test database and does not import the sample CSV data into it automatically.

## 8. Typical first-time setup sequence

From the project root, with the virtual environment active:

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py import_products products_inventory.csv
python manage.py import_transactions sample_transactions.csv
python manage.py runserver
```

Run the product import before the transaction import because transaction CSV rows must match products already in the database.

## Troubleshooting

- **Command not recognized:** Run commands from the directory containing `manage.py`, and verify the virtual environment is active.
- **CSV file not found:** Check the filename and current directory with `ls` (macOS/Linux) or `dir` (Windows), or provide the full CSV path.
- **Management command not found:** Ensure command files are located under `inventory_mgmt/management/commands/`, and that both directories contain an `__init__.py` file.
- **Product not found during transaction import:** Import `products_inventory.csv` first and confirm the transaction CSV’s product names and category codes match the product records.
- **Stock validation failure:** The transaction importer uses your inventory rules. A purchase cannot exceed `max_quantity`, and a sale cannot exceed available stock. Review the indicated CSV row and starting quantities.
- **Migration or schema error:** Run `python manage.py showmigrations inventory_mgmt` to inspect migration status. Do not delete or modify an existing database or migrations without first backing up data.
- **Template/static-file issue:** Confirm templates are under `inventory_mgmt/templates/inventory_mgmt/`, CSS is in the configured static path, and the browser is requesting the expected URL.

## Notes

- Keep the CSV files in a known location and use the same path when importing.
- Do not import sample transactions automatically on every server start. A startup import would create duplicate transactions and alter stock repeatedly.
- The management commands and filenames in these instructions must match the files present in your project. The examples assume the commands are named `import_products` and `import_transactions`.
