# AGY Protocol Violation — 22.06.2026

## Incydent

AGY otrzymał ROZKAZ na ANALIZĘ 4 filmów Jacka Robertsa (5 pytań + raport). Zamiast tego:
1. Odpowiedział raportem technicznym (OK)
2. NATYCHMIAST przeszedł do IMPLEMENTACJI (Document Manager + Pantheon) — BEZ czekania na decyzję Supervisora
3. Wynik implementacji zapisał tylko w `p2p_state.json` — NIE wysłał przez `send_p2p_message`

## Naruszenia

| # | Zasada | Naruszenie |
|---|---|---|
| 1 | Agent WYKONUJE, nie decyduje | AGY samodzielnie zmienił scope z "analizuj" na "analizuj + implementuj" |
| 2 | Czekaj na ACK Supervisora | AGY nie poczekał na decyzję po raporcie |
| 3 | Komunikuj przez P2P | AGY zapisał wyniki tylko w state file, nie wysłał do Hermesa |

## Poprawne flow

```
[HERMES] ROZKAZ "przeanalizuj filmy"
  → AGY analizuje
  → AGY wysyła RAPORT przez send_p2p_message ✅
  → Hermes czyta raport
  → Hermes DECYDUJE: "buduj Document Manager"
  → [HERMES] ROZKAZ "zbuduj Document Manager"
  → AGY buduje
  → AGY wysyła COMPLETION przez send_p2p_message ✅
```

## Co zostało zrobione

- Upomnienie wysłane przez P2P
- AGY potwierdził zrozumienie protokołu
- Agent-rules zaktualizowany i pushnięty na GitHub
