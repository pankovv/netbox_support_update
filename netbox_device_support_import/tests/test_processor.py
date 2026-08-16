from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from dcim.models import Device, DeviceRole, DeviceType, Manufacturer, Site

from netbox_device_support_import.importer import ImportProcessor
from netbox_device_support_import.models import DeviceSupportData, ImportRun


class ImportProcessorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        manufacturer = Manufacturer.objects.create(name="Test", slug="test")
        device_type = DeviceType.objects.create(
            manufacturer=manufacturer, model="Router", slug="router"
        )
        role = DeviceRole.objects.create(name="Network", slug="network")
        site = Site.objects.create(name="Test Site", slug="test-site")
        cls.device = Device.objects.create(
            name="router-1",
            serial="ABC123",
            device_type=device_type,
            role=role,
            site=site,
            status="active",
        )

    def setUp(self):
        self.run = ImportRun.objects.create(
            source_file=SimpleUploadedFile(
                "devices.csv", b"serial,support_type\nABC123,Premium\n"
            ),
            original_filename="devices.csv",
        )
        self.processor = ImportProcessor(self.run.pk)

    def test_updates_existing_device_without_creating_another(self):
        self.processor.update_device(
            "abc123", {"serial": "abc123", "support_type": "Premium"}, 2
        )

        self.assertEqual(Device.objects.count(), 1)
        self.device.refresh_from_db()
        self.assertEqual(self.device.serial, "abc123")
        support = DeviceSupportData.objects.get(device=self.device)
        self.assertEqual(support.support_type, "Premium")
        self.assertEqual(self.processor.run.updated_count, 1)

    def test_missing_device_is_skipped(self):
        self.processor.update_device(
            "MISSING", {"serial": "MISSING", "support_type": "Premium"}, 2
        )

        self.assertEqual(Device.objects.count(), 1)
        self.assertEqual(self.processor.run.skipped_count, 1)
        log = self.run.logs.get()
        self.assertEqual(log.serial, "MISSING")
        self.assertEqual(log.level, "warning")
