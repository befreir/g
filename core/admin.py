from django.contrib import admin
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
    fields = (
        "number", "recipient", "status", "delivery_location",
        "latitude", "longitude", "delivery_latitude", "delivery_longitude",
    )
    readonly_fields = ("number",)
    list_display = ("number", "recipient", "delivery_location", "show_status", "updated")
    list_filter = ("status",)
    search_fields = ("number", "recipient", "delivery_location")
    list_per_page = 25

    @display(
        description="Status",
        ordering="status",
        label={
            Shipment.Status.COLLECTED: "info",
            Shipment.Status.DEPOT: "warning",
            Shipment.Status.OUT: "info",
            Shipment.Status.DELIVERED: "success",
            Shipment.Status.HOLD: "danger",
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
