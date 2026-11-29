import unittest
from datetime import date
from decimal import Decimal

from dz import (
    EQUIPMENT_TYPES, Camera, Customer, Equipment, InventoryTagMixin, Laptop,
    Money, RentalService, WarrantyMixin, create_equipment,
)


def make_camera():
    return create_equipment(
        "camera", equipment_id="EQ-001", name="Mirrorless camera",
        daily_rate=Money(Decimal("25.00")), sensor="APS-C",
        warranty_months=24, inventory_tag="INV-001",
    )


class MoneyTests(unittest.TestCase):
    def test_add(self):
        self.assertEqual(Money(Decimal("1.50")) + Money(Decimal("2.50")), Money(Decimal("4.00")))

    def test_add_different_currency(self):
        with self.assertRaises(ValueError):
            Money(Decimal("1"), "EUR") + Money(Decimal("1"), "USD")

    def test_mul(self):
        self.assertEqual(str(Money(Decimal("25")) * 3), "75.00 EUR")
        with self.assertRaises(ValueError):
            Money(Decimal("25")) * -1
        with self.assertRaises(TypeError):
            Money(Decimal("25")) * 1.5


class EquipmentTests(unittest.TestCase):
    def test_abstract(self):
        with self.assertRaises(TypeError):
            Equipment(equipment_id="X", name="X", daily_rate=Money(Decimal("1")))

    def test_bad_rate(self):
        with self.assertRaises(ValueError):
            create_equipment("laptop", equipment_id="E", name="N",
                             daily_rate=Money(Decimal("0")), model="M", inventory_tag="T")

    def test_factory_and_registry(self):
        self.assertIs(EQUIPMENT_TYPES["camera"], Camera)
        self.assertIsInstance(make_camera(), Camera)
        with self.assertRaises(ValueError):
            create_equipment("drone")

    def test_mro(self):
        self.assertEqual(Camera.__mro__[:4], (Camera, WarrantyMixin, InventoryTagMixin, Equipment))
        details = make_camera().details()
        self.assertIn("инв. № INV-001", details)
        self.assertIn("гарантия 24 мес.", details)


class CustomerTests(unittest.TestCase):
    def test_empty_name(self):
        with self.assertRaises(ValueError):
            Customer("C-001", "", "alex@example.org")


class RentalServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = RentalService()
        self.service.register_customer(Customer("C-001", "Alex Smith", "alex@example.org"))
        self.camera = make_camera()
        self.service.add_equipment(self.camera)

    def rent(self, rental_id="R-001"):
        return self.service.create_rental(rental_id, "C-001", "EQ-001",
                                          date(2026, 11, 20), date(2026, 11, 23))

    def test_rent_and_return(self):
        rental = self.rent()
        self.assertFalse(self.camera.is_available)
        self.assertEqual(str(rental.total_cost), "75.00 EUR")
        self.service.return_rental("R-001", date(2026, 11, 22))
        self.assertTrue(self.camera.is_available)
        self.assertEqual(str(rental.total_cost), "50.00 EUR")

    def test_one_day(self):
        rental = self.service.create_rental("R-001", "C-001", "EQ-001",
                                            date(2026, 11, 20), date(2026, 11, 20))
        self.assertEqual(rental.rental_days, 1)

    def test_rent_twice(self):
        self.rent()
        with self.assertRaises(Exception):
            self.rent("R-002")

    def test_duplicate_ids(self):
        with self.assertRaises(Exception):
            self.service.register_customer(Customer("C-001", "Bob", "bob@example.org"))
        with self.assertRaises(Exception):
            self.service.add_equipment(make_camera())

    def test_unknown_customer(self):
        with self.assertRaises(Exception):
            self.service.create_rental("R-001", "C-999", "EQ-001",
                                       date(2026, 11, 20), date(2026, 11, 23))

    def test_bad_dates(self):
        with self.assertRaises(ValueError):
            self.service.create_rental("R-001", "C-001", "EQ-001",
                                       date(2026, 11, 20), date(2026, 11, 19))
        self.rent()
        with self.assertRaises(ValueError):
            self.service.return_rental("R-001", date(2026, 11, 19))

    def test_return_twice(self):
        self.rent()
        self.service.return_rental("R-001", date(2026, 11, 23))
        with self.assertRaises(Exception):
            self.service.return_rental("R-001", date(2026, 11, 24))

    def test_log_operation(self):
        self.rent()
        self.service.return_rental("R-001", date(2026, 11, 23))
        self.assertEqual(self.service.operation_log, ("create_rental", "return_rental"))
        self.assertEqual(RentalService.create_rental.__name__, "create_rental")


if __name__ == "__main__":
    unittest.main()
