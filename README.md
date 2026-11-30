# ДЗ1 — Система проката оборудования

Модуль на Python для проката оборудования: клиенты, оборудование (Camera, Laptop), оформление и возврат проката, расчёт стоимости.

## Требования
Python 3.10+, сторонние библиотеки не нужны.

## Запуск
```bash
python dz.py
```

Вывод:
```
Mirrorless camera [EQ-001]: сенсор APS-C, 25.00 EUR/день; инв. № INV-001; гарантия 24 мес. 75.00 EUR
['Camera', 'WarrantyMixin', 'InventoryTagMixin', 'Equipment', 'ABC', 'object']
50.00 EUR True ('create_rental', 'return_rental')
```

## Тесты
```bash
python -m unittest -v
```

## Структура
- `Money` — денежная сумма на `Decimal`, поддерживает `+`, `*` (на целое число дней) и `__str__`. При сложении разных валют выбрасывается `CurrencyMismatchError`, при неподходящем типе операнда возвращается `NotImplemented`.
- `Equipment` — абстрактный базовый класс, абстрактный метод `specifications()`.
- `Camera`, `Laptop` — конкретные типы, регистрируются декоратором `@register_equipment`. Создаются через `create_equipment(kind, **kwargs)`.
- `WarrantyMixin`, `InventoryTagMixin` — миксины с гарантией и инвентарным номером.
- `Customer` — `@dataclass(frozen=True)`.
- `Rental` — прокат: даты, закрытие и стоимость.
- `RentalService` — регистрация, выдача, возврат и поиск прокатов. Выдача и возврат логируются декоратором `@log_operation`.

## Миксины и порядок базовых классов
`InventoryTagMixin` нужен и камере, и ноутбуку: у всего оборудования пункта проката есть инвентарный номер. Поэтому эта логика вынесена в миксин, а не скопирована в два класса. `WarrantyMixin` подключён только к камере, у ноутбука гарантия в этой модели не учитывается.

```python
class Camera(WarrantyMixin, InventoryTagMixin, Equipment)
```

Миксины стоят перед `Equipment`, чтобы их `details()` и `__init__()` вызывались раньше базового класса и дополняли его. `Equipment` стоит последним, потому что на нём цепочка заканчивается.

## MRO

```python
>>> [cls.__name__ for cls in Camera.__mro__]
['Camera', 'WarrantyMixin', 'InventoryTagMixin', 'Equipment', 'ABC', 'object']
```

Вызов `details()` у камеры:
1. В `Camera` метода `details()` нет, поэтому берётся `WarrantyMixin.details()`.
2. Он вызывает `super().details()`, и следующим по MRO идёт `InventoryTagMixin.details()`.
3. Тот вызывает `super().details()`, и вызывается `Equipment.details()`, который собирает основную строку.
4. При возврате по цепочке сначала добавляется инвентарный номер, потом гарантия.

С `__init__` так же: каждый класс забирает свой аргумент (`sensor`, `warranty_months`, `inventory_tag`), а остальное передаёт дальше через `super().__init__(**kwargs)`. В итоге до `Equipment` доходят только `equipment_id`, `name` и `daily_rate`.

## Почему super() вызывает следующий класс в MRO, а не родителя
`super()` ищет метод не у родителя текущего класса, а у класса, который идёт следующим в MRO объекта `self`. MRO строится один раз для конкретного класса (`Camera`) по алгоритму C3.

Например, у `InventoryTagMixin` родитель `object`. Но если объект — `Camera`, то `super()` внутри `InventoryTagMixin` вызовет `Equipment`, потому что он следующий в `Camera.__mro__`. В `Laptop` этот же миксин тоже вызовет `Equipment`, но по MRO самого `Laptop`. Благодаря этому каждый класс в цепочке вызывается ровно один раз, а миксины ничего не знают о том, с какими классами их скомбинируют.