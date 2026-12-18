# Ограничения базы данных складского сервиса

## `warehouses`

- `PRIMARY KEY (id)` идентифицирует склад.
- `name` обязателен и уникален (`UNIQUE (name)`). В текущей модели адрес представлен одним полем `address` и тоже обязателен и уникален (`UNIQUE (address)`).
- `is_active` обязателен. Новый склад активен по умолчанию (`DEFAULT true`).

## `stock_items`

- `PRIMARY KEY (id)` идентифицирует складскую позицию.
- `warehouse_id` и `sku_id` обязательны. `FOREIGN KEY (warehouse_id) REFERENCES warehouses (id)` требует существования склада.
- `UNIQUE (warehouse_id, sku_id)` разрешает иметь одну строку остатков для SKU на каждом складе. Один SKU может храниться на нескольких складах.
- `quantity` и `reserved_quantity` имеют тип `INTEGER` и обязательны. `CHECK (quantity >= 0)` запрещает отрицательный физический остаток. `CHECK (reserved_quantity >= 0 AND reserved_quantity <= quantity)` удерживает резерв в пределах физического остатка.
- Доступный остаток вычисляется как `quantity - reserved_quantity`.

## `stock_movements`

- `PRIMARY KEY (id)` идентифицирует складскую операцию. Обязательный `stock_item_id` ссылается на `stock_items (id)`.
- `type` обязателен и принимает значения из `stock_movement_type` на ERD.
- `quantity` имеет тип `INTEGER` и обязателен. `CHECK (quantity > 0)` задаёт положительный размер операции. Направление изменения определяется её типом и остатками до и после операции.
- `quantity_before`, `quantity_after`, `reserved_before` и `reserved_after` имеют тип `INTEGER` и обязательны. Состояние до операции защищает `CHECK (reserved_before >= 0 AND reserved_before <= quantity_before)`, состояние после неё защищает `CHECK (reserved_after >= 0 AND reserved_after <= quantity_after)`. Из этих условий следует, что физические остатки тоже неотрицательны.
- Для списания и корректировки обязательна причина. `CHECK (type NOT IN ('write_off', 'adjustment') OR NULLIF(btrim(reason), '') IS NOT NULL)` отклоняет `NULL`, пустую строку и строку из пробелов для этих операций.
- `created_at` обязателен для выборки истории за период.

## `reservations`

- `PRIMARY KEY (id)` идентифицирует резерв.
- `order_id` обязателен. `UNIQUE (order_id)` защищает от повторного создания резерва для одного заказа.
- `status` обязателен и принимает значения `pending`, `cancelled`, `confirmed` и `expired` из `reservation_status`.
- `created_at` и `expires_at` обязательны. `CHECK (expires_at > created_at)` требует, чтобы срок резерва истекал после его создания.

## `reservation_items`

- `PRIMARY KEY (id)` идентифицирует позицию резерва. `reservation_id` и `stock_item_id` обязательны и ссылаются на `reservations (id)` и `stock_items (id)` соответственно.
- `UNIQUE (reservation_id, stock_item_id)` допускает одну строку для каждой складской позиции в рамках резерва.
- `quantity` имеет тип `INTEGER` и обязателен. `CHECK (quantity > 0)` требует резервировать хотя бы одну единицу товара.

## `outbox_events` и `processed_events`

- `outbox_events.id` — первичный ключ исходящего события. `type`, `payload` и `created_at` обязательны. `published_at` допускает `NULL` до публикации, а `last_error` — при отсутствии ошибки. `retry_count` имеет тип `INTEGER`, обязателен и начинается с нуля (`DEFAULT 0`, `CHECK (retry_count >= 0)`).
- `processed_events.event_id` — первичный ключ входящего события. Он допускает только одну запись об обработке для каждого идентификатора. `event_type` и `processed_at` обязательны.

## `warehouse_cells` в текущей модели

- `UNIQUE (warehouse_id, code)` задаёт уникальный код ячейки в пределах склада. Оба поля обязательны, `warehouse_id` ссылается на `warehouses (id)`.
- `quantity` и `capacity` имеют тип `INTEGER` и обязательны. `CHECK (quantity >= 0)`, `CHECK (capacity >= 1)` и `CHECK (quantity <= capacity)` допускают пустую ячейку с положительной вместимостью и запрещают переполнение.
- `CHECK (quantity = 0 OR sku IS NOT NULL)` требует SKU для ячейки с товаром.

## Правила складских транзакций

- Резервирование проверяет доступность всех позиций заказа и обновляет их остатки в одной транзакции с блокировкой строк или атомарным изменением остатков. Подтверждение проверяет допустимость перехода статуса и срок резерва на момент операции.
- Перемещение между складами изменяет оба остатка в одной транзакции и сохраняет суммарное количество товара. Деактивация склада проверяет, что все его остатки равны нулю.
- Изменения остатков и записи в журнале операций сохраняются в одной транзакции. Если операция вызвана входящим событием или создаёт исходящее событие, запись в `processed_events` или `outbox_events` тоже сохраняется в этой транзакции.
