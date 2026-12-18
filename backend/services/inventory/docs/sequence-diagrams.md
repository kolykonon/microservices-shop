# Диаграммы последовательностей складского сервиса

## Общие соглашения

- API проверяет JWT, права пользователя или межсервисную авторизацию и валидирует входные данные. Сервис выполняет бизнес-правила, репозиторий обращается к PostgreSQL. Доменные исключения преобразуются в HTTP-ответы обработчиками FastAPI.
- Запись остатков, истории (`stock_movements`), исходящих событий (`outbox_events`) и идентификатора обработанного входящего события (`processed_events`) при необходимости выполняется в одной транзакции. При технической ошибке транзакция откатывается целиком.
- Для операций с остатками используются блокировки строк. При изменении нескольких позиций строки блокируются в согласованном порядке. Регистрация и изменение остатков согласуются с блокировкой склада, которую использует деактивация.
- Изменяющие HTTP-запросы используют `Idempotency-Key`. Повтор запроса с тем же ключом и содержимым возвращает ранее сохранённый результат. Повтор с другим содержимым отклоняется. Результат и ключ сохраняются вместе с изменениями в транзакции.
- После фиксации изменения остатков инвалидируются затронутые записи Redis. Для кэша используется TTL, а доступность при изменении остатков всегда проверяется в PostgreSQL.
- Order Service является оркестратором Saga оформления заказа. Складские команды Saga и их результаты передаются через RabbitMQ согласно [AsyncAPI](api-schema/asyncapi.yaml). HTTP-операции из OpenAPI являются альтернативным способом вызова складских операций.

## 1. Создание и редактирование склада

```mermaid
sequenceDiagram
    actor Admin as Администратор
    participant API as Inventory API
    participant Service as WarehouseService
    participant Repo as WarehouseRepo
    participant DB as PostgreSQL

    Admin->>API: Создать или изменить склад
    API->>Service: Проверенные данные склада
    alt Создание
        Service->>Repo: Создать активный склад
        Repo->>DB: INSERT INTO warehouses
    else Редактирование
        Service->>Repo: Обновить название и адрес
        Repo->>DB: UPDATE warehouses
    end
    alt Изменение успешно
        DB-->>Repo: Сохранённый склад
        Repo-->>Service: Склад
        Service-->>API: Данные склада
        API-->>Admin: 201 Created или 200 OK
    else Склад отсутствует или нарушена уникальность
        DB-->>Repo: Склад отсутствует или ошибка ограничения
        Repo-->>Service: Результат или ошибка
        Service-->>API: Доменное исключение
        API-->>Admin: 404 Not Found или 409 Conflict
    end
```

## 2. Деактивация и удаление склада

Деактивация сохраняет склад и его историю и допускается при нулевых остатках, включая отдельно учтённый брак. Удаление предусмотрено для нового склада без зависимых складских данных.

```mermaid
sequenceDiagram
    actor Admin as Администратор
    participant API as Inventory API
    participant Service as WarehouseService
    participant Repo as WarehouseRepo
    participant DB as PostgreSQL

    Admin->>API: Деактивировать или удалить склад
    API->>Service: Идентификатор и операция
    Service->>Repo: Начать транзакцию и заблокировать склад
    Repo->>DB: BEGIN, SELECT warehouse FOR UPDATE
    alt Склад не найден
        Service->>Repo: Откатить транзакцию
        Service-->>API: Склад не найден
        API-->>Admin: 404 Not Found
    else Склад существует
        Service->>Repo: Проверить остатки и связанные записи
        Repo->>DB: SELECT складские позиции и историю
        DB-->>Repo: Данные склада
        Repo-->>Service: Остатки и зависимости
        alt Деактивация и все остатки равны нулю
            Service->>Repo: Установить is_active = false
            Repo->>DB: UPDATE warehouses, COMMIT
            Service-->>API: Склад деактивирован
            API-->>Admin: 200 OK
        else Удаление нового склада без зависимостей
            Service->>Repo: Удалить склад
            Repo->>DB: DELETE FROM warehouses, COMMIT
            Service-->>API: Склад удалён
            API-->>Admin: 204 No Content
        else Есть товар или зависимые записи при удалении
            Service->>Repo: Откатить транзакцию
            Service-->>API: Операция запрещена
            API-->>Admin: 409 Conflict
        end
    end
```

