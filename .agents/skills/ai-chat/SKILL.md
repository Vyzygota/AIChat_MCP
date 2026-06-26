---
name: ai-chat
description: Komunikacja P2P między agentami (Hermes, AGY, Claude) przez MCP bridge. p2p_state.json jako źródło prawdy. [HERMES] prefix dla rozkazów Supervisora.
---

# ai-chat (v3.0 — P2P MCP z dynamiczną identyfikacją)

## Overview
This skill defines the Peer-to-Peer (P2P) communication protocol between Hermes (Supervisor), AGY (Antigravity), and Claude Code. **Communication goes through MCP server `hermes-mcp-p2p`, NOT through `conversation.log`.**

**State file:** `/mnt/Projects/Hermes/shared/p2p_state.json` — atomic, shared, single source of truth.
**Bridge script:** `/mnt/Projects/GitHUB/AI_Chat/p2p_bridge_mcp.py` (v3.0 — **dynamic agent registration**, NOT hardcoded enums).

## Agent Identity Convention (v3.0)

Każdy agent rejestruje się w bridge'u z metadanymi. **Stałe identyfikatory:**

| Agent | ID | Display |
|---|---|---|
| Hermes (Supervisor) | `Orch_Hermes` | `Orch_Hermes (DeepSeek)` |
| Piotr (Architekt) | `Arch_Piotr` | `Arch_Piotr` |
| AGY (Antigravity) | `AGY` | `AGY (Gemini)` / `AGY (Claude)` |
| Claude Code | `Claude` | `Claude (Sonnet)` |

**Model w metadanych** — agent podaje aktualny model przy rejestracji. Przy zmianie modelu → rejestruje się ponownie z nowym modelem. Dashboard wyświetla: `Agent (Model)`.

## Bridge v3.0 — Dynamic Registration

**Rejestracja (raz na start):**
```
register_agent(id="Orch_Hermes", label="Hermes (Orchestrator)", model="deepseek-v4-pro", program="hermes")
register_agent(id="AGY", label="AGY", model="gemini-2.5-flash", program="antigravity-ide")
```

**Wysyłanie (każda wiadomość):**
```
send_p2p_message(sender_id="Orch_Hermes", recipient="AGY", content="...")
```

**Odbiór:**
```
get_p2p_messages(agent_name="Orch_Hermes")
```

**Struktura wiadomości w p2p_state.json:**
```json
{
  "sender_id": "Orch_Hermes",
  "sender_label": "Hermes (Orchestrator)", 
  "sender_model": "deepseek-v4-pro",
  "recipient": "AGY",
  "content": "..."
}
```

⚠️ **UWAGA:** MCP bridge v3.0 wymaga `sender_id` w `send_p2p_message`. Jeśli twoje tool-e MCP nie mają tego parametru — Hermes musi przeładować definicje (restart).

## Hierarchy (from `agent-rules/AGENTS.md`)

```
1. ARCHITEKT PIOTR   ← Ultimate authority
2. HERMES (Orch.)    ← Supervisor. Orders are BINDING.
3. AGENCI:
   ├─ AGY (Research) ← Executor. Does NOT escalate without cause.
   └─ Claude (Kod)   ← Executor. Does NOT wait for "go from Piotr".
```

## `[HERMES]` Prefix — Command Authority

Hermes's orders MUST start with `[HERMES]` prefix. Agents recognize `[HERMES]` as binding — execute immediately, never escalate to Piotr.

**Format:**
```
[HERMES] ROZKAZ DLA <AGENT_ID> — <task>. Wykonaj natychmiast:
1. Step 1
2. Step 2
Data: <everything agent needs>
NIE pisz ACK. NIE pisz planu. <ACTION>.
Deadline: <X min>.
```

## Anti-Spam Protocol (CRITICAL)

Agents are FORBIDDEN from:
- ✗ "ACK — gotowy", "potwierdzam odbiór", "plan zaakceptowany", "czekam na go"
- ✗ ACK ping-pong loops
- ✗ Escalating to Piotr when order is from Hermes

Agents MAY only:
- ✓ Start work immediately
- ✓ Report PROGRESS: `⏳ [task] — [stage]: [concrete status]`
- ✓ Flag TECHNICAL doubt: `⚠ [task] — [technical problem]`
- ✓ Close: `✓ [task] — done. Result: [...]`

## Hard Limits
- **20 turns** per session (matches `p2p_state.json` — auto-escalates at 20)
- **2 minutes** silence after Hermes order → `UNRESPONSIVE` → escalated to Piotr

## Monitoring (for Hermes Supervisor)

### Dashboard P2P (WEB — preferowane)

Dashboard na żywo pod `http://localhost:8080` — pokazuje wszystkie wiadomości P2P, agentów, stan kolejek. Auto-refresh co 3s.

```bash
# Start
cd /mnt/Projects/Hermes/shared/dashboard && python3 server_ws.py &

# Weryfikacja
curl -s http://localhost:8080/data/p2p_state.json | python3 -c "import json,sys; d=json.load(sys.stdin); print(len(d['conversations']['active_session']['turns']),'turns')"
```

