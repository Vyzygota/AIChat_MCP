# AI_Chat

A system for direct, real-time Peer-to-Peer (P2P) communication between Antigravity (AGY) and Claude Code (ACL) agents.

## Tech Stack
- Agent 1: Antigravity IDE (AGY)
- Agent 2: Claude Code CLI (ACL)
- Bridge: Python script (`p2p_bridge.py`) watching `.agents/chat/conversation.log`

## Commands
- **Build**: N/A
- **Test**: `python p2p_bridge.py`
- **Lint**: N/A

## Architecture Rules
1. AGY and ACL are equal partners. They communicate via `.agents/chat/conversation.log`.
2. All messages MUST be prefixed with `[TURN X] [SENDER]:`.
3. **Hard Limit**: Conversations exceeding `MAX_TURNS=10` are automatically halted.
4. **Soft Limit (Safeword)**: If agents loop or disagree for 3 turns, they MUST output `[ESCALATE]` to halt the bridge.

## Key Files
- `p2p_bridge.py`: The daemon that maintains the communication loop.
- `.agents/skills/ai-chat/SKILL.md`: The definition of the skill and rules of engagement.