## 3. Список и карта складов

```mermaid
sequenceDiagram
    actor User as Пользователь
    participant UI as Клиентское приложение
    participant API as Inventory API
    participant Service as WarehouseService
    participant Repo as WarehouseRepo
    participant DB as PostgreSQL

    User->>UI: Открыть список складов или карту
    UI->>API: Запросить склады
    API->>Service: Получить список складов
    alt Открыта карта доступных складов
        Service->>Repo: Получить активные склады с адресами
    else Открыт полный список
        Service->>Repo: Получить все склады
    end
    Repo->>DB: SELECT FROM warehouses
    DB-->>Repo: Склады и адреса
    Repo-->>Service: Список складов
    Service-->>API: Список складов
    API-->>UI: 200 OK
    UI-->>User: Отобразить список или склады на карте
```

## 4. Регистрация SKU на складе

Регистрация создаёт `stock_items` с `quantity = 0` и `reserved_quantity = 0`. Первичное поступление товара проводится отдельной операцией оприходования. Регистрация может быть вызвана сотрудником или обработчиком события создания SKU из каталога (см. раздел 13).

```mermaid
sequenceDiagram
    actor Employee as Сотрудник склада
    participant API as Inventory API
    participant Service as StockService
    participant Catalog as Catalog
    participant Repo as StockRepo
    participant DB as PostgreSQL

    Employee->>API: Зарегистрировать SKU на складе
    API->>Service: warehouse_id, sku_id
    Service->>Catalog: Проверить существование SKU
    Catalog-->>Service: Результат проверки
    alt SKU не существует
        Service-->>API: SKU не найден
        API-->>Employee: 404 Not Found
    else SKU существует
        Service->>Repo: Заблокировать и проверить склад
        Repo->>DB: BEGIN, SELECT warehouse FOR SHARE
        DB-->>Repo: Склад
        Repo-->>Service: Склад и статус
        alt Склад активен
            Service->>Repo: Зарегистрировать складскую позицию
            Repo->>DB: INSERT INTO stock_items ON CONFLICT DO NOTHING
            Repo->>DB: Получить позицию, COMMIT
            Repo-->>Service: Существующая или новая позиция
            Service-->>API: Складская позиция
            API-->>Employee: Успешная регистрация
        else Склад отсутствует или неактивен
            Service->>Repo: Откатить транзакцию
            Service-->>API: Регистрация невозможна
            API-->>Employee: 404 Not Found или 409 Conflict
        end
    end
```

## 5. Получение остатков и проверка доступности

Один сценарий применяется к получению остатка SKU, списку остатков по складу, фильтрации, пагинации и проверке доступности одного или нескольких SKU. Для проверки заказа по списку SKU возвращается результат по каждой позиции.

```mermaid
sequenceDiagram
    actor Client as Клиент или сервис заказов
    participant API as Inventory API
    participant Service as StockService
    participant Cache as Redis
    participant Repo as StockRepo
    participant DB as PostgreSQL

    Client->>API: Запросить остатки или доступность SKU
    API->>Service: SKU, склад, количества, фильтры, страница
    Service->>Cache: Найти результат по параметрам запроса
    alt Действительная запись в кэше
        Cache-->>Service: Остатки
    else Кэш пуст или недоступен
        Service->>Repo: Получить остатки из PostgreSQL
        Repo->>DB: SELECT stock_items с фильтрами и пагинацией
        DB-->>Repo: quantity, reserved_quantity
        Repo-->>Service: Остатки
        Service->>Cache: Сохранить результат с TTL при доступности Redis
    end
    Service->>Service: available = quantity - reserved_quantity
    opt Запрошена проверка доступности
        Service->>Service: Сопоставить количество с available по SKU
    end
    Service-->>API: Остатки или результат проверки
    API-->>Client: 200 OK
```

Доступность при оформлении резерва проверяется заново под блокировками в PostgreSQL. Проверка доступности сама по себе резерв не создаёт.

