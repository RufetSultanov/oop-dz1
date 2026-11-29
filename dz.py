"""Стартовый код ДЗ1. Заполняйте TODO, сохраняя публичные интерфейсы.
Подсказка: сначала реализуйте Money и Equipment, затем наследников и сервис.
"""
from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from functools import wraps
from typing import Any, Callable, TypeVar, cast


class RentalError(Exception):
    """Исключение для ошибок проката"""


class DuplicateIdError(RentalError):
    pass


class NotFoundError(RentalError):
    pass


class EquipmentNotAvailableError(RentalError):
    pass


class RentalAlreadyClosedError(RentalError):
    pass


class CurrencyMismatchError(ValueError):
    pass


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str = "EUR"

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal):
            raise TypeError("amount должен быть Decimal")
        if not self.amount.is_finite():
            raise ValueError("amount должен быть конечным числом")
        if not isinstance(self.currency, str) or not re.fullmatch(r"[A-Z]{3}", self.currency):
            raise ValueError(f"Некорректный код валюты: {self.currency!r}")

    def __add__(self, other: object) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        if other.currency != self.currency:
            raise CurrencyMismatchError(
                f"Нельзя сложить {self.currency} и {other.currency}"
            )
        return Money(self.amount + other.amount, self.currency)

    def __mul__(self, multiplier: object) -> Money:
        if not isinstance(multiplier, int) or isinstance(multiplier, bool):
            return NotImplemented
        if multiplier < 0:
            raise ValueError("Количество дней не может быть отрицательным")
        return Money(self.amount * multiplier, self.currency)

    __rmul__ = __mul__

    def __str__(self) -> str:
        return f"{self.amount.quantize(Decimal('0.01'))} {self.currency}"

