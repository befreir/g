from django.db import models
from django.utils.crypto import get_random_string

from .geocoding import geocode


def new_number():
    return "GE" + get_random_string(8, "ABCDEFGHJKLMNPQRSTUVWXYZ23456789")


class Shipment(models.Model):
    class Status(models.TextChoices):
        COLLECTED = "collected", "Collected"
        DEPOT = "depot", "At the depot"
        OUT = "out", "Out for delivery"
        DELIVERED = "delivered", "Delivered"
        HOLD = "hold", "On Hold"
        RETURNED = "returned", "Returned"

    class Service(models.TextChoices):
        STANDARD = "standard", "Standard"
        EXPRESS = "express", "Express"
        ECONOMY = "economy", "Economy freight"

    number = models.CharField(max_length=10, unique=True, default=new_number, editable=False)
    sender = models.CharField(max_length=100, blank=True)
    origin_location = models.CharField(
        "Pickup location", max_length=255, blank=True, help_text="Where the parcel was collected from."
    )
    recipient = models.CharField(max_length=100)
    recipient_phone = models.CharField(max_length=30, blank=True)
    recipient_email = models.EmailField(blank=True)
    delivery_location = models.CharField(max_length=255, blank=True)
    delivery_latitude = models.FloatField(null=True, blank=True)
    delivery_longitude = models.FloatField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DEPOT)
    current_location = models.CharField(
        max_length=255, blank=True,
        help_text="Where the courier is now, e.g. an address or place name. Shown on the map while out for delivery.",
    )
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    description = models.CharField("Item description", max_length=255, blank=True)
    pieces = models.PositiveIntegerField("Number of pieces", default=1)
    weight_kg = models.DecimalField("Weight (kg)", max_digits=8, decimal_places=2, null=True, blank=True)
    length_cm = models.PositiveIntegerField("Length (cm)", null=True, blank=True)
    width_cm = models.PositiveIntegerField("Width (cm)", null=True, blank=True)
    height_cm = models.PositiveIntegerField("Height (cm)", null=True, blank=True)
    declared_value = models.DecimalField(
        "Declared value (USD)", max_digits=10, decimal_places=2, null=True, blank=True
    )
    service = models.CharField(max_length=10, choices=Service.choices, default=Service.STANDARD)
    fragile = models.BooleanField(default=False)
    signature_required = models.BooleanField(default=False)
    special_instructions = models.TextField(blank=True)
    estimated_delivery = models.DateField(null=True, blank=True)
    updated = models.DateTimeField(auto_now=True, null=True)

    def sync_coordinates(self):
        """Look up coordinates for any location name that changed. Returns names that could not be found."""
        old = type(self).objects.filter(pk=self.pk).first() if self.pk else None
        failed = []
        for name_field, lat_field, lng_field in (
            ("delivery_location", "delivery_latitude", "delivery_longitude"),
            ("current_location", "latitude", "longitude"),
        ):
            name = getattr(self, name_field).strip()
            unchanged = old is not None and getattr(old, name_field) == getattr(self, name_field)
            has_coords = getattr(self, lat_field) is not None
            if not name:
                setattr(self, lat_field, None)
                setattr(self, lng_field, None)
            elif not (unchanged and has_coords):
                point = geocode(name)
                setattr(self, lat_field, point[0] if point else None)
                setattr(self, lng_field, point[1] if point else None)
                if not point:
                    failed.append(name)
        return failed

    def __str__(self):
        return self.number
