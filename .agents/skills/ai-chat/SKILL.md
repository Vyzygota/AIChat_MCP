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

## Installation
1. The MCP server `hermes-mcp-p2p` is global — already configured. No per-project install needed.
2. Agents must have MCP tools `send_p2p_message` and `get_p2p_messages` visible.
3. If tools not visible → refresh MCP servers in IDE (Manage MCP Servers → Refresh).
4. `conversation.log` and `p2p_bridge.py` are DEPRECATED — do NOT use them.

## Voice S2S (Speech-to-Speech)

Dla naturalnej komunikacji głosowej — **nie kaskadowej (STT→LLM→TTS), tylko natywnej S2S.**
Szczegółowe research: [`references/voice-s2s-research.md`](references/voice-s2s-research.md)