def _check_not_empty(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Поле {field_name} не может быть пустым")
    return value

EQUIPMENT_TYPES: dict[str, type[Equipment]] = {}


class Equipment(ABC):
    def __init__(self, *, equipment_id: str, name: str, daily_rate: Money) -> None:
        self._equipment_id = _check_not_empty(equipment_id, "equipment_id")
        self._name = _check_not_empty(name, "name")
        if not isinstance(daily_rate, Money):
            raise TypeError("daily_rate должен быть Mooney")
        if daily_rate.amount <= 0:
            raise ValueError("Дневная ставка должна быть положительной")
        self._daily_rate = daily_rate
        self._is_available = True

    @property
    def equipment_id(self) -> str:
        return self._equipment_id
    
    @property
    def name(self) -> str:
        return self._name

    @property
    def daily_rate(self) -> Money:
        return self._daily_rate

    @property
    def is_available(self) -> bool:
        return self._is_available

    @abstractmethod
    def specifications(self) -> str:
        raise NotImplementedError

    def details(self) -> str:
        return (f"{self.name} [{self.equipment_id}]: {self.specifications()}, "
                f"{self.daily_rate}/день")

    def mark_rented(self) -> None:
        if not self._is_available:
            raise EquipmentNotAvailableError(f"Оборудование {self.equipment_id} уже выдано")
        self._is_available = False

    def mark_returned(self) -> None:
        if self._is_available:
            raise RentalError(f"Оборудование {self.equipment_id} не было выдано")
        self._is_available = True

    def __repr__(self) -> str:
        return f"{type(self).__name__}(equipment_id={self.equipment_id!r})"


class WarrantyMixin:
    def __init__(self, *, warranty_months: int, **kwargs: Any) -> None:
        if not isinstance(warranty_months, int) or isinstance(warranty_months, bool) or warranty_months < 0:
            raise ValueError("warranty_months должен быть целым неотрицательным числом")
        self._warranty_months = warranty_months
        super().__init__(**kwargs)

    @property
    def warranty_months(self) -> int:
        return self._warranty_months

    def details(self) -> str:
        base = super().details()
        return f"{base}; гарантия {self._warranty_months} мес."


class InventoryTagMixin:
    def __init__(self, *, inventory_tag: str, **kwargs: Any) -> None:
        self._inventory_tag = _check_not_empty(inventory_tag, "inventory_tag")
        super().__init__(**kwargs)

    @property
    def inventory_tag(self) -> str:
        return self._inventory_tag

    def details(self) -> str:
        base = super().details()
        return f"{base}; инв. № {self._inventory_tag}"


E = TypeVar("E", bound=type[Equipment])


def register_equipment(kind: str) -> Callable[[E], E]:
    _check_not_empty(kind, "kind")

    def decorator(cls: E) -> E:
        if kind in EQUIPMENT_TYPES:
            raise ValueError(f"Тип оборудования {kind!r} уже зарегистрирован")
        EQUIPMENT_TYPES[kind] = cls
        return cls

    return decorator


@register_equipment("camera")
class Camera(WarrantyMixin, InventoryTagMixin, Equipment):
    def __init__(self, *, sensor: str, **kwargs: Any) -> None:
        self._sensor = _check_not_empty(sensor, "sensor")
        super().__init__(**kwargs)

    @property
    def sensor(self) -> str:
        return self._sensor

    def specifications(self) -> str:
        return f"сенсор {self._sensor}"


@register_equipment("laptop")
class Laptop(InventoryTagMixin, Equipment):
    def __init__(self, *, model: str, **kwargs: Any) -> None:
        self._model = _check_not_empty(model, "model")
        super().__init__(**kwargs)

    @property
    def model(self) -> str:
        return self._model

    def specifications(self) -> str:
        return f"модель {self._model}"


def create_equipment(kind: str, **kwargs: Any) -> Equipment:
    try:
        cls = EQUIPMENT_TYPES[kind]
    except KeyError:
        raise ValueError(f"Неизвестный тип оборудования: {kind!r}") from None
    return cls(**kwargs)


F = TypeVar("F", bound=Callable[..., Any])


def log_operation(func: F) -> F:
    @wraps(func)
    def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
        result = func(self, *args, **kwargs)
        self._operation_log.append(func.__name__)
        return result

    return cast(F, wrapper)


@dataclass(frozen=True)
class Customer:
    customer_id: str
    name: str
    email: str

    def __post_init__(self) -> None:
        _check_not_empty(self.customer_id, "customer_id")
        _check_not_empty(self.name, "name")
        _check_not_empty(self.email, "email")
        if "@" not in self.email:
            raise ValueError(f"Некорректный email: {self.email!r}")


class Rental:
    def __init__(self, rental_id: str, customer: Customer, equipment: Equipment,
                 start_date: date, planned_return_date: date) -> None:
        self._rental_id = _check_not_empty(rental_id, "rental_id")
        if planned_return_date < start_date:
            raise ValueError("Плановая дата возврата раньше даты начала")
        self._customer = customer
        self._equipment = equipment
        self._start_date = start_date
        self._planned_return_date = planned_return_date
        self._returned_on: date | None = None

    @property
    def rental_id(self) -> str:
        return self._rental_id

    @property
    def customer(self) -> Customer:
        return self._customer

    @property
    def equipment(self) -> Equipment:
        return self._equipment

    @property
    def start_date(self) -> date:
        return self._start_date

    @property
    def planned_return_date(self) -> date:
        return self._planned_return_date

    @property
    def returned_on(self) -> date | None:
        return self._returned_on

    @property
    def is_closed(self) -> bool:
        return self.returned_on is not None

    @property
    def rental_days(self) -> int:
        end = self._returned_on if self._returned_on is not None else self._planned_return_date
        return max(1, (end - self._start_date).days)

    @property
    def total_cost(self) -> Money:
        return self._equipment.daily_rate * self.rental_days

    def close(self, returned_on: date) -> None:
        if self.is_closed:
            raise RentalAlreadyClosedError(f"Прокат {self.rental_id} уже закрыт")
        if returned_on < self._start_date:
            raise ValueError("Дата возврата раньше даты начала")
        self._returned_on = returned_on

    def __repr__(self) -> str:
        return f"Rental(rental_id={self.rental_id!r}, closed={self.is_closed})"


class RentalService:
    def __init__(self) -> None:
        self._customers: dict[str, Customer] = {}
        self._equipment: dict[str, Equipment] = {}
        self._rentals: dict[str, Rental] = {}
        self._operation_log: list[str] = []

    @property
    def operation_log(self) -> tuple[str, ...]:
        return tuple(self._operation_log)

    def register_customer(self, customer: Customer) -> None:
        if customer.customer_id in self._customers:
            raise DuplicateIdError(f"Клиент {customer.customer_id} уже зарегистрирован")
        self._customers[customer.customer_id] = customer

    def add_equipment(self, equipment: Equipment) -> None:
        if equipment.equipment_id in self._equipment:
            raise DuplicateIdError(f"Оборудование {equipment.equipment_id} уже добавлено")
        self._equipment[equipment.equipment_id] = equipment

    def _get_customer(self, customer_id: str) -> Customer:
        try:
            return self._customers[customer_id]
        except KeyError:
            raise NotFoundError(f"Клиент {customer_id} не найден") from None

    def _get_equipment(self, equipment_id: str) -> Equipment:
        try:
            return self._equipment[equipment_id]
        except KeyError:
            raise NotFoundError(f"Оборудование {equipment_id} не найдено") from None

    @log_operation
    def create_rental(self, rental_id: str, customer_id: str, equipment_id: str,
                      start_date: date, planned_return_date: date) -> Rental:
        if rental_id in self._rentals:
            raise DuplicateIdError(f"Прокат {rental_id} уже существует")
        customer = self._get_customer(customer_id)
        equipment = self._get_equipment(equipment_id)
        if not equipment.is_available:
            raise EquipmentNotAvailableError(f"Оборудование {equipment_id} уже выдано")
        rental = Rental(rental_id, customer, equipment, start_date, planned_return_date)
        equipment.mark_rented()
        self._rentals[rental_id] = rental
        return rental

    @log_operation
    def return_rental(self, rental_id: str, returned_on: date) -> Rental:
        rental = self.get_rental(rental_id)
        rental.close(returned_on)
        rental.equipment.mark_returned()
        return rental

    def get_rental(self, rental_id: str) -> Rental:
        try:
            return self._rentals[rental_id]
        except KeyError:
            raise NotFoundError(f"Прокат {rental_id} не найден") from None

    def customer_rentals(self, customer_id: str) -> tuple[Rental, ...]:
        self._get_customer(customer_id)
        return tuple(r for r in self._rentals.values() if r.customer.customer_id == customer_id)


if __name__ == "__main__":
    service = RentalService()
    customer = Customer("C-001", "Alex Smith", "alex@example.org")
    camera = create_equipment(
        "camera", equipment_id="EQ-001", name="Mirrorless camera",
        daily_rate=Money(Decimal("25.00")), sensor="APS-C",
        warranty_months=24, inventory_tag="INV-001",
    )
    service.register_customer(customer)
    service.add_equipment(camera)
    rental = service.create_rental(
        "R-001", "C-001", "EQ-001", date(2026, 11, 20), date(2026, 11, 23)
    )
    print(camera.details(), rental.total_cost)
    print([cls.__name__ for cls in Camera.__mro__])
    service.return_rental("R-001", date(2026, 11, 22))
    print(rental.total_cost, camera.is_available, service.operation_log)
