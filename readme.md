# HW3 — Service Mesh (Sidecar) + Mailer для Notes

Продолжение [проекта](https://github.com/ichinosekei/Notes_service)
- **ещё один микросервис** `mailer` — “отправка заметок по почте”;
- **service-mesh в формате sidecar proxy**: у каждого сервиса есть свой прокси-контейнер (nginx), который обеспечивает **HTTPS-everywhere**;

> Реальная отправка через публичные SMTP (Gmail) уперся в дополнительную безопастность, поэтому для демонстрации **MailHog** (локальный SMTP + web UI). Это делает запуск и проверку полностью воспроизводимыми.

---

## Что сделано
### 1) Service mesh
Сделано через **sidecar pattern**:
- рядом с каждым сервисом поднимается **nginx sidecar**;
- межсервисный трафик идёт **proxy → proxy**;
- внутри сервиса остаётся **обычный HTTP/gRPC без TLS**.

### 2) Новый микросервис `mailer`
- принимает запрос “отправь уведомление о заметке” (`POST /send-note`);
- отправляет письмо через SMTP (в демо — в MailHog);

### 3) HTTPS-everywhere без изменения Notes-сервиса
Notes-сервис **не получает сертификаты** и **не поднимает HTTPS сам**.
Вместо этого:
- Notes обращается по HTTP на **локальный порт sidecar**;
- sidecar делает **HTTPS** до sidecar другого сервиса;
- получающий sidecar расшифровывает и передаёт внутрь по HTTP.

---

## Архитектура (потоки трафика)

### Вход от пользователя (edge)
```
Client
  ├── HTTPS :443  ──► edge nginx ──► HTTPS :8444 (notes sidecar) ──► HTTP :8000 (notes app)
  └── gRPCs :8443 ─► edge nginx ──► gRPCs :8445 (notes sidecar) ──► gRPC :50051 (notes app)
```

### Межсервисный вызов Notes → Mailer (https-everywhere)
```
notes app (HTTP)
  └─► http://127.0.0.1:18080/send-note

notes sidecar (nginx, egress)
  └─► https://mailer:9443/send-note

mailer sidecar (nginx, ingress)
  └─► http://127.0.0.1:8001/send-note
```

---

## Сервисы в docker-compose

- `db` — Postgres
- `app1`, `app2` — два экземпляра Notes-сервиса
- `app1_sidecar`, `app2_sidecar` — sidecar nginx для каждого инстанса notes
- `mailer` — Mailer-сервис (FastAPI)
- `mailer_sidecar` — sidecar nginx для mailer
- `nginx` — edge nginx (TLS для клиентов + балансировка на sidecar notes)
- `mailhog` — локальный SMTP приёмник + web UI

---

## Запуск

```bash
docker compose up --build -d
```

Проверить, что контейнеры поднялись:

```bash
docker compose ps
```

---

## Проверка Notes (REST / SOAP / gRPC)

### REST — список заметок
```bash
curl -k https://localhost/notes
```

### REST — создать заметку

```bash
curl -k -X POST "https://localhost/notes?description=mesh%20test"
```

### SOAP — WSDL
```bash
curl -k https://localhost/soap/?wsdl
```

### gRPC — список заметок
```bash
grpcurl -insecure   -import-path app/transport/grpc   -proto notes.proto   -d '{}'   localhost:8443 notes.v1.NotesService/ListNotes
```

---

## Проверка mailer и писем

### 1) Логи mailer
```bash
docker compose logs -f mailer
```

### 2) UI MailHog (письма)
Открыть в браузере:
- `http://localhost:8025`

### 3) Триггер отправки письма
Создай заметку (или обнови описание), и mailer получит `/send-note`.

```bash
curl -k -X POST "https://localhost/notes?description=mailhog%20works"
```

Ожидаемо:
- в логах `mailer` будет `POST /send-note ... 200`
- в `http://localhost:8025` появится письмо

---

## Доказательства работы 

[Доказательство работы](image/proofs.png)

---


