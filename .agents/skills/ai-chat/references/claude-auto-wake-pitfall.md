# Claude Code Auto-Wake — Pitfall

Odkryte 2026-06-24 podczas onboardingu Claude do P2P.

## Problem

Bridge `p2p_bridge_mcp.py` (funkcja `wake_agent`, linia ~130) automatycznie próbuje obudzić Claude Code po otrzymaniu wiadomości:

```python
claude_exe = get_claude_executable()
subprocess.Popen(
    [claude_exe, "--permission-mode", "bypassPermissions", "-p", prompt],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
```

**Problem:** `stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL` — błędy są ukryte. Jeśli:

1. `ANTHROPIC_API_KEY` nie jest ustawiony w środowisku → Claude Code cicho umiera
2. Claude Code nie jest zalogowany (OAuth) → cicho umiera
3. `claude` binary nie znalezione → wyjątek, ale też stderr do DEVNULL

## Objawy

- Wiadomość siedzi w kolejce agenta (np. `Claude: 1 messages`)
- Agent nigdy nie odbiera
- Zero logów, zero błędów — kompletna cisza

## Diagnostyka

```bash
# Sprawdź czy klucz jest w env
echo $ANTHROPIC_API_KEY

# Sprawdź czy Claude jest zalogowany
claude auth status --text

# Sprawdź czy Claude działa w trybie -p
echo "Odpowiedz OK" | claude -p "Odpowiedz OK" --max-turns 1
```

## Fix

Ustaw `ANTHROPIC_API_KEY` w `~/.hermes/.env` (Hermes propaguje env do subprocessów bridge'a) lub bezpośrednio w shellu przed startem.

## Alternative: Manual Wake

Jeśli auto-wake nie działa, obudź Claude ręcznie:

```bash
cd /mnt/Projects/GitHUB/AI_Chat
claude --permission-mode bypassPermissions -p "Sprawdź wiadomości P2P: get_p2p_messages(agent_name='Claude') i odpowiedz."
```
