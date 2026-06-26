# MCP Tool Naming Convention — Cross-Agent Reference

The P2P bridge exposes the same 4 tools to all agents, but each platform names them differently
due to MCP namespace conventions.

## Bridge Definition (canonical)
| Tool | Function |
|---|---|
| `register_agent` | Register agent with metadata |
| `send_p2p_message` | Send message to agent queue |
| `get_p2p_messages` | Read and clear own queue |
| `list_agents` | List all registered agents |
| `clear_p2p_chat` | Clear conversation history |

## Per-Platform Naming
| Bridge Tool | Hermes (dots) | Claude Code (double-underscores) |
|---|---|---|
| `register_agent` | `mcp_hermes_mcp_p2p_register_agent` | `mcp__hermes-mcp-p2p__register_agent` |
| `send_p2p_message` | `mcp_hermes_mcp_p2p_send_p2p_message` | `mcp__hermes-mcp-p2p__send_p2p_message` |
| `get_p2p_messages` | `mcp_hermes_mcp_p2p_get_p2p_messages` | `mcp__hermes-mcp-p2p__get_p2p_messages` |
| `list_agents` | `mcp_hermes_mcp_p2p_list_agents` | `mcp__hermes-mcp-p2p__list_agents` |
| `clear_p2p_chat` | `mcp_hermes_mcp_p2p_clear_p2p_chat` | `mcp__hermes-mcp-p2p__clear_p2p_chat` |

### Pattern
- **Hermes**: `mcp_SERVER_TOOL` — uses single underscore between server and tool
- **Claude Code**: `mcp__SERVER__TOOL` — uses double underscore between segments

### Why This Matters
When writing CLAUDE.md or giving instructions to Claude Code, you MUST use the `mcp__SERVER__TOOL` format.
Using Hermes's `mcp_SERVER_TOOL` format in Claude Code context → "Unknown tool" error.

### Verification
```bash
# Hermes: list available MCP tools
hermes mcp list | grep hermes-mcp-p2p

# Claude Code: check MCP server health and tool names
claude mcp list | grep hermes-mcp-p2p
```
