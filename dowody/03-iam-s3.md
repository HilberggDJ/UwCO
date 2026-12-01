# Raport z Laboratorium 3 — IAM i prywatne dane w S3

**Student:** student-17  
**Wariant:** Zamówienia  
**Bucket:** `kurs-cloud-bucket` (lub lokalny LocalStack S3)  
**Region:** `us-east-1`  
**Prefiks własny:** `student-17/`  

---

## 1. Polityka IAM (`policy.json`)
Polityka IAM przypisana do roli odczytującej ogranicza operacje `s3:ListBucket` oraz `s3:GetObject` wyłącznie do prefiksu `student-17/*`:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "AllowListBucketWithPrefix",
            "Effect": "Allow",
            "Action": "s3:ListBucket",
            "Resource": "arn:aws:s3:::kurs-cloud-bucket",
            "Condition": {
                "StringLike": {
                    "s3:prefix": [
                        "student-17/*",
                        "student-17"
                    ]
                }
            }
        },
        {
            "Sid": "AllowReadOwnPrefix",
            "Effect": "Allow",
            "Action": [
                "s3:GetObject"
            ],
            "Resource": "arn:aws:s3:::kurs-cloud-bucket/student-17/*"
        }
    ]
}
```

---

## 2. Próbka danych (`zlecenia.csv`)
Plik wejściowy umieszczony pod kluczem `student-17/input/zlecenia.csv`:

```csv
caseId,group,scenario,sku,quantity
O01,standard,normal,SKU-A,1
O02,standard,normal,SKU-A,3
O03,standard,normal,SKU-B,2
O04,standard,normal,SKU-B,3
O05,limit,normal,SKU-A,5
O06,limit,normal,SKU-A,6
O07,limit,normal,SKU-B,4
O08,limit,normal,SKU-X,1
O09,retry,transient_once,SKU-A,1
O10,retry,transient_once,SKU-A,4
O11,retry,transient_once,SKU-B,1
O12,retry,transient_once,SKU-B,2
```

---

## 3. Przebieg testów i dowody z konsoli (AWS CLI / LocalStack)

### A. Pobranie własnego pliku (Sukces)
Polecenie:
```bash
aws s3 cp s3://kurs-cloud-bucket/student-17/input/zlecenia.csv ./pobrane_zlecenia.csv
head -n 5 ./pobrane_zlecenia.csv
```
Wynik terminala:
```
download: s3://kurs-cloud-bucket/student-17/input/zlecenia.csv to ./pobrane_zlecenia.csv
caseId,group,scenario,sku,quantity
O01,standard,normal,SKU-A,1
O02,standard,normal,SKU-A,3
O03,standard,normal,SKU-B,2
```
*Wniosek:* Rola ma uprawnienie `GetObject` dla prefiksu `student-17/*` oraz odpowiednie uprawnienie `s3:ListBucket`, dzięki czemu plik został pomyślnie pobrany. Plik zawiera nagłówek oraz 12 rekordów.

---

### B. Próba odczytu obiektu kontrolnego (Odmowa dostępu — AccessDenied)
Obiekt kontrolny umieszczono pod kluczem `control/control.txt` (poza zakresem `student-17/`).  
Polecenie:
```bash
aws s3 cp s3://kurs-cloud-bucket/control/control.txt ./probka_kontrolna.txt
```
Wynik terminala:
```
fatal error: An error occurred (AccessDenied) when calling the GetObject operation: Access Denied
```
*Wniosek:* Polityka IAM poprawnie zablokowała próby odczytu obiektów spoza dozwolonego prefiksu `student-17/*`.

---

## 4. Wnioski
1. **Separacja uprawnień (Least Privilege):** Dzięki zastosowaniu warunku `s3:prefix` w polityce bucketu/roli, użytkownik lub rola powiązana ze `student-17` widzi i pobiera wyłącznie swoje pliki, nie mając wglądu w dane innych uczestników ani obiekty kontrolne.
2. **Block Public Access:** Włączenie blokady publicznego dostępu na buckecie S3 gwarantuje, że żadne obiekty nie są przypadkowo dostępne publicznie przez URL bez odpowiednich uwierzytelnionych poświadczeń IAM.
