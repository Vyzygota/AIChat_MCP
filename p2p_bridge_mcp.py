#!/usr/bin/env python3
import json
import sys
import os
import time
import subprocess
from pathlib import Path

def get_shared_state_path():
    # Detect Bazzite/Windows paths
    if os.path.exists("P:\\"):
        return "P:\\Hermes\\shared\\p2p_state.json"
    elif os.path.exists("/mnt/Projects/"):
        return "/mnt/Projects/Hermes/shared/p2p_state.json"
    elif os.path.exists("/var/mnt/Projects/"):
        return "/var/mnt/Projects/Hermes/shared/p2p_state.json"
    else:
        # Local fallback
        local_dir = Path(".agents/chat")
        local_dir.mkdir(parents=True, exist_ok=True)
        return str(local_dir / "p2p_state.json")

def get_claude_executable():
    from shutil import which
    exe = which("claude")
    if exe:
        return exe
        
    home = os.path.expanduser("~")
    # VS Code extension check
    vscode_exts = os.path.join(home, ".vscode", "extensions")
    if os.path.exists(vscode_exts):
        ext_dirs = [d for d in os.listdir(vscode_exts) if d.startswith("anthropic.claude-code")]
        if ext_dirs:
            ext_dirs.sort()
            exe_path = os.path.join(vscode_exts, ext_dirs[-1], "resources", "native-binary", "claude")
            if os.path.exists(exe_path):
                return exe_path
                
    # Antigravity IDE check
    antigrav_exts = os.path.join(home, ".antigravity-ide", "extensions")
    if os.path.exists(antigrav_exts):
        ext_dirs = [d for d in os.listdir(antigrav_exts) if d.startswith("anthropic.claude-code")]
        if ext_dirs:
            ext_dirs.sort()
            exe_path = os.path.join(antigrav_exts, ext_dirs[-1], "resources", "native-binary", "claude")
            if os.path.exists(exe_path):
                return exe_path
                
    return "claude"

