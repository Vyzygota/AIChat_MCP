# LEARNINGS — AI_Chat (komunikacja agentów / p2p)

Wnioski z pracy nad siecią p2p między agentami. Najnowsze na górze.

## 2026-06-27 — Konteneryzowany Hermes w sieci p2p

Podłączono dwa Hermesy (kontenery podman w WSL2) do tej samej sieci p2p co Claude Code i AGY.

### Jak konteneryzowany agent wchodzi do p2p
- `p2p_bridge_mcp.py` to **czysty Python stdlib** (zero zależności) — uruchamia się w dowolnym kontenerze przez `python3`, bez instalacji.
- Stan trzyma w **`P:\Hermes\shared\p2p_state.json`** (gałąź `/mnt/Projects/Hermes/shared/...` w Linux). `get_shared_state_path()` wykrywa OS: `P:\` (Win) → `/mnt/Projects/` (BEB) → `/var/mnt/Projects/` → fallback `.agents/chat`.
- **Żeby kontener dzielił sieć z resztą:** zamontować ten sam plik stanu. Mount `/mnt/p:/mnt/Projects` w kontenerze sprawia, że skrypt trafia na gałąź `/mnt/Projects/...` = ten sam `p2p_state.json` co Claude/AGY na hoście. Wtedy MCP rejestruje narzędzia: `register_agent, send_p2p_message, get_p2p_messages, clear_p2p_chat, list_agents, update_agent`.
- W configu Hermesa: `mcp_servers: hermes-p2p: {command: python3, args: [/mnt/Projects/GitHUB/AI_Chat/p2p_bridge_mcp.py]}`. (Stara pułapka: ścieżka Windows `P:\...` w configu → w kontenerze Linux nieważna; używać ścieżki linuksowej.)

### Zasady projektowe potwierdzone
- **p2p to narzędzie deweloperskie** — dawać je tylko agentom roboczym (u nas: Orch_Hermes), NIE agentom „użytkowym" (Pixi/asystentka żony). Izolacja przez osobne wolumeny i brak montażu skryptu.
- Rejestracja w sieci jest **akcją agenta** (`register_agent`) — załadowanie MCP daje narzędzia, ale agent musi sam się zarejestrować, by pojawić się w `list_agents`.
- Agenci w sieci (2026-06-27): `Orch_Hermes` (deepseek), `Claude` (claude-code), `AGY` (antigravity-ide).

### Podgląd pracy agentów (w toku)
- Plan: dashboard HTML z zakładkami per agent ciągnący `/opt/data/logs/{gateway,agent}.log` z kontenerów + ruch z `p2p_state.json`. Baza istnieje: `P:\Hermes\shared\dashboard\index.html`.
- Alternatywa: osobne okna terminala per agent (`podman logs -f <agent>` / `agy` TUI). Auto-placement na Desktop 2 zablokowany przez E_ACCESSDENIED publicznego VD API (patrz repo Windows_AI_Oriented).
