"""Discord S2S Bridge — Hermes voice na Discord przez Gemini Live.
v2 — Output-only: Discord jako głośnik, Telegram jako mikrofon.
Wymaga: GOOGLE_API_KEY + DISCORD_BOT_TOKEN w ~/.hermes/.env
Komendy: !join / !leave / !ping"""
import asyncio, json, os, sys, base64, time, subprocess, tempfile
import discord

TOKEN = os.environ.get("DISCORD_BOT_TOKEN", "")
if not TOKEN:
    env_path = os.path.expanduser("~/.hermes/.env")
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line.startswith("DISCORD") and "=" in line:
                    TOKEN = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break

GKEY = os.environ.get("GOOGLE_API_KEY", "")
if not GKEY:
    env_path = os.path.expanduser("~/.hermes/.env")
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line.startswith("GOOGLE") and "=" in line:
                    GKEY = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
SAMPLE_RATE = 24000  # Gemini Live output is ALWAYS 24kHz

# ── Audio output ───────────────────────────────────────────
async def play_pcm(voice_client, pcm_bytes):
    """Konwertuje PCM 24kHz → Ogg Opus 48kHz i odtwarza na Discord."""
    pcm_f = tempfile.NamedTemporaryFile(suffix=".pcm", delete=False)
    pcm_f.write(pcm_bytes); pcm_f.close()
    ogg_f = pcm_f.name.replace(".pcm", ".ogg")
    subprocess.run([
        "ffmpeg", "-y", "-f", "s16le", "-ar", str(SAMPLE_RATE), "-ac", "1",
        "-i", pcm_f.name, "-c:a", "libopus", "-b:a", "64k", "-ar", "48000", ogg_f
    ], capture_output=True)
    
    voice_client.play(discord.FFmpegPCMAudio(ogg_f))
    while voice_client.is_playing():
        await asyncio.sleep(0.1)
    os.unlink(pcm_f.name); os.unlink(ogg_f)

# ── Gemini Live ─────────────────────────────────────────────
async def gemini_tts(text: str) -> bytes:
    """Wysyła tekst do Gemini Live, odbiera audio PCM."""
    import websockets
    import base64
    
    url = f"wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1alpha.GenerativeService.BidiGenerateContent?key={GKEY}"
    setup = {
        "setup": {
            "model": "models/gemini-3.1-flash-live-preview",
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Puck"}}
                }
            },
            "systemInstruction": {
                "parts": [{"text": "Mówisz wyłącznie po polsku. Jesteś Orch_Hermes — orkiestrator AI na Discordzie. Odpowiadasz naturalnie głosem, max 2 zdania. Ton: rzeczowy, koleżeński."}]
            }
        }
    }
    ws = await websockets.connect(url)
    await ws.send(json.dumps(setup))
    # Wait for setup complete
    async for raw in ws:
        d = json.loads(raw)
        if "setupComplete" in d:
            break
    
    # Send text
    await ws.send(json.dumps({
        "clientContent": {
            "turns": [{"role": "user", "parts": [{"text": text}]}],
            "turnComplete": True
        }
    }))
    
    # Receive audio
    chunks = []
    async for raw in ws:
        d = json.loads(raw)
        if "serverContent" in d:
            parts = d["serverContent"].get("modelTurn", {}).get("parts", [])
            for p in parts:
                if "inlineData" in p:
                    chunks.append(base64.b64decode(p["inlineData"]["data"]))
            if d["serverContent"].get("turnComplete"):
                break
    
    await ws.close()
    return b"".join(chunks)

# ── Bot ────────────────────────────────────────────────────
class DiscordS2SBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.voice_states = True
        super().__init__(intents=intents)
        self.vc = None
        self.tts_queue = asyncio.Queue()
    
    async def on_ready(self):
        print(f"✓ S2S Bot online: {self.user} (ID: {self.user.id})")
        print(f"  Serwery: {[g.name for g in self.guilds]}")
        # Start TTS worker
        asyncio.create_task(self._tts_worker())
    
    async def on_message(self, msg):
        if msg.author.bot: return
        
        if msg.content == "!join":
            if not msg.author.voice:
                await msg.channel.send("❌ Najpierw wejdź na kanał głosowy.")
                return
            self.vc = await msg.author.voice.channel.connect()
            await msg.channel.send("✅ Jestem. Mów na Telegramie — ja odpowiem tutaj.")
        
        elif msg.content == "!leave":
            if self.vc:
                await self.vc.disconnect()
                self.vc = None
                await msg.channel.send("👋")
        
        elif msg.content == "!ping":
            await msg.channel.send("🟢 Online")
        
        elif msg.content.startswith("!say "):
            text = msg.content[5:].strip()
            if not self.vc or not self.vc.is_connected():
                await msg.channel.send("❌ Wpierw !join")
                return
            await msg.channel.send(f"🗣️ Mówię: _{text}_")
            await self.tts_queue.put(text)
    
    async def _tts_worker(self):
        """Przetwarza kolejkę TTS."""
        while True:
            text = await self.tts_queue.get()
            try:
                pcm = await gemini_tts(text)
                if pcm and len(pcm) > 200:
                    await play_pcm(self.vc, pcm)
            except Exception as e:
                print(f"TTS error: {e}")
            self.tts_queue.task_done()

if __name__ == "__main__":
    if not TOKEN or len(TOKEN) < 20:
        print("Brak DISCORD_BOT_TOKEN w ~/.hermes/.env"); sys.exit(1)
    if not GKEY or len(GKEY) < 10:
        print("Brak GOOGLE_API_KEY w env"); sys.exit(1)
    bot = DiscordS2SBot()
    bot.run(TOKEN)