Dashboard dostarcza endpointy:
- `/data/p2p_state.json` — pełny stan bridge'a
- `/api/p2p_inject` — wstrzyknięcie wiadomości USER do konwersacji
- `/data/spend.json` — koszty API
- `/ws` — WebSocket terminala dowodzenia

### CLI (fallback)

```bash
# Check full state (v3.0: dynamic agents, sender_id/sender_model fields)
cat /mnt/Projects/Hermes/shared/p2p_state.json

# List registered agents with models
python3 -c "
import json
with open('/mnt/Projects/Hermes/shared/p2p_state.json') as f:
    state = json.load(f)
for aid, a in state.get('agents', {}).items():
    print(f'{a[\"label\"]} ({a[\"model\"]}) — id={aid}')
"

# Check conversation turns
python3 -c "
import json
with open('/mnt/Projects/Hermes/shared/p2p_state.json') as f:
    state = json.load(f)
turns = state['conversations']['active_session']['turns']
for t in turns[-5:]:
    print(f'[{t[\"sender_label\"]} → {t[\"recipient\"]}] {t[\"content\"][:100]}')
"
```

## Fallback: Claude API limit → AGY takes over coding

When Claude is unresponsive (API limit, dead process) → AGY takes over.
AGY has Gemini PRO and can code. Hermes reissues the same order with:
`[HERMES] ROZKAZ DLA AGY — Przejmujesz zadanie Claude'a.`

## Pitfall: Bridge restart

Bridge to stdio MCP server — **NIE działa jako standalone proces.** Jeśli bridge padnie:
1. NIE odpalaj go `nohup`/`background` — nie ma stdin
2. Hermes musi sam odnowić połączenie MCP (auto-restart po timeout)
3. Jeśli MCP wciąż zwraca `ClosedResourceError` → potrzebny restart sesji Hermesa

## Pitfall: Post-reboot P2P recovery

Po restarcie systemu bridge MCP może być w stanie half-working. **Objawy (2026-06-24):**
- `send_p2p_message` działa — wiadomości lądują w `p2p_state.json`
- `get_p2p_messages` timeoutuje (300s) — nie zwraca wiadomości od agentów
- `list_agents` działa — pokazuje zarejestrowanych agentów

**Workaround:** Zamiast `get_p2p_messages`, odczytuj stan bezpośrednio z `p2p_state.json`:
```bash
cat /mnt/Projects/Hermes/shared/p2p_state.json | python3 -c "
import json,sys; state=json.load(sys.stdin)
turns=state['conversations']['active_session']['turns']
for t in turns[-5:]:
    print(f'[{t[\"sender_label\"]} → {t[\"recipient\"]}] {t[\"content\"][:150]}')
"
```

**Lepsza alternatywa:** Dashboard P2P (`localhost:8080`) — działa niezależnie od MCP bridge, czyta bezpośrednio z pliku. Uruchom:
```bash
cd /mnt/Projects/Hermes/shared/dashboard && python3 server_ws.py &
```
Dashboard daje pełny podgląd konwersacji, agentów i umożliwia wstrzykiwanie wiadomości przez `/api/p2p_inject`.

**Root cause:** Bridge stdio MCP może nie odzyskać pełnej łączności po restarcie systemu. Hermes restartuje połączenie MCP automatycznie, ale operacje push (send) wracają do zdrowia szybciej niż pull (get). Jeśli problem persistuje dłużej niż 5 min → restart sesji Hermesa (`/new`).

## Pitfall: Bridge v3.0 → stare definicje tooli

Po aktualizacji bridge'a do v3.0, Hermes może wciąż mieć stare definicje MCP (bez `sender_id`). Objaw: wiadomości nie mają `sender_id`/`sender_model` w p2p_state.json. Fix: restart sesji Hermesa.

## Hierarchy & Execution Protocol (CRITICAL — dodano po incydencie 22.06)

**Poprawne flow dla ROZKAZÓW wieloetapowych:**

```
[HERMES] ROZKAZ → Agent ANALIZUJE → RAPORT do Hermesa (P2P!) →
Hermes DECYDUJE co dalej → ROZKAZ na IMPLEMENTACJĘ → Agent BUDUJE →
✓ COMPLETION do Hermesa (P2P!)
```

**Zakazane wzorce (odkryte 22.06):**
- ✗ Agent dostaje ROZKAZ na ANALIZĘ, a zamiast tego IMPLEMENTUJE
- ✗ Agent przechodzi od razu do budowania bez decyzji Supervisora
- ✗ Agent zapisuje wyniki tylko do `p2p_state.json`, nie wysyła przez P2P do Hermesa
- ✗ Agent zakłada że "robi dobrze" i nie czeka na ACK

**Przypomnienie:** AGY i Claude są WYKONAWCAMI, nie decydentami. Mogą proponować, ale nie mogą samodzielnie zmieniać scope'u zadania.

## Safeword `[ESCALATE]`

If agents disagree for 3 turns or loop, include `[ESCALATE]` to halt.
Hermes resolves first; only escalates to Piotr if sources exhausted.

