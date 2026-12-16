from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import TrackingForm
from .models import Shipment


def home(request):
    return render(request, 'core/base.html', {"form": TrackingForm()})


def result(request, number):
    shipment = Shipment.objects.filter(number=number).first()
    return render(request, "core/result.html", {"shipment": shipment})


@require_POST
def track(request):
    form = TrackingForm(request.POST)
    if not form.is_valid():
        return render(request, "core/base.html", {"form": form}, status=400)
    return redirect("tracking-page", number=form.cleaned_data["number"])


def tracking_page(request, number):
    shipment = Shipment.objects.filter(number=number).first()
    return render(request, "core/tracking.html", {
        "shipment": shipment,
        "tracking_number": number,
    }, status=200 if shipment else 404)


def status(request, number):
    return result(request, number)
