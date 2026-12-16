from django.db import models
from django.utils.crypto import get_random_string


def new_number():
    return "GE" + get_random_string(8, "ABCDEFGHJKLMNPQRSTUVWXYZ23456789")


class Shipment(models.Model):
    class Status(models.TextChoices):
        COLLECTED = "collected", "Collected"
        DEPOT = "depot", "At the depot"
        OUT = "out", "Out for delivery"
        DELIVERED = "delivered", "Delivered"
        HOLD = "hold", "On Hold"

    number = models.CharField(max_length=10, unique=True, default=new_number, editable=False)
    recipient = models.CharField(max_length=100)
    delivery_location = models.CharField(max_length=255, blank=True)
    delivery_latitude = models.FloatField(null=True, blank=True)
    delivery_longitude = models.FloatField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DEPOT)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    updated = models.DateTimeField(auto_now=True, null=True)

    def __str__(self):
        return self.number
