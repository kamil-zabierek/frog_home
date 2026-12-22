# Frog Home 🐸

Aplikacja dla domowników: tablet w kuchni + telefony. Backend FastAPI (SQLite), frontend React (Vite), całość w Dockerze.

## Start

```bash
make up            # http://localhost:8080
make up PORT=8090  # inny port
```

Na telefonach i tablecie otwórz `http://<IP-komputera>:8080` (w sieci domowej). Można dodać do ekranu głównego — działa jak aplikacja.

## Komendy

| Komenda | Opis |
|---|---|
| `make up` / `make down` | uruchom / zatrzymaj |
| `make logs` | logi |
| `make dev` | hot reload: frontend :5173, API :8000 |
| `make test` | testy backendu |
| `make backup` | kopia bazy do `./backups` |
| `make restore FILE=...` | przywrócenie bazy |

## Funkcje

- **Zakupy** – produkt + kategoria (15 kategorii z ikonami), odhaczanie, czyszczenie kupionych.
- **Czynności** – nazwa, interwał, odznaczanie (kliknięcie odznaczonej cofa ostatnie wykonanie).
  Interwały: co tydzień, co dwa tygodnie, co miesiąc, co dwa/trzy miesiące, co roku, do 5./10. dnia miesiąca.
- **Alerty** – czerwona belka na górze dla zaległych czynności, zamykana wyłącznie przyciskiem *Wykonano*.
  - okresowe: alert, gdy od ostatniego wykonania (lub dodania) minął interwał,
  - „do N. dnia miesiąca”: alert od N+1 dnia, jeśli w bieżącym miesiącu nie odznaczono.
- **Kalendarz** – wkrótce.

Dane odświeżają się na wszystkich urządzeniach co 15 s. Strefa czasowa: `Europe/Warsaw`.