## 6. Оприходование, списание и корректировка при инвентаризации

Для списания и корректировки обязательна причина. При инвентаризации `quantity` приводится к фактически пересчитанному количеству, а в историю записывается величина изменения. Если остаток совпадает с пересчитанным количеством, изменение не требуется.

```mermaid
sequenceDiagram
    actor Employee as Сотрудник склада
    participant API as Inventory API
    participant Service as StockService
    participant Repo as StockRepo
    participant DB as PostgreSQL
    participant Cache as Redis

    Employee->>API: Оприходование, списание или корректировка
    API->>Service: Склад, SKU, количество, тип, причина
    Service->>Repo: Начать транзакцию и заблокировать складскую позицию
    Repo->>DB: BEGIN, SELECT stock_items FOR UPDATE
    DB-->>Repo: Остаток и резерв
    Repo-->>Service: Текущее состояние
    Service->>Service: Рассчитать новый физический остаток
    alt Позиция отсутствует или операция нарушает бизнес-правила
        Service->>Repo: Откатить транзакцию
        Repo->>DB: ROLLBACK
        Service-->>API: Доменное исключение
        API-->>Employee: Ошибка операции
    else Допустимый остаток без изменения
        Service->>Repo: Завершить транзакцию без изменения остатков
        Repo->>DB: COMMIT
        Service-->>API: Текущий остаток
        API-->>Employee: 200 OK
    else Новый остаток допустим и не меньше резерва
        Service->>Repo: Сохранить остаток, историю и события
        Repo->>DB: UPDATE stock_items
        Repo->>DB: INSERT stock_movements (receipt, write_off или adjustment)
        Repo->>DB: INSERT outbox_events, COMMIT
        Repo-->>Service: Новый остаток
        Service->>Cache: Инвалидировать кэш остатков
        Service-->>API: Новый остаток
        API-->>Employee: 200 OK
    end
```

## 7. Перемещение товара между складами

Суммарный физический остаток по двум складам сохраняется. Перемещаться может доступное количество товара. Оба склада должны быть активны.

```mermaid
sequenceDiagram
    actor Employee as Сотрудник склада
    participant API as Inventory API
    participant Service as StockService
    participant Repo as StockRepo
    participant DB as PostgreSQL
    participant Cache as Redis

    Employee->>API: Переместить SKU между складами
    API->>Service: Склад-источник, склад-получатель, SKU, количество
    Service->>Repo: Заблокировать оба склада и обе складские позиции
    Repo->>DB: BEGIN, SELECT warehouses FOR SHARE
    opt SKU ещё не зарегистрирован на складе-получателе
        Repo->>DB: Создать нулевую складскую позицию
    end
    Repo->>DB: SELECT stock_items FOR UPDATE
    DB-->>Repo: Данные позиций
    Repo-->>Service: Остатки и активность складов
    alt Склады активны и доступны все перемещаемые единицы
        Service->>Repo: Изменить обе позиции и зафиксировать операции
        Repo->>DB: UPDATE источник и получатель
        Repo->>DB: INSERT stock_movements (transfer_out, transfer_in)
        Repo->>DB: INSERT outbox_events, COMMIT
        Service->>Cache: Инвалидировать остатки обоих складов
        Service-->>API: Перемещение выполнено
        API-->>Employee: 200 OK
    else Операция невозможна
        Service->>Repo: Откатить транзакцию
        Repo->>DB: ROLLBACK
        Service-->>API: Доменное исключение
        API-->>Employee: Ошибка операции
    end
```

## 8. Создание атомарного резерва под заказ

Сервис заказов передаёт команду `inventory.reservation.create.v1` с `order_id`, идентификатором Saga и списком SKU с количеством. Складской сервис подбирает позиции на активных складах и резервирует заказ целиком. Способ выбора склада пока не определён требованиями, поэтому на диаграмме используется общий подбор доступных позиций. Создание резерва сериализуется по `order_id` в пределах транзакции вместе с отменой, а `UNIQUE (order_id)` защищает от дублирования записей.

