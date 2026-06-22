# Agentic OS — Blueprint (z filmów Jacka Robertsa, sesja 22.06)

> **Źródło:** 4 filmy Jacka Robertsa (@Itssssss_Jack), sesja analityczna 22.06.2026.
> **Stan:** AGY zaimplementował Document Manager + Pantheon + Dreaming v0.1.
> **⚠️ Hierarchy violation:** AGY zbudował moduły BEZ decyzji Supervisora (dostał ROZKAZ na ANALIZĘ, nie na implementację). Protokół: ANALIZA → RAPORT → ACK → IMPLEMENTACJA.

## Hierarchy (z agent-rules/AGENTS.md)

```
1. Arch_Piotr           ← Ultimate authority
2. Orch_Hermes          ← Supervisor. Orders are BINDING.
3. AGENCI:
   ├─ AGY (Research)    ← Executor. Does NOT escalate without cause.
   └─ Claude (Kod)      ← Executor.
```

## Architektura ogólna

```
┌─────────────────────────────────────────────────┐
│              AGENTIC OS DASHBOARD                │
│  ┌─────────┐ ┌──────────┐ ┌────────────────┐   │
│  │ Hermes  │ │ Claude   │ │ ChatGPT/Gemini │   │
│  └────┬────┘ └────┬─────┘ └───────┬────────┘   │
│       │           │               │             │
│  ┌────▼───────────▼───────────────▼────────┐    │
│  │         Claude OS Bridge               │    │
│  │   (wymiana kontekstu między agentami)   │    │
│  └────────────────┬───────────────────────┘    │
│                   │                             │
│  ┌────────────────▼───────────────────────┐    │
│  │            MEMORY STACK                │    │
│  │  Obsidian ←→ Pinecone ←→ Hermes Memory │    │
│  └────────────────────────────────────────┘    │
└─────────────────────────────────────────────────┘
```

## Komponenty (8 modułów)

### 1. Pantheon — Persony z modelami
- **Labyrinth** → Deep research (model: DeepSeek V4 Pro)
- **Mercury** → Autopilot + cron (model: free tier / Gemini Flash)
- **Philosopher** → Reasoning + analiza (model: Claude Sonnet 4.6)
- Konfig: folder z plikami `.md`, automatyczna synchronizacja z Hermesem

### 2. Dreaming — Nocne analizy
- Cron: codziennie 04:30 CEST
- Input: wszystkie konwersacje Hermes + Claude + ChatGPT
- Output: Morning Brief → `~/.hermes/documents/morning_brief_*.md`
- Format: Ustalenia → Blokady → Optymalizacje → Priorytety na dziś

### 3. Mission Control — Cele + Progress
- Długoterminowe cele z sub-zadaniami
- Role: co Hermes robi vs co Piotr robi
- Wizualny progress tracking

### 4. Document Manager — Artifakty
- Zapis: HTML, PDF, faktury, markdown — z czatu do folderu
- API: list, view modal, delete
- Folder: `~/.hermes/documents/`
- Filtrowanie: code, data, HTML, markdown, text

### 5. Spend Tracking — Koszty API
- Endpoint: `/data/spend.json`
- Metryki: per model, per dzień, per godzina
- Projekcja miesięczna

### 6. Obsidian Bridge — Pamięć
- Path: `/mnt/Projects/GitHUB/Notes/`
- Struktura: journals/, topics/, projects/
- Wikilinki: `[[nazwa]]` → graph auto-render

### 7. Claude OS Bridge — Wymiana kontekstu
- Prompt: "przeczytaj mój dashboard i powiedz co wiesz"
- Cron: co noc analizuje logi Claude → insighty dla Hermesa
- Dwukierunkowo: Hermes ↔ Claude

### 8. Voice Layer (S2S) — docelowo
- Technologia: gpt-realtime-2 (OpenAI Realtime API)
- Transport: WebRTC lub WebSocket
- Integracja: przez dashboard (przycisk "Talk")
- Fallback: istniejący TTS (edge/elevenlabs)

## Agent Reach (zewnętrzny)

- GitHub: 32K ⭐, trending #1
- Funkcje: YouTube, LinkedIn, Reddit, X, GitHub, RSS
- Clean structured data (2.5x mniej tokenów vs HTML)
- Intelligent routing
- Cookie system dla platform bez API

## Stan implementacji (22.06.2026)

| Moduł | Status |
|-------|--------|
| Spend Tracking | ✅ Gotowe |
| Document Manager | ✅ Gotowe (API + UI) |
| Pantheon | ✅ Gotowe (config + cron 08:00) |
| Dreaming | ✅ v0.1 (pierwszy Morning Brief) |
| Obsidian Bridge | ✅ Skonfigurowany |
| Claude OS Bridge | ⬜ Prompt gotowy, nie podpięty |
| Mission Control | ⬜ W planie |
| Voice Layer (S2S) | ⬜ Priorytet #2 na 23.06 |
| Agent Reach MCP | ⬜ Priorytet #1 na 23.06 |
| Code Graph | ⬜ W planie |
