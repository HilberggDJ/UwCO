# Lab 3 — IAM i prywatne dane w S3

## Cel
Umieść próbkę wybranego projektu w prywatnym Amazon S3 (lub lokalnym emulatorze LocalStack). Sprawdź, że przydzielona rola może pobrać właściwy plik, a próba odczytu znanego obiektu spoza jej zakresu kończy się odmową `AccessDenied`. Tę samą próbkę wykorzystasz w kolejnych laboratoriach przy przetwarzaniu zleceń.

## Zadanie
1. **Wybierz wariant i prefiks:** Wybrano **Wariant zamówień**. Region: `us-east-1`, prefiks własny: `student-17/`.
2. **Próbka CSV:** Przygotowano plik `zlecenia.csv` z nagłówkiem i 12 rekordami. Umieszczono go w prywatnym S3 pod prefiksem `student-17/input/zlecenia.csv`. Ustawienie Block Public Access pozostaje włączone.
3. **Obiekt kontrolny:** Przygotowano plik testowy `control.txt` pod osobnym prefiksem `/control/control.txt` poza zakresem odczytu uprawnionej roli.
4. **Polityka IAM:** Skonfigurowano rolę z dostępem do S3 ograniczonym wyłącznie do prefiksu `student-17/*`.
5. **Weryfikacja:** 
   - Pobranie pliku `zlecenia.csv` przy użyciu skonfigurowanej roli kończy się sukcesem (zawiera nagłówek i 12 rekordów).
   - Próba pobrania obiektu kontrolnego `control.txt` kończy się błędem `AccessDenied`.

## Struktura plików
- `zlecenia.csv` — próbka wejściowa zamówień (12 rekordów).
- `policy.json` — polityka IAM dla roli IAM ograniczająca dostęp do prefiksu.
- `dowody/03-iam-s3.md` — raport z przebiegu laboratoriów i dowody z konsoli / AWS CLI.

## Oddanie
Link do commita w repozytorium GitHub `https://github.com/HilberggDJ/UwCO` zawierający komplet plików i raport z dowodami.