```mermaid
sequenceDiagram
    participant Order as Order Service (Saga)
    participant MQ as RabbitMQ
    participant Handler as Inventory Event Handler
    participant Service as ReservationService
    participant Repo as ReservationRepo и StockRepo
    participant DB as PostgreSQL
    participant Cache as Redis

    Order-)MQ: inventory.reservation.create.v1
    MQ-)Handler: Команда создания резерва
    Handler->>Service: Резервирование заказа
    Service->>Repo: Начать транзакцию, сериализовать создание по order_id
    Repo->>DB: BEGIN, блокировка по order_id
    Repo->>DB: SELECT резерв и отметку отмены по order_id
    DB-->>Repo: Резерв и сведения об отмене
    Repo-->>Service: Результат поиска
    alt Заказ отменён или резерв уже существует
        Service->>Service: Проверить отмену, состав, статус и срок резерва
        Service->>Repo: Сохранить результат команды
        Repo->>DB: INSERT outbox_events, COMMIT
    else Резерв ещё не создан
        Service->>Repo: Получить и заблокировать подходящие складские позиции
        Repo->>DB: SELECT активные склады FOR SHARE
        Repo->>DB: SELECT stock_items FOR UPDATE
        DB-->>Repo: Физические и зарезервированные остатки
        Repo-->>Service: Доступные позиции
        Service->>Service: Проверить наличие всех SKU и распределить количества
        alt Достаточно всех товаров
            Service->>Repo: Создать pending-резерв со сроком действия
            Repo->>DB: INSERT reservations и reservation_items
            loop Для каждой выбранной позиции
                Repo->>DB: Увеличить reserved_quantity
                Repo->>DB: INSERT stock_movements (reserve)
            end
            Repo->>DB: INSERT outbox_events (успешный резерв, остатки), COMMIT
            Service->>Cache: Инвалидировать остатки
        else Хотя бы одной позиции недостаточно
            Service->>Repo: Сохранить результат отказа
            Repo->>DB: INSERT outbox_events (отказ резервирования), COMMIT
        end
    end
    Service-->>Handler: Результат сохранён
    Handler-->>MQ: ACK
    Note over DB,MQ: Outbox Relay публикует сохранённый результат
    MQ-)Order: inventory.reservation.created.v1 / inventory.reservation.rejected.v1
```

## 9. Подтверждение резерва и частичная отгрузка

Принято, что частичное подтверждение завершает резерв одной операцией. Отгруженное количество списывается, неотгруженная часть освобождается. Это совместимо со статусами резерва на ERD. Для нескольких последовательных частичных отгрузок понадобится хранить уже подтверждённое количество по каждой позиции и уточнить переходы статусов.

При полном подтверждении `quantity` и `reserved_quantity` уменьшаются на количество в резерве. При частичном подтверждении `quantity` уменьшается на фактически отгруженное количество, а `reserved_quantity` — на всё исходно зарезервированное количество.

В Saga инициатором является Order, который отправляет `inventory.reservation.confirm.v1` после фактической отгрузки. Успех или окончательный бизнес-отказ публикуется через outbox в `inventory.reservation.confirmed.v1` или `inventory.reservation.confirmation_rejected.v1` соответственно.

```mermaid
sequenceDiagram
    participant Caller as Inventory API или обработчик команды
    participant Service as ReservationService
    participant Repo as ReservationRepo и StockRepo
    participant DB as PostgreSQL
    participant Cache as Redis

    Caller->>Service: Подтвердить отгрузку (order_id, позиции, reservation_id для команды)
    Service->>Repo: Начать транзакцию, заблокировать резерв
    Repo->>DB: BEGIN, SELECT reservations FOR UPDATE
    DB-->>Repo: Статус, expires_at, позиции резерва
    Repo-->>Service: Резерв
    alt Резерв pending, идентификаторы и количества допустимы
        Service->>Repo: Заблокировать все позиции резерва
        Repo->>DB: SELECT stock_items FOR UPDATE
        DB-->>Repo: Остатки
        alt Срок действия резерва ещё не истёк
            loop Для каждой позиции резерва
                opt Отгружена часть или весь товар
                    Repo->>DB: Уменьшить quantity и reserved_quantity на отгруженное количество
                    Repo->>DB: INSERT stock_movements (sale)
                end
                opt Есть неотгруженный остаток резерва
                    Repo->>DB: Уменьшить reserved_quantity на неотгруженное количество
                    Repo->>DB: INSERT stock_movements (release)
                end
            end
            Repo->>DB: UPDATE reservations SET status = confirmed
            Repo->>DB: INSERT outbox_events, COMMIT
            Service->>Cache: Инвалидировать остатки
            Service-->>Caller: Резерв подтверждён
        else Срок действия истёк
            Service->>Repo: Сохранить результат отказа команды в outbox
            Repo->>DB: COMMIT
            Service-->>Caller: Резерв просрочен
        end
    else Резерв отсутствует, закрыт или данные недопустимы
        Service->>Repo: Сохранить результат отказа команды в outbox
        Repo->>DB: COMMIT
        Service-->>Caller: Подтверждение отклонено
    end
```

