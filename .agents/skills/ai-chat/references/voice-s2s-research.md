# Voice S2S (Speech-to-Speech) — Research Reference

> **Kluczowa dystynkcja:** Piotr chce **real speech** = natywny speech-to-speech (S2S).
> ŻADNYCH kaskad STT→LLM→TTS. Jeden model: audio in → audio out.

## Architektury

| Typ | Pipeline | Latencja | Uwagi |
|-----|----------|----------|-------|
| **S2S (natywny)** | Audio → Model → Audio | 160–500ms | Ton, emocje, prozodia zachowane |
| **Kaskadowy** | Audio → STT → Tekst → LLM → Tekst → TTS → Audio | 300–800ms+ | Elastyczny, debuggowalny, ale "nie to" |

## Opcje S2S (stan na czerwiec 2026)

### Open-source
| Nazwa | Autor | Uwagi |
|-------|-------|-------|
| **Moshi** | Kyutai (Paryż) | 7B, Apache 2.0, full-duplex, ~200ms. `github.com/kyutai-labs/moshi` |
| **Vui** | fluxions-ai | 300M TTS (Vui Nano), OpenAI Realtime API kompatybilny, WebRTC, Apache 2.0 |

### Komercyjne API
| Nazwa | Uwagi |
|-------|-------|
| **OpenAI Realtime API** (`gpt-realtime`) | WebRTC/WebSocket, function calling, SIP, 250–500ms |
| **Gemini Live API** (3.1/3.5 Flash Live) | Multimodalny (audio+video), 90+ języków, tańszy od OpenAI |
| **xAI Grok Audio** | WebSocket streaming, MCP, tool calling |

## Hermes — aktualny stan

Hermes **już ma** rozbudowany stack audio, ale to kaskada:

```
STT: local whisper (base), openai, elevenlabs, mistral
TTS: edge (aktywny), elevenlabs, openai, gemini, piper, xai, mistral, neutts
Narzędzie: text_to_speech (działa)
```

Brakuje: **natywnego S2S** — modelu który przyjmuje audio i generuje audio bez tekstu pośredniego.

## YouTuber referencyjny

**Jack Roberts** (@Itssssss_Jack, 225K subów — stan czerwiec 2026)
- Główny twórca contentu o **Hermes Agent**, Antigravity, Claude Code
- Strona: `jackroberts.ai` | Produkt: **Glaido** (voice-to-text, glaido.com)
- Tematy: Hermes, Claude Code, Antigravity, n8n, ElevenLabs, voice, agentic OS

### Kluczowe filmy (sesja 22.06.2026)

| # | Tytuł | Data | Views | Temat |
|---|---|---|---|---|
| 1 | *"Hermes Agent just got 10X Better (Agentic OS)"* | 15 Maj 2026 | 64K | Setup OS: Pantheon, Obsidian, Claude bridge |
| 2 | *"Hermes Agentic OS is Insane... just watch"* | Czerwiec 2026 | 46K | Dreaming, Document Manager, Code Graph |
| 3 | *"How to Use AntiGravity Better than 99% of People"* | Styczeń 2026 | — | AntiGravity IDE mastery |
| 4 | **"This OpenSource Repo will 10X Your Hermes Agent"** | **20 Czerwiec 2026** | 6.6K | **VOICE demo + Agent Reach + Clay** |

**Film #4 — kluczowy dla voice (S2S):** Jack ROZMAWIA z Hermesem głosem — dwustronna konwersacja.
- "Voice intelligence layer" → prawdopodobnie **gpt-realtime-2** (OpenAI Realtime API)
- Agent Reach (32K ⭐ GitHub) → "oczy" dla Hermesa: YouTube, LinkedIn, Reddit, X, GitHub
- Clay.com MCP → lead research + email enrichment
- Intelligent Routing → Hermes wie które narzędzie do której platformy
- Cookie system → omijanie API dla Reddit/X

## Frameworki transportowe

| Framework | Typ | Uwagi |
|-----------|-----|-------|
| **LiveKit** | Open-source WebRTC | Python Agents SDK, S2S i kaskadowy, self-host |
| **Pipecat** | Open-source Python | Pipe'owa architektura, 20+ STT, 30+ TTS, WebRTC |
| **Daily** | Komercyjny (Pipecat Cloud) | Managed hosting Pipecata |

## Implementacja — rekomendowana ścieżka

1. **Moshi** jako pierwszy krok (open-source, lokalny, Apache 2.0)
2. **LiveKit Agents** jako warstwa transportowa (Python, self-host, WebRTC)
3. Ewentualnie **OpenAI Realtime API** jeśli Moshi okaże się niewystarczający

## Powiązane

- **Agentic OS Blueprint:** [`references/agentic-os-blueprint.md`](references/agentic-os-blueprint.md) — pełna architektura dashboardu z 8 modułów (Pantheon, Dreaming, Document Manager, Voice Layer...)
- **Skill `ai-chat`:** P2P protokół, hierarchia, `[HERMES]` prefix
