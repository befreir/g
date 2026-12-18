from django.contrib import admin
from django.test import RequestFactory
from django.test import TestCase

from .admin import ShipmentAdmin
from .models import Shipment


class TrackingTests(TestCase):
    def test_home_uses_the_tracking_endpoint_and_model_number_field(self):
        response = self.client.get("/")

        self.assertContains(response, 'action="/track/"')
        self.assertContains(response, 'name="number"')
        self.assertNotContains(response, 'hx-post="/track/"')
        self.assertContains(response, "Your world, delivered.")
        self.assertContains(response, "International courier service")
        self.assertContains(response, "International parcels")
        self.assertContains(response, "Which countries can you deliver to?")
        self.assertContains(response, "Business deliveries")
        self.assertContains(response, "From request to delivery.")
        self.assertContains(response, "Frequently asked questions")
        self.assertContains(response, "Why can’t I see a courier on the map?")
        self.assertContains(response, 'src="/static/core/images/courier-on-route.jpg"')
        self.assertContains(response, 'src="/static/core/images/parcel-delivery.jpg"')
        self.assertContains(response, 'src="/static/core/images/cargo-ship.jpg"')
        self.assertContains(response, 'src="/static/core/images/courier-handoff.jpg"')
        self.assertNotContains(response, "Representative stock photography")
        self.assertNotContains(response, "unsplash.com/@rosebox")
        self.assertContains(response, "Prices and availability depend on the route")
        self.assertNotContains(response, "Sample review")
        self.assertNotContains(response, "Estimated price:")
        self.assertNotContains(response, 'id="live-map"')

    def test_tracking_result_includes_the_shipment_location(self):
        shipment = Shipment.objects.create(
            number="GE7K2M9PQR",
            recipient="Test recipient",
            delivery_location="10 Downing Street",
            delivery_latitude=51.5034,
            delivery_longitude=-0.1276,
            status=Shipment.Status.OUT,
            latitude=51.5074,
            longitude=-0.1278,
        )

        response = self.client.get(f"/track/{shipment.number}/")

        self.assertContains(response, "GE7K2M9PQR")
        self.assertContains(response, "Test recipient")
        self.assertContains(response, "10 Downing Street")
        self.assertContains(response, 'id="live-map"')
        self.assertContains(response, 'id="track-result"')
        self.assertContains(response, "map.setView(position || delivery, 15)")
        self.assertContains(response, "courierMarker.setLatLng(position)")
        self.assertContains(response, 'id="position"')
        self.assertContains(response, 'data-lat="51.507400"')
        self.assertContains(response, 'data-lng="-0.127800"')
        self.assertContains(response, 'id="delivery-location"')
        self.assertContains(response, 'data-lat="51.503400"')
        self.assertContains(response, 'data-lng="-0.127600"')
        self.assertContains(response, 'data-label="10 Downing Street"')
        self.assertContains(response, "<time datetime=")
        self.assertNotContains(response, 'id="services"')
        self.assertNotContains(response, 'id="quote"')
        self.assertContains(response, "courierMarker.setLatLng(position)")

    def test_in_transit_tracking_refresh_returns_the_latest_courier_location(self):
        shipment = Shipment.objects.create(
            number="GE7K2M9PQR",
            recipient="Test recipient",
            status=Shipment.Status.OUT,
            latitude=51.5074,
            longitude=-0.1278,
        )

        initial = self.client.post("/track/", {"number": shipment.number})
        self.assertRedirects(initial, f"/track/{shipment.number}/")
        tracking_page = self.client.get(initial.url)
        self.assertContains(tracking_page, 'hx-trigger="every 10s"')
        self.assertContains(tracking_page, 'data-lat="51.507400"')

        shipment.latitude = 51.5080
        shipment.longitude = -0.1260
        shipment.save()
        refreshed = self.client.get(f"/track/{shipment.number}/status/")

        self.assertContains(refreshed, 'data-lat="51.508000"')
        self.assertContains(refreshed, 'data-lng="-0.126000"')

    def test_tracking_page_explains_each_shipment_status(self):
        messages = {
            Shipment.Status.COLLECTED: "Parcel collected",
            Shipment.Status.DEPOT: "At the depot",
            Shipment.Status.OUT: "Out for delivery",
            Shipment.Status.DELIVERED: "Your parcel has been delivered",
            Shipment.Status.HOLD: "Shipment on hold",
            Shipment.Status.RETURNED: "Shipment returned",
        }
        numbers = {
            Shipment.Status.COLLECTED: "GECOLLECTD",
            Shipment.Status.DEPOT: "GEDEPOT00",
            Shipment.Status.OUT: "GEOUT0000",
            Shipment.Status.DELIVERED: "GEDELIVERD",
            Shipment.Status.HOLD: "GEHOLD000",
            Shipment.Status.RETURNED: "GERETURN0",
        }
        map_headings = {
            Shipment.Status.COLLECTED: "Delivery map",
            Shipment.Status.DEPOT: "Delivery map",
            Shipment.Status.OUT: "Courier location",
            Shipment.Status.DELIVERED: "Delivery destination",
            Shipment.Status.HOLD: "Shipment location",
            Shipment.Status.RETURNED: "Shipment location",
        }
        for status, message in messages.items():
            with self.subTest(status=status):
                shipment = Shipment.objects.create(
                    number=numbers[status],
                    recipient="Test recipient",
                    status=status,
                )
                response = self.client.get(f"/track/{shipment.number}/")

                self.assertContains(response, message)
                self.assertContains(response, map_headings[status])
                if status in (Shipment.Status.HOLD, Shipment.Status.RETURNED):
                    self.assertContains(response, "Contact support")
                    self.assertNotContains(response, "Delivery progress")
                elif status == Shipment.Status.DELIVERED:
                    self.assertNotContains(response, 'hx-trigger="every 10s"')
                else:
                    self.assertContains(response, 'hx-trigger="every 10s"')

    def test_unknown_tracking_number_returns_not_found_message(self):
        response = self.client.get("/track/GE7K2M9PQR/")

        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "We couldn’t find that tracking number.", status_code=404)
        self.assertContains(response, 'id="live-map"', status_code=404)
        self.assertNotContains(response, 'id="services"', status_code=404)

    def test_tracking_form_redirects_to_dedicated_page(self):
        shipment = Shipment.objects.create(number="GE7K2M9PQR", recipient="Test recipient")

        response = self.client.post("/track/", {"number": f" {shipment.number.lower()} "})

        self.assertRedirects(response, f"/track/{shipment.number}/")


class DeliveryLocationTests(TestCase):
    def test_admin_takes_place_names_not_coordinates(self):
        request = RequestFactory().get("/admin/core/shipment/add/")
        form = ShipmentAdmin(Shipment, admin.site).get_form(request)()

        for name in ("latitude", "longitude", "delivery_latitude", "delivery_longitude"):
            self.assertNotIn(name, form.fields)
        for name in ("delivery_location", "current_location", "description", "weight_kg", "pieces"):
            self.assertIn(name, form.fields)

    def test_parcel_details_show_on_tracking_page(self):
        Shipment.objects.create(
            number="GEPARCEL1", recipient="R", description="Laptop", weight_kg="2.50", pieces=2
        )
        response = self.client.get("/track/GEPARCEL1/")
        self.assertContains(response, "Laptop (2 pieces)")
        self.assertContains(response, "2.50 kg")