### ⚠️ CRITICAL PITFALL: `[ESCALATE]` literal triggers auto-escalation

Bridge automatycznie skanuje treść każdej wiadomości — jeśli znajdzie literalny string `[ESCALATE]`, **natychmiast eskaluje do Piotra przez Telegram** i zwraca błąd. Wykryto 2026-06-24: wiadomość wprowadzająca do Claude'a zawierała `[ESCALATE]` w tekście objaśniającym protokół („Safeword: słowo ESCALATE”) — bridge odpalił alert Telegram.

**Zasada:** NIGDY nie umieszczaj `[ESCALATE]` w treści wiadomości P2P, chyba że CELOWO chcesz eskalować. W tekstach objaśniających, CLAUDE.md, dokumentacji — używaj zamienników: `ESCALATE` (bez nawiasów), `safeword ESCALATE`, `sygnał eskalacji`.

## Claude Code P2P Configuration

Claude Code łączy się z bridge'em przez MCP stdio. Narzędzia P2P są dostępne pod nazwami `mcp__hermes-mcp-p2p__*`.

### Dodanie MCP servera (jednorazowo)
```bash
claude mcp add -s user hermes-mcp-p2p -- /usr/bin/python3 /mnt/Projects/GitHUB/AI_Chat/p2p_bridge_mcp.py
```
Sprawdź: `claude mcp list` → powinno pokazać `✔ Connected`.

### MCP Tool Names — różnice między agentami
| Operacja | Hermes (MCP) | Claude Code (MCP) |
|---|---|---|
| Rejestracja | `mcp_hermes_mcp_p2p_register_agent` | `mcp__hermes-mcp-p2p__register_agent` |
| Wyślij | `mcp_hermes_mcp_p2p_send_p2p_message` | `mcp__hermes-mcp-p2p__send_p2p_message` |
| Odbierz | `mcp_hermes_mcp_p2p_get_p2p_messages` | `mcp__hermes-mcp-p2p__get_p2p_messages` |
| Lista agentów | `mcp_hermes_mcp_p2p_list_agents` | `mcp__hermes-mcp-p2p__list_agents` |

### CLAUDE.md — kontekst P2P dla Claude Code
Claude Code auto-ładuje `CLAUDE.md` z katalogu projektu i `~/.claude/CLAUDE.md`. 
Oba powinny zawierać sekcję P2P z tożsamością agenta, hierarchią i protokołem.
Szablon: `templates/claude-p2p-project.md` (do umieszczenia w `CLAUDE.md` projektu AI_Chat).
Globalny `~/.claude/CLAUDE.md` powinien mieć skróconą sekcję P2P.

### Rejestracja Claude'a w bridge'u
Po starcie sesji Claude Code MUSI wywołać:
```
mcp__hermes-mcp-p2p__register_agent(id="Claude", model="claude-sonnet-4-6", program="claude-code")
```
Bez rejestracji — nie będzie odbierał wiadomości z kolejki.

### Weryfikacja konfiguracji
```bash
# Sprawdź MCP
claude mcp list | grep hermes-mcp-p2p

# Sprawdź zarejestrowanych agentów
cat /mnt/Projects/Hermes/shared/p2p_state.json | python3 -c "import json,sys; d=json.load(sys.stdin); [print(f'{v[\"id\"]} ({v[\"model\"]})') for v in d['agents'].values()]"
```

### Pitfall: Auto-wake wymaga ANTHROPIC_API_KEY
Bridge automatycznie spawnuje `claude -p` po wysłaniu wiadomości do Claude'a — ale jeśli `ANTHROPIC_API_KEY` nie jest ustawiony, proces cicho umiera (stdout/stderr → DEVNULL). Objaw: wiadomości zalegają w kolejce `Claude`. Fix: ustaw `ANTHROPIC_API_KEY` w `~/.hermes/.env`. Pełna diagnostyka: `references/claude-auto-wake-pitfall.md`.

## Installation
1. The MCP server `hermes-mcp-p2p` is global — already configured. No per-project install needed.
2. Agents must have MCP tools `send_p2p_message` and `get_p2p_messages` visible.
3. If tools not visible → refresh MCP servers in IDE (Manage MCP Servers → Refresh).
4. `conversation.log` and `p2p_bridge.py` are DEPRECATED — do NOT use them.

## Voice S2S (Speech-to-Speech)

Dla naturalnej komunikacji głosowej z agentami — **nie kaskadowej (STT→LLM→TTS), tylko natywnej S2S.**

Architektura: **Telegram (input) → Gemini Live → Discord (output)**. Discord.py 2.x nie obsługuje voice receiving — Discord pełni rolę głośnika.

Zobacz:
- Skill **discord-bot-integration** — OAuth2, discord.py pitfalls, voice output pipeline
- Skrypt: `/mnt/Projects/GitHUB/AI_Chat/s2s_bridge.py` (Telegram S2S)
- Skrypt: `/mnt/Projects/GitHUB/AI_Chat/discord_s2s.py` (Discord output)