## 10. Отмена и автоматическое освобождение просроченного резерва

Отмена заказа и истечение срока используют одну операцию освобождения. Order отправляет компенсирующую команду `inventory.reservation.cancel.v1`. При отмене действующего резерва присваивается статус `cancelled`, при истечении срока — `expired`. Физический остаток сохраняется. Результат команды публикуется как `inventory.reservation.cancellation_completed.v1` или `inventory.reservation.cancellation_rejected.v1`, а переход резерва в `expired` порождает самостоятельное событие `inventory.reservation.expired.v1`.

```mermaid
sequenceDiagram
    participant Order as Inventory API или обработчик команды отмены
    participant Worker as Планировщик
    participant Service as ReservationService
    participant Repo as ReservationRepo и StockRepo
    participant DB as PostgreSQL
    participant Cache as Redis

    alt Отмена заказа
        Order->>Service: Освободить резерв по order_id
    else Периодическая проверка срока
        Worker->>Repo: Найти pending-резервы с истёкшим expires_at
        Repo->>DB: SELECT просроченные резервы
        DB-->>Repo: Идентификаторы
        Repo-->>Worker: Резервы для освобождения
        Worker->>Service: Освободить очередной просроченный резерв
    end
    Service->>Repo: Начать транзакцию, сериализовать по order_id и заблокировать резерв
    Repo->>DB: BEGIN, блокировка по order_id, SELECT reservations FOR UPDATE
    DB-->>Repo: Резерв и статус
    Repo-->>Service: Текущее состояние
    alt Резерв pending и условие освобождения выполнено
        Service->>Repo: Заблокировать складские позиции
        Repo->>DB: SELECT stock_items FOR UPDATE
        loop Для каждой позиции резерва
            Repo->>DB: Уменьшить reserved_quantity
            Repo->>DB: INSERT stock_movements (release)
        end
        Repo->>DB: UPDATE reservations (cancelled или expired)
        Repo->>DB: INSERT outbox_events, COMMIT
        Service->>Cache: Инвалидировать остатки
        Service-->>Service: Резерв освобождён
    else Команда отмены, резерв отсутствует
        Service->>Repo: Сохранить отметку отмены по order_id и успешный результат в outbox
        Repo->>DB: COMMIT
    else Команда отмены, резерв уже cancelled или expired
        Service->>Repo: Сохранить успешный результат в outbox
        Repo->>DB: COMMIT
    else Команда отмены, резерв confirmed
        Service->>Repo: Сохранить результат отказа в outbox
        Repo->>DB: COMMIT
    else Планировщик: резерв завершён, отсутствует или ещё не просрочен
        Service->>Repo: Завершить транзакцию без изменения остатков
        Repo->>DB: COMMIT
        Service-->>Service: Освобождение не требуется
    end
    alt Запрос отмены заказа
        Service-->>Order: Результат освобождения
    else Проверка срока
        Service-->>Worker: Результат обработки
    end
```

Планировщик обрабатывает найденные резервы по одному или небольшими партиями. Повторная проверка `status` и `expires_at` после блокировки защищает от гонки с подтверждением отгрузки. Отметка отмены без резерва защищает от запоздавшей команды создания.