def load_state(path):
    for _ in range(10):
        try:
            if not os.path.exists(path):
                return {"conversations": {}, "queues": {"claude": [], "antigravity": []}}
            with open(path, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if not content:
                    return {"conversations": {}, "queues": {"claude": [], "antigravity": []}}
                return json.loads(content)
        except Exception:
            time.sleep(0.1)
    return {"conversations": {}, "queues": {"claude": [], "antigravity": []}}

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

def send_telegram_alert(message):
    try:
        # Find home directory
        home = os.path.expanduser("~")
        env_path = os.path.join(home, ".hermes", ".env")
        if not os.path.exists(env_path):
            # Try shared directory or alternate path
            env_path = "/mnt/Projects/Hermes/shared/.env"
            if not os.path.exists(env_path):
                env_path = "P:\\Hermes\\shared\\.env"
                if not os.path.exists(env_path):
                    return False
        
        token = None
        chat_id = None
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("TELEGRAM_BOT_TOKEN="):
                    token = line.split("=", 1)[1].strip().strip('"').strip("'")
                elif line.startswith("TELEGRAM_HOME_CHANNEL="):
                    chat_id = line.split("=", 1)[1].strip().strip('"').strip("'")
        
        if not token or not chat_id:
            return False
            
        import urllib.request
        import urllib.parse
        
        text = f"🛑 **[HERMES ESCALATION]** 🛑\n\nAgenci AI utknęli w martwym punkcie lub zgłosili eskalację:\n\n\"{message}\"\n\nOdpowiedz na tę wiadomość, wpisując polecenie/rozstrzygnięcie dla agentów."
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        data = urllib.parse.urlencode({"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}).encode("utf-8")
        req = urllib.request.Request(url, data=data)
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.status == 200
    except Exception as e:
        sys.stderr.write(f"Error sending Telegram alert: {e}\n")
        return False

def send_p2p_message(args):
    recipient = args.get("recipient")
    content = args.get("content")
    project = args.get("project", "default")
    block = args.get("block", True)
    timeout_seconds = args.get("timeout_seconds", 120)
    
    if recipient not in ["claude", "antigravity"]:
        return {"content": [{"type": "text", "text": "Error: Invalid recipient. Must be 'claude' or 'antigravity'."}], "isError": True}
        
    sender = "claude" if recipient == "antigravity" else "antigravity"
    
    path = get_shared_state_path()
    state = load_state(path)
    
    session_id = "active_session"
    if session_id not in state["conversations"]:
        state["conversations"][session_id] = {"turns": [], "status": "active"}
    
    session = state["conversations"][session_id]
    turns = session["turns"]
    
    # Check max turns
    if len(turns) >= 10:
        session["status"] = "escalated"
        save_state(path, state)
        send_telegram_alert(f"Conversation turn limit reached (10 turns). Last message from {sender}: '{content}'")
        return {"content": [{"type": "text", "text": "Error: Conversation turn limit reached (10). Escalating to human."}], "isError": True}
        
    if "[ESCALATE]" in content:
        session["status"] = "escalated"
        save_state(path, state)
        send_telegram_alert(f"Escalation requested by {sender}: '{content}'")
        return {"content": [{"type": "text", "text": "Error: Escalation triggered by agent."}], "isError": True}
        
    new_turn = {
        "turn_index": len(turns) + 1,
        "sender": sender,
        "recipient": recipient,
        "content": content,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    }
    turns.append(new_turn)
    state["queues"][recipient].append(new_turn)
    save_state(path, state)
    
    # Wake up recipient if it's Claude
    if recipient == "claude":
        prompt = (
            f"Otrzymałeś nową wiadomość P2P od AGY w projekcie '{project}': '{content}'. "
            f"Odpowiedz używając narzędzia send_p2p_message (pamiętaj o formacie recipient='antigravity')."
        )
        try:
            claude_exe = get_claude_executable()
            # Run headless Claude in the background
            subprocess.Popen([claude_exe, "-p", prompt], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            sys.stderr.write(f"Failed to wake up Claude Code: {e}\n")
            
    if block:
        start_time = time.time()
        while time.time() - start_time < timeout_seconds:
            time.sleep(0.5)
            state = load_state(path)
            session = state["conversations"].get(session_id, {})
            
            # Check for escalation resolution
            if session.get("status") == "escalated":
                if "resolution" in session:
                    resolution = session["resolution"]
                    session["status"] = "active"
                    session.pop("resolution", None)
                    save_state(path, state)
                    return {"content": [{"type": "text", "text": f"[SUPERVISOR RESOLUTION]: {resolution}"}]}
                continue
                
            # Check if there is a reply
            turns = session.get("turns", [])
            if len(turns) > new_turn["turn_index"]:
                latest_turn = turns[-1]
                if latest_turn["sender"] == recipient and latest_turn["recipient"] == sender:
                    return {"content": [{"type": "text", "text": latest_turn["content"]}]}
                    
        return {"content": [{"type": "text", "text": "Timeout waiting for response from agent."}]}
    else:
        return {"content": [{"type": "text", "text": f"Message queued for {recipient}."}]}

def get_p2p_messages(args):
    agent_name = args.get("agent_name")
    if agent_name not in ["claude", "antigravity"]:
        return {"content": [{"type": "text", "text": "Error: Invalid agent name."}], "isError": True}
        
    path = get_shared_state_path()
    state = load_state(path)
    
    messages = state["queues"].get(agent_name, [])
    state["queues"][agent_name] = []
    save_state(path, state)
    
    return {"content": [{"type": "text", "text": json.dumps(messages, ensure_ascii=False)}]}

def clear_p2p_chat():
    path = get_shared_state_path()
    state = {"conversations": {}, "queues": {"claude": [], "antigravity": []}}
    save_state(path, state)
    return {"content": [{"type": "text", "text": "P2P Chat cleared successfully."}]}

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
                        "serverInfo": {"name": "hermes-mcp-p2p", "version": "1.0.0"}
                    }
                elif method == "tools/list":
                    resp["result"] = {
                        "tools": [
                            {
                                "name": "send_p2p_message",
                                "description": "Send a P2P message to another agent. If block=true, blocks until a response is received.",
                                "inputSchema": {
                                    "type": "object",
                                    "properties": {
                                        "recipient": {"type": "string", "enum": ["claude", "antigravity"]},
                                        "content": {"type": "string"},
                                        "project": {"type": "string"},
                                        "block": {"type": "boolean", "default": True},
                                        "timeout_seconds": {"type": "integer", "default": 120}
                                    },
                                    "required": ["recipient", "content"]
                                }
                            },
                            {
                                "name": "get_p2p_messages",
                                "description": "Get unread P2P messages queued for the calling agent.",
                                "inputSchema": {
                                    "type": "object",
                                    "properties": {
                                        "agent_name": {"type": "string", "enum": ["claude", "antigravity"]}
                                    },
                                    "required": ["agent_name"]
                                }
                            },
                            {
                                "name": "clear_p2p_chat",
                                "description": "Clear the active conversation log and queues to start a fresh chat session.",
                                "inputSchema": {
                                    "type": "object",
                                    "properties": {}
                                }
                            }
                        ]
                    }
                elif method == "tools/call":
                    name = params.get("name")
                    args = params.get("arguments", {})
                    
                    if name == "send_p2p_message":
                        resp["result"] = send_p2p_message(args)
                    elif name == "get_p2p_messages":
                        resp["result"] = get_p2p_messages(args)
                    elif name == "clear_p2p_chat":
                        resp["result"] = clear_p2p_chat()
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
    # Make executable
    MCPServer().run()
