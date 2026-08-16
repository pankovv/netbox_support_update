import io
from datetime import date
from unittest import TestCase

from django.core.exceptions import ValidationError

from netbox_device_support_import.importer import parse_date, preview_file


class NamedBytesIO(io.BytesIO):
    def open(self, mode="rb"):
        self.seek(0)

    def close(self):
        self.seek(0)


class ImporterTests(TestCase):
    def test_csv_preview(self):
        source = NamedBytesIO(b"serial;contract\nABC123;C-42\n")
        headers, rows = preview_file(source, "devices.csv")
        self.assertEqual(headers, ["serial", "contract"])
        self.assertEqual(rows, [["ABC123", "C-42"]])

    def test_supported_dates(self):
        self.assertEqual(parse_date("2026-08-16"), date(2026, 8, 16))
        self.assertEqual(parse_date("16.08.2026"), date(2026, 8, 16))
        self.assertIsNone(parse_date(""))

    def test_invalid_date(self):
        with self.assertRaises(ValidationError):
            parse_date("not-a-date")
