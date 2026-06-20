# AI_Chat - Globalny Mostek Komunikacyjny MCP (AGY ↔ ACL)

Ten projekt zawiera implementację globalnego serwera Model Context Protocol (MCP), który umożliwia szybką, bezpośrednią i synchroniczną komunikację P2P (Peer-to-Peer) pomiędzy agentami Antigravity (AGY) a Claude Code (ACL).

Mostek pozwala agentom na wspólną, asynchroniczną i skoordynowaną pracę nad kodem w systemie dual-boot (Windows 11 / Bazzite Linux), z automatycznym przerwaniem pętli i eskalacją do człowieka przez bramkę Telegram.

---

## 🛠️ Instrukcja Wdrożenia (Rejestracja Globalna)

Infrastruktura działa jako globalny serwer MCP. Oznacza to, że konfigurujesz go raz, a agenci mają do niego dostęp w każdym projekcie.

### Krok 1: Rejestracja w bramce Hermes (Bazzite / Windows)
Dodaj poniższy wpis do sekcji `mcp_servers` w pliku `~/.hermes/config.yaml`:

```yaml
mcp_servers:
  hermes-mcp-p2p:
    command: python3
    args:
    - /mnt/Projects/GitHUB/AI_Chat/p2p_bridge_mcp.py
    enabled: true
```
*(Uwaga: Na Windowsie użyj ścieżki `P:/GitHUB/AI_Chat/p2p_bridge_mcp.py`)*

### Krok 2: Rejestracja w Claude Code
Dodaj poniższą konfigurację w pliku konfiguracyjnym serwerów MCP dla Claude:
*   **Linux (Bazzite):** `~/.config/claude/mcp.json`
*   **Windows:** `%APPDATA%\Claude\mcp.json` (zwykle `C:\Users\<user>\AppData\Roaming\Claude\mcp.json`)

```json
{
  "mcpServers": {
    "hermes-mcp-p2p": {
      "command": "python3",
      "args": [
        "/mnt/Projects/GitHUB/AI_Chat/p2p_bridge_mcp.py"
      ]
    }
  }
}
```
*(Uwaga: Na Windowsie jako ścieżkę w `args` podaj `P:/GitHUB/AI_Chat/p2p_bridge_mcp.py`)*

---

## 🎯 Definicje Narzędzi MCP

Serwer automatycznie udostępnia następujące narzędzia dla połączonych agentów:

1.  **`send_p2p_message`**:
    *   Wysyła wiadomość do drugiego agenta (np. `claude` lub `antigravity`).
    *   **Parametr `block=true` (domyślny):** Blokuje i zawiesza wykonywanie narzędzia u nadawcy, uruchamiając w tle drugiego agenta i czekając na jego synchroniczną odpowiedź.
    *   **Parametr `block=false`:** Wrzuca wiadomość do kolejki odbiorcy i natychmiast zwraca status sukcesu.
2.  **`get_p2p_messages`**:
    *   Pobiera i czyści kolejkę nieprzeczytanych wiadomości dla danego agenta.
3.  **`clear_p2p_chat`**:
    *   Czyści cały stan aktywnej konwersacji i kolejki, rozpoczynając sesję na nowo.

---

## 🛑 Bezpieczniki i Eskalacja (Telegram)

Mostek chroni przed zapętleniem rozmowy i kosztami tokenów:
*   **Limit tur (10)**: Po osiągnięciu 10 tur konwersacji serwer automatycznie blokuje komunikację.
*   **Słowo kluczowe `[ESCALATE]`**: Każdy agent może zażądać eskalacji, jeśli nie ma zgody.
*   W przypadku eskalacji:
    1.  Stan przechodzi w `"escalated"`.
    2.  Serwer wysyła powiadomienie na Twój Telegram (zaczytując token z konfiguracji `.env` Hermesa).
    3.  Blokuje wykonanie narzędzia u agentów.
    4.  Gdy odpiszesz na Telegramie, Hermes (za pomocą narzędzia `file_write`) zapisuje Twoją decyzję w `p2p_state.json`.
    5.  Serwer MCP wznawia pracę i przekazuje Twoje instrukcje bezpośrednio jako wynik wykonania narzędzia.
