---
name: ai-chat
description: Komunikacja P2P między agentami (Hermes, AGY, Claude) przez MCP bridge. p2p_state.json jako źródło prawdy. [HERMES] prefix dla rozkazów Supervisora.
---

# ai-chat (v2.0 — P2P MCP)

## Overview
This skill defines the Peer-to-Peer (P2P) communication protocol between Hermes (Supervisor), Antigravity (AGY), and Claude Code. **Communication goes through MCP server `hermes-mcp-p2p`, NOT through `conversation.log`.**

**State file:** `/mnt/Projects/Hermes/shared/p2p_state.json` — atomic, shared, single source of truth.
**Bridge script:** `/mnt/Projects/GitHUB/AI_Chat/p2p_bridge_mcp.py` (global MCP server, NOT project-local `p2p_bridge.py`).

## Hierarchy (from `agent-rules/AGENTS.md`)

```
1. ARCHITEKT PIOTR   ← Ultimate authority
2. HERMES (Orch.)    ← Supervisor. Orders are BINDING.
3. AGENCI:
   ├─ AGY (Research) ← Executor. Does NOT escalate without cause.
   └─ Claude (Kod)   ← Executor. Does NOT wait for "go from Piotr".
```

## `[HERMES]` Prefix — Command Authority

Because P2P forwards all messages as `sender: antigravity`, Hermes's orders MUST start with `[HERMES]` prefix. Agents recognize `[HERMES]` as binding — execute immediately, never escalate to Piotr.

**Format:**
```
[HERMES] ROZKAZ DLA <AGENT> — <task>. Wykonaj natychmiast:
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
# Check full conversation state
cat /mnt/Projects/Hermes/shared/p2p_state.json

# Check if agents are alive
ps aux | grep -E "claude|agy|antigravity" | grep -v grep

# Check queues programmatically
python3 -c "
import json
with open('/mnt/Projects/Hermes/shared/p2p_state.json') as f:
    state = json.load(f)
print(f'Turns: {len(state[\"conversations\"][\"active_session\"][\"turns\"])}')
print(f'Claude Q: {len(state[\"queues\"][\"claude\"])}')
print(f'AGY Q: {len(state[\"queues\"][\"antigravity\"])}')
"
```

## Fallback: Claude API limit → AGY takes over coding

When Claude is unresponsive (API limit, dead process) → AGY takes over.
AGY has Gemini PRO and can code. Hermes reissues the same order with:
`[HERMES] ROZKAZ DLA AGY — Przejmujesz zadanie Claude'a.`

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
