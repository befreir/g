from django.contrib import admin
from .models import Shipment


class ShipmentAdmin(admin.ModelAdmin):
    fields = (
        "number", "recipient", "status", "delivery_location",
        "latitude", "longitude", "delivery_latitude", "delivery_longitude",
    )
    readonly_fields = ("number",)
    list_display = ("number", "recipient", "delivery_location", "status")

admin.site.register(Shipment, ShipmentAdmin)