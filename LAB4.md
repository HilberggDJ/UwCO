# Lab 4 — HTTP API i stan w DynamoDB

## Cel
Wdrożenie HTTP API oraz funkcji Lambda w ekosystemie AWS (lub lokalnym emulatorze LocalStack), które obsługują żądania `POST /requests` (walidacja, zapis szkicu w stanie `DRAFT` w DynamoDB) oraz `GET /requests/{id}` (odczyt stanu i wersji API). Zapewnienie poprawności dla ponowień (idempotencja, konflikt przy zmianie danych) oraz logowania w CloudWatch Logs.

## Zadanie
1. **Infrastruktura:** Utworzono tabelę DynamoDB z kluczem partycji `requestId` (String). Skonfigurowano HTTP API w API Gateway oraz funkcję Lambda z odpowiednią rolą wykonawczą.
2. **Endpoint `POST /requests`:**
   - Walidacja formatu JSON oraz wymaganych pól (`requestId`, `caseId`, `group`, `scenario`, `sku`/`amountMinor`). W razie błędu zwracany jest kod `400 Bad Request`.
   - Zapis nowego zlecenia w DynamoDB ze stanem `DRAFT` i wersją `apiVersion: "1.0"` przy użyciu zapisu warunkowego (`attribute_not_exists(requestId)`). Zwracany kod: `201 Created`.
   - Obsługa ponowień: ten sam ID z tym samym zestawem danych zwraca `200 OK`. Ten sam ID ze zmienionymi danymi zwraca `409 Conflict`.
3. **Endpoint `GET /requests/{id}`:**
   - Odczyt rekordu po identyfikatorze z DynamoDB (z włączoną silną spójnością odczytu `ConsistentRead=True`).
   - Zwrócenie danych zlecenia wraz ze statusem i wersją (`200 OK`) lub `404 Not Found`, jeśli rekord nie istnieje.
4. **Logowanie:** Funkcja rejestruje w CloudWatch Logs identyfikator żądania oraz wynik operacji (utworzenie, odczyt, konflikt, błąd walidacji).

## Struktura plików
- `lambda/lambda_function.py` — kod funkcji Lambda obsługującej `POST /requests` i `GET /requests/{id}` z integracją z DynamoDB.
- `policy-lab4.json` — polityka IAM dla roli wykonawczej Lambda (DynamoDB oraz CloudWatch Logs).
- `dowody/04-api-dynamodb.md` — sprawozdanie i dowody z testów HTTP (curl) oraz wycinki logów.

## Oddanie
Link do commita w repozytorium GitHub `https://github.com/HilberggDJ/UwCO` zawierający komplet skryptów, konfiguracji oraz raport z dowodami.