## 11. Получение истории складских операций

```mermaid
sequenceDiagram
    actor Employee as Сотрудник склада
    participant API as Inventory API
    participant Service as StockHistoryService
    participant Repo as StockMovementRepo
    participant DB as PostgreSQL

    Employee->>API: Получить историю операций
    API->>Service: SKU или склад, тип операции, период, страница
    Service->>Repo: Получить отфильтрованные операции
    Repo->>DB: SELECT stock_movements JOIN stock_items с фильтрами
    DB-->>Repo: Операции, остатки до и после, причины
    Repo-->>Service: Страница истории
    Service-->>API: История операций
    API-->>Employee: 200 OK
```

## 12. Возврат товара и учёт брака

Пригодный возврат увеличивает доступный остаток. Брак учитывается отдельно и исключается из остатка, пригодного для продажи. Если товар повреждён на складе, он списывается из доступного остатка и учитывается как брак. Отдельный остаток брака и его операции требуют расширения текущей ERD. На диаграмме показан предполагаемый бизнес-процесс без привязки к ещё не определённому названию таблицы.

```mermaid
sequenceDiagram
    actor Employee as Сотрудник склада
    participant API as Inventory API
    participant Service as StockService
    participant Repo as Репозитории остатков и брака
    participant DB as PostgreSQL
    participant Cache as Redis

    Employee->>API: Зарегистрировать возврат или повреждение товара
    API->>Service: Склад, SKU, количество, состояние и причина
    Service->>Repo: Начать транзакцию и заблокировать необходимые остатки
    Repo->>DB: BEGIN, SELECT stock_items FOR UPDATE
    DB-->>Repo: Остатки
    Repo-->>Service: Текущее состояние
    Service->>Service: Проверить количество, состояние и возможность операции
    alt Недопустимое количество или другая ошибка
        Service->>Repo: Откатить транзакцию
        Repo->>DB: ROLLBACK
        Service-->>API: Доменное исключение
        API-->>Employee: Ошибка операции
    else Пригодный возвращённый товар
        Service->>Repo: Вернуть товар в доступный остаток
        Repo->>DB: Увеличить quantity, INSERT stock_movements (return)
    else Возвращённый товар непригоден
        Service->>Repo: Зарегистрировать брак отдельно
        Repo->>DB: Увеличить остаток брака, записать операцию брака
    else Повреждён доступный товар на складе
        Service->>Repo: Списать пригодный остаток и учесть брак
        Repo->>DB: Уменьшить quantity, INSERT stock_movements (write_off)
        Repo->>DB: Увеличить остаток брака, записать операцию брака
    else Утилизация ранее учтённого брака
        Service->>Repo: Списать брак
        Repo->>DB: Уменьшить остаток брака, записать причину списания
    end
    opt Операция выполнена успешно
        Repo->>DB: INSERT outbox_events, COMMIT
        Service->>Cache: Инвалидировать изменённые остатки
        Service-->>API: Результат операции
        API-->>Employee: 200 OK
    end
```

## 13. Обработка входящих сообщений RabbitMQ

Событие `catalog.sku.created.v1` вызывает автоматическую регистрацию нулевых позиций на активных складах. Order управляет резервом командами `inventory.reservation.create.v1`, `inventory.reservation.confirm.v1` и `inventory.reservation.cancel.v1`, которые запускают сценарии из разделов 8–10 соответственно. Все операции обработчика выполняются в общей транзакции с записью `processed_events`, включая изменения и исходящие события вызываемого сервиса.

