# SDEV 220 Final Project: Mandy Mason

## Project Proposal

### Project Idea

An inventory and reorder assistant.

### Company or Organization

The Game Preserve (Indianapolis)

### What the System Does

The system tracks products, quantities, and transactions. It flags low-stock products and records stock changes.

### Planned Features

- Add, edit, and remove products.
- Record incoming and outgoing stock.
- Search and filter inventory.
- Flag products for reorder when stock falls below a chosen threshold.
- Display a low-stock report.

### Possible Classes

- **Product** — Stores product information, such as its name, ID, price, quantity, and reorder level.
- **Inventory** — Holds and manages products.
- **Transaction** — Records stock being added or removed.
- **InventoryApp** — Manages the graphical interface and user actions.

### Workflow Management Plan

I will manage the project independently using a Lucid Spark board with the following columns:

- To Do
- In Progress
- Testing
- Done

I will organize the work into epics: requirements, interface design, implementation, testing, and documentation. I will commit progress regularly to GitHub and make the repository accessible to the instructor.

### Project Links

- **GitHub repository:** [SDEV 220 Final Project](https://github.com/mnmason86/SDEV_220_Final_Project_MandyMason)
- **Lucid Spark board:** [Project Kanban Board](https://lucid.app/lucidspark/ef94bf75-80ad-4947-aedb-24e24f133232/edit?invitationId=inv_308a416a-5534-4721-bf72-36579e7cc975&page=0_0%23)

### Wireframe, Specifics Planning, and Database Schema

All of these elements can be found in the Lucid Spark board linked above

### Project Ownership and Responsibilities

I am responsible for all areas of the project, including system design, Python implementation, testing, the class diagram, and the final report.



## Class Diagram

<img src="project_resources/class_diag_image.png" alt="Description" style="width: 50%; height: auto;">

---

# Running the Inventory Management Project

Project setup and CSV data import guide  
December 2026

## Requirements

This project requires Python 3.10 or newer. It uses Django 5.2 and SQLite, so no separate database server is required.

## 1. Open the project directory

After cloning this repository, open a terminal and change to the directory containing `manage.py`:

```bash
cd path/to/SDEV_220_Final_Project_MandyMason
```

The included `products_inventory.csv` and `sample_transactions.csv` are already in the project root beside `manage.py`. You can also provide a full path to another CSV file.

## 2. Activate the virtual environment

Activate the project’s virtual environment before running Django commands.

**macOS / Linux:**

```bash
source venv/bin/activate
```

The repository may contain a virtual environment named `venv`. If you have not created it yet, create one and activate it instead:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Your prompt should indicate the virtual environment is active. Confirm the active Python interpreter and Django installation:

```bash
python -m pip show django
python manage.py check
```

## 3. Install dependencies

Install Django and the project dependencies into the active virtual environment:

```bash
python -m pip install -r requirements.txt
```

To upgrade an existing environment, run the following only if necessary:

```bash
python -m pip install --upgrade -r requirements.txt
```

## 4. Apply database migrations

Run these commands from the directory containing `manage.py`:

```bash
python manage.py makemigrations
python manage.py migrate
```

`makemigrations` creates migration files from model changes. `migrate` applies pending migrations to the SQLite database configured in `finalproject/settings.py`.

- After the first setup, rerun `makemigrations` only when models change.
- Rerun `migrate` whenever a new migration is created.
- The development database is stored at `db.sqlite3` in the project root.

## 5. Populate products and starting inventory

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

The command creates each product and its initial inventory record. `Product.save()` generates a formatted product ID using the category code and a random suffix.

The importer skips products that already exist by name. If a product already exists, its inventory and product settings are not changed. A rerun can therefore add only missing products.

Valid category codes are:

```text
BDG - Board Game
CDG - Card Game
OTG - Other Game
PUZ - Puzzle
MIN - Miniature
PNT - Paint
PAC - Painting Accessory
```

## 6. Populate sample purchases and sales

After products and their inventory rows are loaded, import the sample transactions:

```bash
python manage.py import_transactions sample_transactions.csv
```

Or provide the CSV’s full path:

```bash
python manage.py import_transactions /path/to/sample_transactions.csv
```

This command calls `record_transaction()` for each row, creating transaction and transaction-item records and updating inventory. The sample CSV has 10 purchases and 20 sales.

> **Important:** Run the transaction import only once against a freshly populated database. The importer creates new transactions each time it runs; rerunning it will create duplicate transaction records and apply the stock changes again.

The transaction CSV uses `P` for purchases and `S` for sales. Transaction dates must use ISO format (`YYYY-MM-DD`). Product names and category codes must match records created by `import_products`.

The import is atomic. If a row fails validation—such as insufficient stock or a purchase exceeding the product maximum—the entire file import is rolled back. Correct the CSV or reset the development database before retrying; do not repeatedly rerun an import that has reported an error.

To reset the sample database completely, back up or remove `db.sqlite3`, then rerun migrations and both imports:

```bash
python manage.py migrate
python manage.py import_products products_inventory.csv
python manage.py import_transactions sample_transactions.csv
```

Do not delete `db.sqlite3` while the development server is running.

## 7. Start the development server

```bash
python manage.py runserver
```

Open the local address printed in the terminal, usually:

```text
http://127.0.0.1:8000/
```

Keep the terminal open while using the site. Stop the server with `Ctrl+C`.

From the home page, use the navigation bar to open the inventory list, transaction history, and transaction-entry form. Products can be added, edited, and deleted from the inventory pages.

To access Django's built-in administration interface, create an administrator account in a separate terminal while the virtual environment is active:

```bash
python manage.py createsuperuser
```

Then open `http://127.0.0.1:8000/admin/` and sign in with the account you created.

## 8. Run unit tests

To run tests for the inventory app:

```bash
python manage.py test inventory_mgmt
```

To run all project tests:

```bash
python manage.py test
```

Django uses a separate temporary test database and does not import the sample CSV data into it automatically.

## 9. Typical first-time setup sequence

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
