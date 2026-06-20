# Koncepcje do zbadania

## OpenCode jako ewolucja AI_Chat

**Data:** 2026-06-12
**Kontekst:** Podczas researchu free LLM dla Hermesa odkryto OpenCode (github.com/sst/opencode).

### Co to jest OpenCode
Open-source terminal agent do kodowania (jak AGY, Claude Code). Provider-agnostic —
działa z dowolnym modelem przez OpenRouter, Anthropic, Ollama i inne. Ma trzy interfejsy:
TUI (terminal), desktop app (beta, Windows/Mac/Linux), VS Code extension.

### Trzy kierunki zastosowania w AI_Chat

**1. Zastąpienie AGY po stronie agenta**
Obecny stack: `AGY ↔ p2p_bridge.py ↔ Claude Code`
Możliwy stack: `OpenCode ↔ p2p_bridge.py ↔ Claude Code`

OpenCode jest aktywniej rozwijany niż AGY, działa na darmowych modelach (np. qwen3-235b:free
przez OpenRouter). Jedna strona rozmowy bezpłatna, Claude wchodzi tylko przy eskalacji.

**2. GUI jako monitor rozmowy agentów**
Teraz P2P chat dzieje się w ciemno — w pliku `conversation.log`. Desktop app OpenCode
lub jego VS Code extension mogłyby służyć jako wizualny podgląd rozmowy agentów
bez ręcznego przeglądania logów.

**3. Eliminacja p2p_bridge.py przez MCP**
AI_Chat wymaga file-watching bridge bo AGY i Claude Code nie gadają bezpośrednio.
OpenCode obsługuje MCP (Model Context Protocol) i sub-agentów natywnie — możliwe że
da się zastąpić `p2p_bridge.py` natywnym protokołem między agentami.

### Do zbadania
- Jak OpenCode obsługuje multi-agent communication przez MCP
- Czy OpenCode można wywołać headless (`opencode -p "prompt"`) jak `claude -p` i `agy -p`
- Czy desktop app ma API/IPC do monitorowania sesji z zewnątrz
