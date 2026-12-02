
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Device
from .management.commands.seed_devices import luhn_imei


def payload(**overrides):
    """
    Returns valid test data for creating a device.
    You can override individual fields when testing.
    """
    data = {
        "device_id": "TF-600099",
        "device_name": "Cold Chain Tracker 99",
        "device_type": "TF6",
        "serial_number": "MOCKSN000099",
        "imei": luhn_imei(1234567890123),
        "iccid": "89010000000000000099",

        "manufacturer": "Demo Devices",
        "model_number": "TF6-PRIME",
        "hardware_version": "1.1",
        "firmware_version": "1.0.19",

        "battery_percentage": 85,
        "signal_strength": -68,

        "temperature": 5.25,
        "humidity": 62.50,

        "latitude": 13.034607,
        "longitude": 77.623421,
        "location_type": "WIFI",

        "power_source": "BATTERY",
        "is_charging": False,
        "is_online": True,

        "movement_status": "IDLE",
        "device_status": "AVAILABLE",

        "sampling_interval": 5,
        "upload_interval": 15,

        "last_reported_at": "2026-11-30T08:30:00Z",
        "manufactured_on": "2026-01-10",
        "registered_on": "2026-11-01",

        "contact_email": "operator@example.com",
        "contact_phone": "+12025550101",

        "description": "Mock tracker for testing."
    }

    data.update(overrides)
    return data


class DeviceAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

    # 1. Test device creation and retrieval
    def test_create_and_get(self):
        response = self.client.post(
            "/api/v1/devices/",
            payload(),
            format="json"
        )

        self.assertEqual(response.status_code, 201)

        detail = self.client.get(response["Location"])

        self.assertEqual(detail.status_code, 200)
        self.assertEqual(
            detail.data["data"]["device_id"],
            "TF-600099"
        )

    # 2. Test invalid upload interval
    def test_invalid_upload_interval(self):
        data = payload(upload_interval=12)

        response = self.client.post(
            "/api/v1/devices/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, 400)

    # 3. Test duplicate device ID
    def test_duplicate_identifier(self):

        first = self.client.post(
            "/api/v1/devices/",
            payload(),
            format="json"
        )

        self.assertEqual(first.status_code, 201)

        second_data = payload(
            device_name="Cold Chain Tracker 100",
            serial_number="MOCKSN000100",
            imei=luhn_imei(1234567890124),
            iccid="89010000000000000100"
        )

        # Same device_id, but different other unique identifiers
        second = self.client.post(
            "/api/v1/devices/",
            second_data,
            format="json"
        )

        self.assertEqual(second.status_code, 409)

    # 4. Test PATCH merged validation
    def test_patch_merged_validation(self):

        response = self.client.post(
            "/api/v1/devices/",
            payload(),
            format="json"
        )

        self.assertEqual(response.status_code, 201)

        pk = response.data["data"]["id"]

        # Existing upload_interval is 15.
        # New sampling_interval is 7.
        # 15 is not a multiple of 7, so PATCH must fail.
        patch_response = self.client.patch(
            f"/api/v1/devices/{pk}/",
            {"sampling_interval": 7},
            format="json"
        )

        self.assertEqual(patch_response.status_code, 400)

    # 5. Test soft delete
    def test_soft_delete(self):

        response = self.client.post(
            "/api/v1/devices/",
            payload(),
            format="json"
        )

        self.assertEqual(response.status_code, 201)

        pk = response.data["data"]["id"]

        delete_response = self.client.delete(
            f"/api/v1/devices/{pk}/"
        )

        self.assertEqual(delete_response.status_code, 204)

        device = Device.objects.get(pk=pk)

        self.assertTrue(device.is_deleted)
        self.assertIsNotNone(device.deleted_at)

        # Deleted device should not be accessible
        get_response = self.client.get(
            f"/api/v1/devices/{pk}/"
        )

        self.assertEqual(get_response.status_code, 404)