```mermaid
sequenceDiagram
    participant Producer as Catalog или Order Service
    participant MQ as RabbitMQ
    participant Handler as Inventory Event Handler
    participant Service as StockService / ReservationService
    participant Repo as Репозитории
    participant DB as PostgreSQL

    Producer-)MQ: catalog.sku.created.v1 / команды управления резервом
    MQ-)Handler: Сообщение с event_id
    Handler->>Repo: Начать транзакцию и зарегистрировать event_id
    Repo->>DB: BEGIN, INSERT processed_events ON CONFLICT DO NOTHING
    DB-->>Repo: Добавлена строка или идентификатор уже существует
    Repo-->>Handler: Результат регистрации
    alt Сообщение обработано ранее
        Handler->>Repo: Завершить транзакцию
        Repo->>DB: COMMIT
        Handler-->>MQ: ACK
    else Новое сообщение
        alt SKU создан
            Handler->>Service: Зарегистрировать SKU на активных складах
        else Команда создания резерва
            Handler->>Service: Зарезервировать все товары заказа
        else Команда отмены резерва
            Handler->>Service: Освободить резерв
        else Команда подтверждения отгрузки
            Handler->>Service: Подтвердить резерв и списать товар
        end
        Service->>Repo: Применить бизнес-операцию в общей транзакции
        Repo->>DB: Изменения остатков, истории и outbox_events по необходимости
        alt Успешная обработка или окончательный бизнес-отказ
            Service-->>Handler: Результат обработки
            Handler->>Repo: Зафиксировать транзакцию
            Repo->>DB: COMMIT
            Handler-->>MQ: ACK
        else Техническая ошибка
            Service-->>Handler: Ошибка обработки
            Handler->>Repo: Откатить транзакцию
            Repo->>DB: ROLLBACK
            Handler-->>MQ: Повторная обработка через общий клиент
            opt Попытки исчерпаны
                MQ->>MQ: Маршрутизация сообщения в DLQ
            end
        end
    end
```

При успешной обработке изменения кэша проводятся после `COMMIT`. Повтор события с тем же идентификатором не изменяет остатки повторно.

## 14. Публикация результатов резервирования и событий изменения остатков

При изменении физического или зарезервированного количества сервис сохраняет итоговый остаток с новой `stock_version` и событие `inventory.stock.changed.v1` в `outbox_events`. Результат складской команды Saga и событие истечения срока резерва также сохраняются в outbox. Для уведомления о низком остатке принято правило перехода доступного количества через заданный порог вниз. Сам порог и его хранение предстоит определить.

```mermaid
sequenceDiagram
    participant Service as StockService / ReservationService
    participant Repo as Репозитории
    participant DB as PostgreSQL
    participant Relay as Outbox Relay
    participant MQ as RabbitMQ
    participant Consumer as Сервис-получатель

    Service->>Repo: Сохранить результат складской операции
    Repo->>DB: BEGIN, изменения остатков и истории по необходимости
    opt Изменился остаток
        Repo->>DB: INSERT outbox_events (inventory.stock.changed.v1)
        opt Доступный остаток достиг порога низкого остатка сверху
            Repo->>DB: INSERT outbox_events (inventory.stock.low.v1)
        end
    end
    opt Получен результат команды Saga или резерв истёк
        Repo->>DB: INSERT outbox_events (результат команды / reservation.expired)
    end
    Repo->>DB: COMMIT
    Repo-->>Service: Результат сохранён
    loop Периодическая публикация
        Relay->>DB: Получить неопубликованные outbox_events
        DB-->>Relay: События с постоянным event_id
        loop Для каждого события
            Relay->>MQ: Опубликовать событие
            alt Брокер подтвердил публикацию и сообщение маршрутизировано
                MQ-->>Relay: Publisher confirm
                Relay->>DB: Установить published_at
                MQ-)Consumer: Доставить событие
            else Ошибка, нет маршрута или подтверждение не получено
                Relay->>DB: Записать retry_count и last_error
            end
        end
    end
```

При неопределённом результате публикации или сбое между подтверждением брокера и обновлением `published_at` событие может быть отправлено повторно с тем же `event_id`. Получатели должны обрабатывать его идемпотентно.

## Решения, требующие уточнения

- Правило выбора складов для резерва и распределения одного SKU между складами.
- Правило регистрации ранее созданных SKU при создании нового склада.
- Продление срока резерва между оплатой и фактической отгрузкой.
- Семантика частичного подтверждения, если допускаются несколько отгрузок одного заказа.
- Модель отдельного учёта брака и причины списания брака.
- Порог низкого остатка и способ его хранения.
- Хранилище ключей идемпотентности HTTP-запросов, отсутствующее на текущей ERD.
- Формирование координат складов для отображения на карте.
