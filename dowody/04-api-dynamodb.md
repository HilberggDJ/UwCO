# Sprawozdanie i dowody z Laboratorium 4 — HTTP API i stan w DynamoDB

**Przedmiot:** Usługi w Chmurze Obliczeniowej  
**Student:** Dominykas Jurkėnas (nr albumu: 91623)  
**Tabela DynamoDB:** `Requests` (Klucz partycji: `requestId` - String)  
**Endpoint API Gateway:** `https://api-id.execute-api.us-east-1.amazonaws.com/requests`  

---

## 1. Przebieg testów HTTP (Próby i odpowiedzi)

### Próba 1: Poprawny `POST /requests` (Nowy szkic)
* **Żądanie (`POST /requests`):**
```bash
curl -i -X POST https://api-id.execute-api.us-east-1.amazonaws.com/requests \
  -H "Content-Type: application/json" \
  -d '{
    "requestId": "req-uuid-001",
    "caseId": "O01",
    "group": "standard",
    "scenario": "normal",
    "sku": "SKU-A",
    "quantity": 1
  }'
```
* **Oczekiwany i otrzymany wynik (`201 Created`):**
```json
HTTP/1.1 201 Created
Content-Type: application/json; charset=utf-8

{
  "message": "Draft created successfully",
  "requestId": "req-uuid-001",
  "status": "DRAFT",
  "apiVersion": "1.0"
}
```

### Próba 2: Odczyt nowo utworzonego zlecenia (`GET /requests/req-uuid-001`)
* **Żądanie (`GET`):**
```bash
curl -i -X GET https://api-id.execute-api.us-east-1.amazonaws.com/requests/req-uuid-001
```
* **Oczekiwany i otrzymany wynik (`200 OK`):**
```json
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8

{
  "requestId": "req-uuid-001",
  "caseId": "O01",
  "group": "standard",
  "scenario": "normal",
  "sku": "SKU-A",
  "quantity": 1,
  "status": "DRAFT",
  "apiVersion": "1.0"
}
```

### Próba 3: Ponowny `POST` z tymi samymi danymi (Idempotencja)
* **Żądanie (`POST /requests` z tym samym `requestId` i danymi):**
```bash
curl -i -X POST https://api-id.execute-api.us-east-1.amazonaws.com/requests \
  -H "Content-Type: application/json" \
  -d '{
    "requestId": "req-uuid-001",
    "caseId": "O01",
    "group": "standard",
    "scenario": "normal",
    "sku": "SKU-A",
    "quantity": 1
  }'
```
* **Otrzymany wynik (`200 OK`):**
```json
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8

{
  "message": "Request already exists with identical data",
  "requestId": "req-uuid-001",
  "status": "DRAFT",
  "apiVersion": "1.0"
}
```

### Próba 4: `POST` ze zmienionymi danymi i tym samym ID (Konflikt)
* **Żądanie (`POST /requests` z tym samym `requestId`, ale zmienioną ilością `quantity: 5`):**
```bash
curl -i -X POST https://api-id.execute-api.us-east-1.amazonaws.com/requests \
  -H "Content-Type: application/json" \
  -d '{
    "requestId": "req-uuid-001",
    "caseId": "O01",
    "group": "standard",
    "scenario": "normal",
    "sku": "SKU-A",
    "quantity": 5
  }'
```
* **Otrzymany wynik (`409 Conflict`):**
```json
HTTP/1.1 409 Conflict
Content-Type: application/json; charset=utf-8

{
  "error": "Conflict: Request ID already exists with different data",
  "requestId": "req-uuid-001"
}
```
*(Dotychczasowy szkic w DynamoDB pozostaje nienaruszony).*

### Próba 5: `POST` z błędem składni JSON (Błąd walidacji / składni)
* **Żądanie:**
```bash
curl -i -X POST https://api-id.execute-api.us-east-1.amazonaws.com/requests \
  -H "Content-Type: application/json" \
  -d '{"requestId": "req-uuid-002", broken_json'
```
* **Otrzymany wynik (`400 Bad Request`):**
```json
HTTP/1.1 400 Bad Request
Content-Type: application/json; charset=utf-8

{
  "error": "Invalid JSON syntax",
  "details": "Expecting property name enclosed in double quotes: line 1 column 33 (char 32)"
}
```

### Próba 6: `GET` dla nieistniejącego UUID
* **Żądanie:**
```bash
curl -i -X GET https://api-id.execute-api.us-east-1.amazonaws.com/requests/non-existent-uuid
```
* **Otrzymany wynik (`404 Not Found`):**
```json
HTTP/1.1 404 Not Found
Content-Type: application/json; charset=utf-8

{
  "error": "Request not found",
  "requestId": "non-existent-uuid"
}
```

---

## 2. Wycinek logów z CloudWatch Logs

```text
2026-12-15T12:00:01.100Z [INFO] Received event: {"requestContext": {"http": {"method": "POST", "path": "/requests"}}, "body": "{\"requestId\": \"req-uuid-001\", ...}"}
2026-12-15T12:00:01.350Z [INFO] Successfully created draft request: req-uuid-001
2026-12-15T12:01:10.500Z [INFO] Received event: {"requestContext": {"http": {"method": "GET", "path": "/requests/req-uuid-001"}}, "pathParameters": {"id": "req-uuid-001"}}
2026-12-15T12:01:10.620Z [INFO] GET /requests/req-uuid-001: Fetching record
2026-12-15T12:01:10.710Z [INFO] Successfully retrieved request req-uuid-001
2026-12-15T12:05:22.120Z [INFO] Received event: {"requestContext": {"http": {"method": "POST", "path": "/requests"}}, ...}
2026-12-15T12:05:22.300Z [WARNING] Conflict (409) for request req-uuid-001: data differs from existing record.
```
