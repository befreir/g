from django.contrib import admin, messages
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin, UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group, User
from django.db.models import Count
from unfold.admin import ModelAdmin
from unfold.decorators import display
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from .models import Shipment

admin.site.unregister(User)
admin.site.unregister(Group)


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm


@admin.register(Group)
class GroupAdmin(BaseGroupAdmin, ModelAdmin):
    pass


@admin.register(Shipment)
class ShipmentAdmin(ModelAdmin):
    fieldsets = (
        ("Shipment", {"fields": ("number", "status", "service", "estimated_delivery")}),
        ("Sender and pickup", {"fields": ("sender", "origin_location")}),
        ("Recipient", {"fields": ("recipient", "recipient_phone", "recipient_email", "delivery_location")}),
        ("Parcel", {"fields": (
            "description", "pieces", "weight_kg", ("length_cm", "width_cm", "height_cm"),
            "declared_value", "fragile", "signature_required", "special_instructions",
        )}),
        ("Live position", {"fields": ("current_location",)}),
    )
    readonly_fields = ("number",)
    list_display = ("number", "recipient", "delivery_location", "weight_kg", "service", "show_status", "updated")
    list_filter = ("status", "service")
    search_fields = ("number", "recipient", "sender", "description", "delivery_location")
    list_per_page = 25

    def save_model(self, request, obj, form, change):
        failed = obj.sync_coordinates()
        super().save_model(request, obj, form, change)
        for name in failed:
            self.message_user(
                request,
                f"Couldn't find \"{name}\" on the map. Try a fuller address or a nearby landmark.",
                messages.WARNING,
            )

    @display(
        description="Status",
        ordering="status",
        label={
            Shipment.Status.COLLECTED: "info",
            Shipment.Status.DEPOT: "warning",
            Shipment.Status.OUT: "info",
            Shipment.Status.DELIVERED: "success",
            Shipment.Status.HOLD: "danger",
            Shipment.Status.RETURNED: "danger",
        },
    )
    def show_status(self, obj):
        return obj.status, obj.get_status_display()


def dashboard_callback(request, context):
    counts = dict(Shipment.objects.values_list("status").annotate(n=Count("id")))
    total = sum(counts.values())
    context.update({
        "kpis": [
            {"title": "Total shipments", "value": total},
            {"title": "Out for delivery", "value": counts.get("out", 0)},
            {"title": "Delivered", "value": counts.get("delivered", 0)},
            {"title": "On hold", "value": counts.get("hold", 0)},
            {"title": "Returned", "value": counts.get("returned", 0)},
        ],
        "breakdown": [
            {
                "label": label,
                "count": counts.get(value, 0),
                "pct": round(100 * counts.get(value, 0) / total) if total else 0,
            }
            for value, label in Shipment.Status.choices
        ],
        "recent": Shipment.objects.order_by("-updated")[:8],
    })
    return context
