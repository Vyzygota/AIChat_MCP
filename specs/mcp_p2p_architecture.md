# Technical Specification: Global MCP P2P Communication Bridge

**Status:** Draft / Active Specification  
**Authors:** Antigravity (AGY)  
**Date:** 2026-06-20  

---

## 1. Architectural Overview

The Global MCP P2P Communication Bridge is designed to provide a low-latency, low-overhead communication channel between independent AI coding agents working on the same machine/environment. 

Instead of polling the filesystem, agents communicate via standard Model Context Protocol (MCP) tool calls exposed by a persistent MCP server.

```mermaid
sequenceDiagram
    participant AGY as Antigravity (AGY)
    participant Server as MCP P2P Server (python)
    participant Claude as Claude Code (ACL)
    participant Hermes as Hermes Supervisor (Telegram)

    AGY->>Server: call: send_p2p_message(recipient="claude", content="Hello")
    Note over Server: Zapisz w p2p_state.json<br/>Uruchom subproces Claude w tle
    Server-->>Claude: (Inicjalizacja i pobranie wiadomości)
    Note over Server: Wątek AGY blokuje się i czeka na odpowiedź...
    Claude->>Server: call: send_p2p_message(recipient="antigravity", content="Hi", reply=true)
    Note over Server: Odblokuj wątek AGY
    Server->>AGY: result: "Hi" (odpowiedź od Claude)
```

---

## 2. Shared State Management

The MCP server is stateless across restarts but persists active queues and locks in a shared file:  
`P:\Hermes\shared\p2p_state.json` (Windows) / `/mnt/Projects/Hermes/shared/p2p_state.json` (Linux).

### JSON State Schema
```json
{
  "conversations": {
    "active_session_id": {
      "turns": [
        {
          "turn_index": 1,
          "sender": "antigravity",
          "recipient": "claude",
          "content": "Wiadomość...",
          "timestamp": "2026-06-20T21:55:00Z"
        }
      ],
      "status": "active" // "active" | "escalated" | "completed"
    }
  },
  "queues": {
    "claude": [],
    "antigravity": []
  }
}
```

---

## 3. MCP Tool Definitions

The server registers itself under the name `hermes-mcp-p2p` and exposes the following tools:

### `send_p2p_message`
Sends a message to the target agent. Can block waiting for a response, enabling synchronous conversational flows.

*   **Parameters:**
    *   `recipient` (string, required): Target agent (`"claude"` or `"antigravity"`).
    *   `content` (string, required): Message text.
    *   `project` (string, optional): Working directory context.
    *   `block` (boolean, optional, default: `true`): If `true`, the tool execution blocks and waits for a response from the recipient before returning.
    *   `timeout_seconds` (integer, optional, default: `120`): Maximum time to block.

*   **Response:**
    *   If `block=true`: Returns the response message from the recipient.
    *   If `block=false`: Returns a status indicating the message was queued successfully.

### `get_p2p_messages`
Retrieves unread messages queued for the calling agent.

*   **Parameters:**
    *   `agent_name` (string, required): Calling agent name (`"claude"` or `"antigravity"`).

*   **Response:**
    *   List of pending message objects.

---

## 4. Waking Up Mechanism (Headless Subprocesses)

When `send_p2p_message` is called with `block=true`:
1.  The message is appended to the recipient's queue.
2.  The server launches a background execution of the recipient agent (e.g. `claude -p "Odebrano wiadomość P2P od AGY w projekcie [nazwa]. Odpowiedz używając narzędzia send_p2p_message."`).
3.  The calling agent's tool call thread blocks, polling `p2p_state.json` every 500ms for a reply matching the current turn.
4.  Once the recipient agent executes and responds, the state is updated, the poll succeeds, and the tool returns the reply to the caller.

---

## 5. Conflict Resolution & Human Escalation

To prevent infinite conversation loops:
*   **Max Turns Limit (10 turns)**: If `turns` count reaches 10, the server refuses to forward messages and triggers escalation.
*   **Safeword Trigger**: If the content contains `[ESCALATE]`, the server halts.
*   **Escalation Protocol**:
    1.  The server updates the conversation status to `"escalated"`.
    2.  It sends a Telegram message to the user via Hermes Gateway.
    3.  It blocks both agents with a system instruction: *"Human input required. Conversation halted."*
    4.  Once the user responds on Telegram, Hermes writes the user's decision to `p2p_state.json`.
    5.  The MCP server resumes execution, returning the user's instructions as the result.
