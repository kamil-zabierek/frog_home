# Frog Home 🐸

Aplikacja dla domowników: tablet w kuchni + telefony. Backend FastAPI (SQLite), frontend React (Vite), całość w Dockerze.

## Start

```bash
cp .env.example .env   # ustawienia: port, strefa czasowa, HTTPS, hasło startowe admina
make up                # http://localhost:8090
```

Na telefonach i tablecie otwórz `http://<IP-komputera>:8090` (w sieci domowej). Można dodać do ekranu głównego — działa jak aplikacja.

Za zewnętrznym proxy z HTTPS ustaw w `.env` `COOKIE_SECURE=1`; nginx przekazuje backendowi schemat z nagłówka `X-Forwarded-Proto`.

## Komendy

| Komenda | Opis |
|---|---|
| `make up` / `make down` | uruchom (czeka, aż kontenery będą zdrowe) / zatrzymaj |
| `make logs` | logi |
| `make dev` | hot reload: frontend :5173, API :8000 |
| `make test` | testy i lint backendu i frontendu (`test-backend`, `test-frontend`) |
| `make backup` | spójna kopia bazy do `./backups` (można w trakcie pracy) |
| `make restore FILE=...` | przywrócenie bazy (zatrzymuje backend na czas kopiowania) |

## Logowanie i użytkownicy

Na pustej bazie powstaje konto administratora: login `admin`, hasło `admin` (inne hasło startowe: zmienna `INITIAL_ADMIN_PASSWORD`). Każdy zmienia swoją nazwę i hasło w menu 👤 (*Zmień nazwę* / *Zmień hasło*).
Administrator (⚙️ w nagłówku) zakłada i usuwa konta, ustawia hasła, nadaje rolę administratora, zarządza bazą produktów i lokalizacją pogody.

## Dane startowe

Słowniki i dane początkowe są w plikach JSON w `backend/app/data/` (nic nie jest wpisane na sztywno w kodzie Pythona):

| Plik | Zawartość |
|---|---|
| `shopping_categories.json` | kategorie zakupów: kolejność, plik ikony (`icon`), domyślna (`"default": true`) |
| `icons/*.svg` | ikony kategorii zakupów |
| `products.json` | podpowiedzi produktów wg kategorii |
| `recipe_categories.json` | kategorie przepisów z emoji (stan początkowy, dalej edytowane w aplikacji) |
| `recipes.json` | przepisy startowe |
| `chore_intervals.json` | interwały czynności (okresowe służą też do powtarzania wydarzeń w kalendarzu) |
| `calendar_people.json` | osoby kalendarza, kolory, domyślna (`"default": true`) |
| `reminder_options.json` | opcje przypomnień (ile dni przed terminem) |
| `holidays.json` | święta państwowe: stała data `MM-DD` albo przesunięcie względem Wielkanocy (`easter`), opcjonalnie od roku (`since`) |
| `name_days.json` | imieniny na każdy dzień: najpopularniejsze (`main`) i pozostałe (`other`); źródło: polska Wikipedia, moduł *Kalendarium/imieniny* (CC BY-SA) |

Przy starcie każda **pusta** tabela (konto, produkty, kategorie przepisów, przepisy) dostaje dane z JSON; tabel z danymi nie rusza. Schemat bazy tworzą migracje Alembic (`backend/app/migrations/`), uruchamiane automatycznie przy starcie. Po zmianie modeli dodaj migrację w katalogu `backend/`: `alembic revision --autogenerate -m "opis"` (test `test_migrations_match_models` pilnuje, żeby jej nie zabrakło).

## Funkcje

- **Dziś** (ekran startowy) – data i zegar, święto państwowe, imieniny, wschód i zachód słońca, pogoda na dziś, dzisiejsze wydarzenia i czynności (z odhaczaniem).
- **Pogoda** – bieżąca, 24 h, 7 dni i opady (Open-Meteo); lokalizacja ustawiana w zakładce. Tylko w przeglądarce.
- **Kalendarz** – rok / miesiąc / tydzień / lista, wydarzenia z osobą (kolor), godzinami i przypomnieniem; wydarzenia cykliczne (co tydzień … co roku, opcjonalnie do daty — edycja dotyczy całej serii); lista wydarzeń wg daty z filtrem kategorii (legenda), cykliczności i minionych; terminy czynności „w kalendarzu”.
- **Zakupy** – produkt + kategoria z ikoną, podpowiedzi z bazy produktów, odhaczanie, własna kolejność kategorii.
- **Przepisy** – zdjęcie (bez zdjęcia: emoji kategorii), składniki i kroki; kategorie dodaje się i edytuje przyciskiem *Kategorie*.
- **Czynności** – interwały okresowe, „do N. dnia miesiąca” i jednorazowe; osoba, przypomnienie, termin ręczny, cofanie wykonania.
- **Alerty i przypomnienia** – czerwona belka dla zaległych czynności, kolorowe paski przed terminem.
- **Aplikacja na Androida** (`make apk`, patrz niżej) – powiadomienia systemowe o terminach.

Zmiany pojawiają się od razu na wszystkich otwartych urządzeniach. Strefa czasowa: `Europe/Warsaw`.

## Aplikacja na Androida

Aplikacja (Capacitor) to okno na serwer Frog Home plus powiadomienia systemowe o terminach. Budowana w Dockerze — lokalnie nic nie trzeba instalować:

1. `cp mobile/.env.example mobile/.env` i wpisz adres serwera (`FROG_SERVER_URL`).
2. `make apk` → `mobile/dist/frog-home.apk`.

Przy pierwszym buildzie powstaje klucz podpisu w `mobile/signing/` (poza repozytorium). **Zrób jego kopię** — tylko APK podpisane tym samym kluczem instalują się jako aktualizacja. Gdy serwer jest nieosiągalny, aplikacja pokazuje ekran offline i sama ponawia połączenie.

Wersje wtyczek `@capacitor/*` w `frontend/package.json` i `mobile/package.json` muszą być identyczne (część JS jest ładowana z serwera, natywna siedzi w APK) — `make apk` to sprawdza.
