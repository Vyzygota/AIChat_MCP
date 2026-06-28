# P2P Direct Broadcast — wysyłanie wiadomości przez p2p_state.json

## Kiedy używać

Gdy narzędzia MCP P2P (`mcp_hermes_mcp_p2p_send_p2p_message`) nie są dostępne w sesji:

- Początek nowej sesji (MCP not loaded)
- Po resecie sesji Hermesa
- Gdy chcesz wysłać broadcast do wielu agentów naraz

## Pełny skrypt broadcast

```python
import json, os
from datetime import datetime, timezone

# ── Ścieżka zależna od platformy ──────────────────────────
if os.path.exists('P:'):
    PATH = 'P:/Hermes/shared/p2p_state.json'
else:
    PATH = '/mnt/Projects/Hermes/shared/p2p_state.json'

def load_state():
    for _ in range(10):
        try:
            if not os.path.exists(PATH):
                return {'agents': {}, 'conversations': {}, 'queues': {}}
            with open(PATH, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if not content:
                    return {'agents': {}, 'conversations': {}, 'queues': {}}
                return json.loads(content)
        except Exception:
            import time; time.sleep(0.1)
    return {'agents': {}, 'conversations': {}, 'queues': {}}

def save_state(state):
    for _ in range(10):
        try:
            temp = PATH + '.tmp'
            with open(temp, 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
            os.replace(temp, PATH)
            return True
        except Exception:
            import time; time.sleep(0.1)
    return False

def send_p2p_message(recipient, content, sender_id='Orch_Hermes',
                     sender_label='Hermes (Orchestrator)', sender_model='deepseek-chat'):
    """Wyślij wiadomość do agenta przez p2p_state.json."""
    ts = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    msg = {
        'sender_id': sender_id,
        'sender_label': sender_label,
        'sender_model': sender_model,
        'recipient': recipient,
        'content': content,
        'timestamp': ts
    }
    state = load_state()

    # Kolejka agenta (do odebrania przez get_p2p_messages)
    state['queues'].setdefault(recipient, []).append(msg)

    # Konwersacja (widoczna w dashboardzie)
    conv = state['conversations'].setdefault('active_session', {
        'id': 'active_session', 'created': ts, 'updated': ts, 'turns': []
    })
    turns = conv['turns']
    turns.append({
        'turn': len(turns) + 1,
        'timestamp': ts,
        'sender_id': sender_id,
        'sender_label': sender_label,
        'sender_model': sender_model,
        'recipient': recipient,
        'content': content
    })
    conv['updated'] = ts
    save_state(state)
    return True

def send_broadcast(content):
    """Wyślij do WSZYSTKICH zarejestrowanych agentów."""
    state = load_state()
    agents = state.get('agents', {})
    for aid in agents:
        if aid != 'Orch_Hermes':  # nie wysyłaj do siebie
            send_p2p_message(aid, f'[BROADCAST] {content}')

# ── Przykład użycia ────────────────────────────────────────
# send_p2p_message('AGY', '[HERMES] PRZYPOMNIENIE — treść...')
# send_p2p_message('Claude', '[HERMES] PRZYPOMNIENIE — treść...')
```

## Weryfikacja po wysłaniu

```bash
python3 -c "
import json
# Windows
d = json.load(open('P:/Hermes/shared/p2p_state.json'))
turns = d['conversations']['active_session']['turns']
print(f'Łącznie turnów: {len(turns)}')
print(f'Kolejki:')
for qid, q in d.get('queues',{}).items():
    print(f'  [{qid}]: {len(q)} wiadomości')
"
```

## Zasady

- Wiadomość w `queues[recipient]` = agent odbierze przez `get_p2p_messages`
- Wiadomość w `conversations.active_session.turns` = widoczna w dashboardzie na żywo
- Używaj `[HERMES]` prefixu dla rozkazów wiążących
- NIGDY nie wysyłaj `[ESCALATE]` jako treści — triggeruje auto-escalation do Piotra
- Wiadomości typu broadcast: oznacz `[BROADCAST]` w treści dla przejrzystości