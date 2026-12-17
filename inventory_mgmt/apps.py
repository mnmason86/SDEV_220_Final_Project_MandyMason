# inventory_mgmt/apps.py
# Configures the inventory_mgmt Django application.

from django.apps import AppConfig


class InventoryMgmtConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'inventory_mgmt'
