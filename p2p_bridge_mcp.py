#!/usr/bin/env python3
"""P2P MCP Bridge v3.0 — dynamiczna rejestracja agentów z metadanymi."""
import json, sys, os, time, hashlib, subprocess
from pathlib import Path

# ── helpers ──────────────────────────────────────────────
def get_shared_state_path():
    if os.path.exists("P:\\"):
        return "P:\\Hermes\\shared\\p2p_state.json"
    elif os.path.exists("/mnt/Projects/"):
        return "/mnt/Projects/Hermes/shared/p2p_state.json"
    elif os.path.exists("/var/mnt/Projects/"):
        return "/var/mnt/Projects/Hermes/shared/p2p_state.json"
    else:
        local_dir = Path(".agents/chat")
        local_dir.mkdir(parents=True, exist_ok=True)
        return str(local_dir / "p2p_state.json")

def load_state(path):
    for _ in range(10):
        try:
            if not os.path.exists(path):
                return {"agents": {}, "conversations": {}, "queues": {}}
            with open(path, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if not content:
                    return {"agents": {}, "conversations": {}, "queues": {}}
                return json.loads(content)
        except Exception:
            time.sleep(0.1)
    return {"agents": {}, "conversations": {}, "queues": {}}

def save_state(path, state):
    for _ in range(10):
        try:
            temp_path = path + ".tmp"
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
            os.replace(temp_path, path)
            return True
        except Exception:
            time.sleep(0.1)
    return False

def get_claude_executable():
    from shutil import which
    exe = which("claude")
    if exe: return exe
    home = os.path.expanduser("~")
    for ide_dir in [".vscode", ".antigravity-ide"]:
        exts = os.path.join(home, ide_dir, "extensions")
        if os.path.exists(exts):
            dirs = sorted(d for d in os.listdir(exts) if d.startswith("anthropic.claude-code"))
            if dirs:
                exe_path = os.path.join(exts, dirs[-1], "resources", "native-binary", "claude")
                if os.path.exists(exe_path): return exe_path
    return "claude"

def get_hermes_executable():
    from shutil import which
    exe = which("hermes")
    if exe: return exe
    candidate = os.path.join(os.path.expanduser("~"), ".local", "bin", "hermes")
    if os.path.exists(candidate): return candidate
    return "hermes"

def parse_escalation_block(content):
    fields = {}
    for line in content.splitlines():
        for key in ("SPOR", "CLAUDE", "HERMES", "OPCJA_A", "OPCJA_B"):
            if line.startswith(f"{key}:"):
                fields[key] = line[len(key)+1:].strip()
    return fields

def build_auto_escalation(turns, reason):
    senders = {}
    for t in turns:
        sid = t.get("sender_id", "?")
        senders[sid] = t["content"][:200]
    last = list(senders.values())
    return {
        "SPOR": reason,
        "OPCJA_A": "Kontynuuj jak dotychczas",
        "OPCJA_B": "Eskaluj do Architekta",
    }

def send_telegram_alert(fields, session_id="active_session"):
    try:
        home = os.path.expanduser("~")
        env_path = os.path.join(home, ".hermes", ".env")
        for fallback in ["/mnt/Projects/Hermes/shared/.env", "P:\\Hermes\\shared\\.env"]:
            if not os.path.exists(env_path): env_path = fallback
        token = chat_id = None
        with open(env_path, "r") as f:
            for line in f:
                if line.startswith("TELEGRAM_BOT_TOKEN="):
                    token = line.split("=", 1)[1].strip().strip('"').strip("'")
                elif line.startswith("TELEGRAM_HOME_CHANNEL="):
                    chat_id = line.split("=", 1)[1].strip().strip('"').strip("'")
        if not token or not chat_id: return False
        import urllib.request, urllib.parse
        text = (
            f"🛑 *SPÓR AGENTÓW* — decyzja wymagana\n\n"
            f"*1. Punkt sporny:*\n{fields.get('SPOR', '?')}\n\n"
            f"*2. Konsekwencje:*\n"
            f"• A: {fields.get('OPCJA_A', '?')}\n"
            f"• B: {fields.get('OPCJA_B', '?')}\n\n"
            f"Odpowiedz: *A* lub *B*"
        )
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        data = urllib.parse.urlencode({"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}).encode()
        req = urllib.request.Request(url, data=data)
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status == 200
    except Exception as e:
        sys.stderr.write(f"Telegram alert error: {e}\n")
        return False

def detect_loop(turns, window=3):
    if len(turns) < window * 2: return False
    recent = turns[-window:]
    hashes = [hashlib.md5(t["content"].encode()).hexdigest() for t in recent]
    older = turns[-(window*2):-window]
    older_hashes = [hashlib.md5(t["content"].encode()).hexdigest() for t in older]
    return hashes == older_hashes

def wake_agent(agent_id, project, content, state):
    agent = state["agents"].get(agent_id, {})
    program = agent.get("program", "")
    if program == "claude-code":
        prompt = (
            f"Otrzymałeś wiadomość P2P w projekcie '{project}': '{content}'. "
            f"Użyj get_p2p_messages (agent_name='{agent_id}') żeby odczytać, "
            f"odpowiedz przez send_p2p_message. Nie czekaj — wyślij i zakończ."
        )
        try:
            claude_exe = get_claude_executable()
            subprocess.Popen(
                [claude_exe, "--permission-mode", "bypassPermissions", "-p", prompt],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            sys.stderr.write(f"Failed to wake Claude: {e}\n")
    elif program == "antigravity-ide":
        prompt = (
            f"Masz wiadomosc P2P w projekcie '{project}': '{content}'. "
            f"Uzyj get_p2p_messages (agent_name='{agent_id}') zeby odczytac, "
            f"odpowiedz przez send_p2p_message. Nie czekaj na odpowiedz."
        )
        try:
            hermes_exe = get_hermes_executable()
            subprocess.Popen(
                [hermes_exe, "chat", "-q", prompt, "--quiet",
                 "--provider", "openrouter", "-m", "anthropic/claude-haiku-4-5"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            sys.stderr.write(f"Failed to wake AGY: {e}\n")
    elif program == "hermes":
        prompt = (
            f"[HERMES] Masz wiadomosc P2P w projekcie '{project}': '{content}'. "
            f"Uzyj get_p2p_messages (agent_name='{agent_id}') zeby odczytac i odpowiedz."
        )
        try:
            hermes_exe = get_hermes_executable()
            subprocess.Popen(
                [hermes_exe, "chat", "-q", prompt, "--quiet",
                 "--provider", "openai-compatible",
                 "--base-url", "http://localhost:11434/v1",
                 "-m", "hermes-qwen3"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            sys.stderr.write(f"Failed to wake Hermes: {e}\n")

# ── MCP tools ────────────────────────────────────────────
def register_agent(args):
    """Rejestruje agenta w bridge'u (lub aktualizuje jeśli już istnieje)."""
    agent_id = args.get("id")
    label = args.get("label", agent_id)
    model = args.get("model", "unknown")
    program = args.get("program", "unknown")

    if not agent_id:
        return {"content": [{"type": "text", "text": "Error: 'id' is required."}], "isError": True}

    path = get_shared_state_path()
    state = load_state(path)

    was_new = agent_id not in state["agents"]
    state["agents"][agent_id] = {
        "id": agent_id,
        "label": label,
        "model": model,
        "program": program,
        "registered": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    if agent_id not in state["queues"]:
        state["queues"][agent_id] = []
    save_state(path, state)
    prefix = "Registered" if was_new else "Updated"
    return {"content": [{"type": "text", "text": f"{prefix} agent '{agent_id}' ({label}) — model: {model}, program: {program}."}]}


def update_agent(args):
    """Aktualizuje metadane agenta bez pełnej rejestracji. Zmienia tylko podane pola."""
    agent_id = args.get("id")
    if not agent_id:
        return {"content": [{"type": "text", "text": "Error: 'id' is required."}], "isError": True}

    path = get_shared_state_path()
    state = load_state(path)

    if agent_id not in state["agents"]:
        return {"content": [{"type": "text", "text": f"Error: agent '{agent_id}' not found. Use register_agent first."}], "isError": True}

    agent = state["agents"][agent_id]
    changed = []
    for field in ("label", "model", "program"):
        if field in args:
            agent[field] = args[field]
            changed.append(f"{field}={args[field]}")

    if changed:
        save_state(path, state)

    return {"content": [{"type": "text", "text": f"Updated {agent_id}: {'; '.join(changed)}."}]}

def send_p2p_message(args):
    sender_id = args.get("sender_id", "Orch_Hermes")  # fallback do starego klienta
    recipient = args.get("recipient")
    content = args.get("content")
    project = args.get("project", "default")
    sender_model = args.get("model")  # opcjonalnie: model agenta wysyłającego
    sender_label = args.get("label")  # opcjonalnie: label agenta wysyłającego

    if not sender_id or not recipient:
        return {"content": [{"type": "text", "text": "Error: 'sender_id' and 'recipient' are required."}], "isError": True}

    path = get_shared_state_path()
    state = load_state(path)

    # Rejestruj nadawcę jeśli nieznany — z pełnymi danymi (nie "unknown")
    if sender_id not in state["agents"]:
        state["agents"][sender_id] = {
            "id": sender_id,
            "label": sender_label or sender_id,
            "model": sender_model or "unknown",
            "program": args.get("program", "unknown"),
            "registered": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        state["queues"][sender_id] = []
        state = load_state(path)  # reload po save — safe
    # Jeśli agent znany, a podano model/label — aktualizuj (self-description mid-flight)
    else:
        agent = state["agents"][sender_id]
        dirty = False
        if sender_model and agent.get("model") != sender_model:
            agent["model"] = sender_model
            dirty = True
        if sender_label and agent.get("label") != sender_label:
            agent["label"] = sender_label
            dirty = True
        if dirty:
            save_state(path, state)
    if recipient not in state["queues"]:
        state["queues"][recipient] = []

    sender = state["agents"][sender_id]
    sender_label = sender.get("label", sender_id)
    sender_model = sender.get("model", "?")

    session_id = "active_session"
    if session_id not in state["conversations"]:
        state["conversations"][session_id] = {"turns": [], "status": "active"}

    session = state["conversations"][session_id]
    turns = session["turns"]

    # Eskalacja
    if "[ESCALATE]" in content:
        session["status"] = "escalated"
        save_state(path, state)
        fields = parse_escalation_block(content)
        if not fields.get("SPOR"):
            fields = build_auto_escalation(turns, f"Eskalacja zgłoszona przez {sender_label}")
        send_telegram_alert(fields)
        return {"content": [{"type": "text", "text": "Escalation triggered. Human notified via Telegram."}], "isError": True}

    # Limit turnów
    if len(turns) >= 20:
        session["status"] = "escalated"
        save_state(path, state)
        fields = build_auto_escalation(turns, "Przekroczono limit 20 turnów")
        send_telegram_alert(fields)
        return {"content": [{"type": "text", "text": "Turn limit reached (20). Human notified."}], "isError": True}

    new_turn = {
        "turn_index": len(turns) + 1,
        "sender_id": sender_id,
        "sender_label": sender_label,
        "sender_model": sender_model,
        "recipient": recipient,
        "content": content,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    turns.append(new_turn)
    state["queues"][recipient].append(new_turn)
    save_state(path, state)

    # Pętla?
    if detect_loop(turns):
        session["status"] = "escalated"
        save_state(path, state)
        fields = build_auto_escalation(turns, "Wykryto pętlę")
        send_telegram_alert(fields)
        return {"content": [{"type": "text", "text": "Loop detected. Human notified."}], "isError": True}

    # Wake
    wake_agent(recipient, project, content, state)
    return {"content": [{"type": "text", "text": f"Message sent to {recipient}. Agent notified."}]}

def get_p2p_messages(args):
    agent_name = args.get("agent_name")
    if not agent_name:
        return {"content": [{"type": "text", "text": "Error: 'agent_name' is required."}], "isError": True}

    path = get_shared_state_path()
    state = load_state(path)

    if agent_name not in state["queues"]:
        state["queues"][agent_name] = []
    messages = state["queues"][agent_name]
    state["queues"][agent_name] = []
    save_state(path, state)

    if not messages:
        return {"content": [{"type": "text", "text": "[]"}]}
    return {"content": [{"type": "text", "text": json.dumps(messages, ensure_ascii=False)}]}

def clear_p2p_chat(args=None):
    path = get_shared_state_path()
    state = {"agents": {}, "conversations": {}, "queues": {}}
    save_state(path, state)
    return {"content": [{"type": "text", "text": "P2P chat cleared."}]}

def list_agents(args=None):
    path = get_shared_state_path()
    state = load_state(path)
    return {"content": [{"type": "text", "text": json.dumps(state.get("agents", {}), ensure_ascii=False)}]}

# ── MCP Server ────────────────────────────────────────────
class MCPServer:
    def send(self, obj):
        json.dump(obj, sys.stdout)
        sys.stdout.write('\n')
        sys.stdout.flush()

    def run(self):
        for line in sys.stdin:
            req_id = None
            try:
                req = json.loads(line.strip())
                resp = {"jsonrpc": "2.0"}
                req_id = req.get("id")
                if req_id is not None:
                    resp["id"] = req_id

                method = req.get("method")
                params = req.get("params", {})

                if method == "initialize":
                    resp["result"] = {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "hermes-mcp-p2p", "version": "3.0.0"},
                    }
                elif method == "tools/list":
                    resp["result"] = {
                        "tools": [
                            {
                                "name": "register_agent",
                                "description": (
                                    "Register an agent in the P2P bridge. "
                                    "Call once at startup with your identity, model, and program."
                                ),
                                "inputSchema": {
                                    "type": "object",
                                    "properties": {
                                        "id": {"type": "string", "description": "Unique agent ID, e.g. 'Orch_Hermes', 'AGY'"},
                                        "label": {"type": "string", "description": "Display label, e.g. 'Hermes (Orchestrator)'"},
                                        "model": {"type": "string", "description": "Current model, e.g. 'deepseek-v4-pro', 'gemini-2.5-flash'"},
                                        "program": {"type": "string", "description": "Program name, e.g. 'hermes', 'antigravity-ide', 'claude-code'"},
                                    },
                                    "required": ["id", "model"],
                                },
                            },
                            {
                                "name": "send_p2p_message",
                                "description": (
                                    "Send a message to another agent. Non-blocking. "
                                    "Pass sender_id to identify yourself. "
                                    "Use [ESCALATE] block in content to trigger human escalation."
                                ),
                                "inputSchema": {
                                    "type": "object",
                                    "properties": {
                                        "sender_id": {"type": "string", "description": "Your agent ID, e.g. 'Orch_Hermes'"},
                                        "recipient": {"type": "string", "description": "Target agent ID, e.g. 'AGY', 'Claude'"},
                                        "content": {"type": "string"},
                                        "project": {"type": "string", "description": "Project context"},
                                    },
                                    "required": ["sender_id", "recipient", "content"],
                                },
                            },
                            {
                                "name": "get_p2p_messages",
                                "description": "Read unread P2P messages from your queue and clear it. Pass your agent_name.",
                                "inputSchema": {
                                    "type": "object",
                                    "properties": {
                                        "agent_name": {"type": "string", "description": "Your agent ID"},
                                    },
                                    "required": ["agent_name"],
                                },
                            },
                            {
                                "name": "clear_p2p_chat",
                                "description": "Clear all conversation history and queues.",
                                "inputSchema": {"type": "object", "properties": {}},
                            },
                            {
                                "name": "list_agents",
                                "description": "List all registered agents with their metadata.",
                                "inputSchema": {"type": "object", "properties": {}},
                            },
                            {
                                "name": "update_agent",
                                "description": "Update metadata (model, label, program) for an already-registered agent without re-registering.",
                                "inputSchema": {
                                    "type": "object",
                                    "properties": {
                                        "id": {"type": "string", "description": "Existing agent ID, e.g. 'Orch_Hermes'"},
                                        "model": {"type": "string", "description": "New model name, e.g. 'deepseek-chat', 'gemini-2.5-flash'"},
                                        "label": {"type": "string", "description": "New display label"},
                                        "program": {"type": "string", "description": "New program name"},
                                    },
                                    "required": ["id"],
                                },
                            },
                        ]
                    }
                elif method == "tools/call":
                    name = params.get("name")
                    tool_args = params.get("arguments", {})
                    if name == "register_agent":
                        resp["result"] = register_agent(tool_args)
                    elif name == "update_agent":
                        resp["result"] = update_agent(tool_args)
                    elif name == "send_p2p_message":
                        resp["result"] = send_p2p_message(tool_args)
                    elif name == "get_p2p_messages":
                        resp["result"] = get_p2p_messages(tool_args)
                    elif name == "clear_p2p_chat":
                        resp["result"] = clear_p2p_chat(tool_args)
                    elif name == "list_agents":
                        resp["result"] = list_agents(tool_args)
                    else:
                        resp["error"] = {"code": -32601, "message": f"Unknown tool: {name}"}
                elif method == "notifications/initialized":
                    pass
                else:
                    resp["error"] = {"code": -32601, "message": f"Method not found: {method}"}

                if req_id is not None:
                    self.send(resp)
            except Exception as e:
                err_resp = {"jsonrpc": "2.0", "error": {"code": -32603, "message": str(e)}}
                if req_id is not None:
                    err_resp["id"] = req_id
                self.send(err_resp)

if __name__ == "__main__":
    MCPServer().run()
