from django.test import TestCase
from django.contrib.auth.models import User
from accounts.models import Company
from .models import AssetCategory, AssetCategoryField, Asset, AssetFieldValue


class AssetTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name='Hexaa IT', short_name='HEX')
        self.cat = AssetCategory.objects.create(name='Laptop', short_name='LP', asset_type='hardware', is_bulk=False)
        self.field_ram = AssetCategoryField.objects.create(category=self.cat, name='RAM', short_name='ram', field_type='text', required=True)

    def test_unique_serial(self):
        a1 = Asset.objects.create(name='A', category=self.cat, company=self.company, serial_no='SN1')
        with self.assertRaises(Exception):
            Asset.objects.create(name='B', category=self.cat, company=self.company, serial_no='SN1')

    def test_dynamic_field_save(self):
        a = Asset.objects.create(name='A', category=self.cat, company=self.company, serial_no='SN2')
        AssetFieldValue.objects.update_or_create(asset=a, category_field=self.field_ram, defaults={'value': '16GB'})
        v = AssetFieldValue.objects.get(asset=a, category_field=self.field_ram)
        self.assertEqual(v.value, '16GB')

