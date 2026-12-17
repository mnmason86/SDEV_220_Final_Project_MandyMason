# inventory_mgmt/urls.py
# Maps application URLs to inventory-management view functions.

from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("inventory/", views.inventory_list, name="inventory_list"),
    path("transactions/", views.transaction_list, name="transaction_list"),
    path("transactions/record/", views.record_transaction_view, name="record_transaction"),
    path("products/add/", views.add_product, name="add_product"),
    path("products/<str:product_id>/edit/", views.update_product, name="update_product"),
    path("products/<str:product_id>/delete/", views.delete_product, name="delete_product"),
]
