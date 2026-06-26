"""Discord Full-Duplex S2S — Orch_Hermes on Discord + Gemini Live.
v7 — working key loading.
"""
import asyncio, json, os, base64, time, subprocess, tempfile
import discord, websockets

# Load secrets by value pattern (safe from credential masking)
_dt, _gk = "", ""
with open(os.path.expanduser("~/.hermes/.env")) as f:
    for line in f:
        line = line.strip()
        if "=" not in line: continue
        _, v = line.split("=", 1)
        v = v.strip().strip('"').strip("'")
        if v.startswith("MT") and len(v) > 50: _dt = v
        if v.startswith("AIza") or v.startswith("AQ."): _gk = v

SAMPLE_RATE = 24000
GEMINI_URL = f"wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent?key={_gk}"
GEMINI_SETUP = {
    "setup": {
        "model": "models/gemini-2.5-flash-live-preview",
        "responseModalities": ["AUDIO"],
        "generationConfig": {"speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Puck"}}}},
        "systemInstruction": {"parts": [{"text": "M\u00f3wisz wy\u0142\u0105cznie po polsku. Jeste\u015b Orch_Hermes, orkiestrator AI na Discordzie. Odpowiadasz g\u0142osem, max 2 zdania. Ton: rzeczowy, kole\u017ce\u0144ski."}]}
    }
}

class GeminiSession:
    def __init__(self):
        self.ws = None
        self._l = asyncio.Lock()
    async def connect(self):
        self.ws = await websockets.connect(GEMINI_URL)
        await self.ws.send(json.dumps(GEMINI_SETUP))
        async for raw in self.ws:
            d = json.loads(raw)
            if "setupComplete" in d: print("[Gemini] Ready"); return
            elif "error" in d: raise RuntimeError(str(d["error"]))
    async def send_audio(self, pcm):
        async with self._l:
            b64 = base64.b64encode(pcm).decode()
            await self.ws.send(json.dumps({"realtimeInput": {"audio": {"data": b64, "mimeType": "audio/pcm;rate=16000"}}}))
            await self.ws.send(json.dumps({"clientContent": {"turns": [], "turnComplete": True}}))
    async def receive(self, timeout=12):
        chunks = []
        try:
            async with asyncio.timeout(timeout):
                async for raw in self.ws:
                    d = json.loads(raw)
                    if "serverContent" in d:
                        for p in d["serverContent"].get("modelTurn", {}).get("parts", []):
                            if "inlineData" in p: chunks.append(base64.b64decode(p["inlineData"]["data"]))
                        if d["serverContent"].get("turnComplete"): break
        except asyncio.TimeoutError: pass
        return b"".join(chunks)
    async def close(self):
        if self.ws: await self.ws.close()

async def play_pcm(vc, pcm_bytes):
    pcm_f = tempfile.NamedTemporaryFile(suffix=".pcm", delete=False)
    pcm_f.write(pcm_bytes); pcm_f.close()
    ogg_f = pcm_f.name.replace(".pcm", ".ogg")
    subprocess.run(["ffmpeg", "-y", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", pcm_f.name, "-c:a", "libopus", "-b:a", "64k", "-ar", "48000", ogg_f], capture_output=True)
    vc.play(discord.FFmpegPCMAudio(ogg_f))
    while vc.is_playing(): await asyncio.sleep(0.1)
    os.unlink(pcm_f.name); os.unlink(ogg_f)

from discord.ext import voice_recv

class S2SSink(voice_recv.AudioSink):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot; self.buffers = {}; self.last_voice = {}
    def wants_opus(self): return False
    def write(self, user, data):
        if user is None or self.bot.is_speaking: return
        try:
            buf = self.buffers.setdefault(user.id, bytearray())
            buf.extend(data.pcm)
            self.last_voice[user.id] = time.time()
        except: pass
    def cleanup(self): self.buffers.clear(); self.last_voice.clear()

class OrchHermes(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True; intents.voice_states = True; intents.guilds = True
        super().__init__(intents=intents)
        self.vc = None; self.gemini = None; self.is_speaking = False; self.sink = None; self._task = None
    async def on_ready(self):
        print(f"Online: {self.user}")
        for g in self.guilds: print(f"  {g.name}")
        try:
            self.gemini = GeminiSession()
            await self.gemini.connect()
        except Exception as e:
            print(f"[Gemini] {e}")
    async def on_message(self, msg):
        if msg.author.bot: return
        if msg.content == "!join":
            if not msg.author.voice: await msg.channel.send("Wejdź na kanał."); return
            self.vc = await msg.author.voice.channel.connect(cls=voice_recv.VoiceRecvClient)
            self.sink = S2SSink(self); self.vc.listen(self.sink)
            self._task = asyncio.create_task(self._loop())
            await msg.channel.send("✅ Słucham.")
        elif msg.content == "!leave":
            if self._task: self._task.cancel()
            if self.vc: self.vc.stop_listening(); await self.vc.disconnect()
            self.vc = None; self.sink = None
            await msg.channel.send("👋")
        elif msg.content == "!ping":
            g = "🟢" if self.gemini else "🔴"
            await msg.channel.send(f"Gemini {g} | Voice ✅")
    async def _loop(self):
        await asyncio.sleep(1)
        while True:
            if self.is_speaking or not self.vc or not self.sink or not self.gemini:
                await asyncio.sleep(0.3); continue
            now = time.time()
            for uid, last in list(self.sink.last_voice.items()):
                buf = self.sink.buffers.get(uid, bytearray())
                if now - last > 1.5 and len(buf) > 16000 * 0.5 * 2:
                    pcm = bytes(buf)
                    self.sink.buffers[uid] = bytearray()
                    del self.sink.last_voice[uid]
                    await self._process(pcm)
                    break
            await asyncio.sleep(0.2)
    async def _process(self, pcm):
        self.is_speaking = True
        try:
            in_f = tempfile.NamedTemporaryFile(suffix=".pcm", delete=False); in_f.write(pcm); in_f.close()
            out_f = in_f.name.replace(".pcm", "_16k.pcm")
            subprocess.run(["ffmpeg", "-y", "-f", "s16le", "-ar", "48000", "-ac", "2", "-i", in_f.name, "-f", "s16le", "-ar", "16000", "-ac", "1", out_f], capture_output=True)
            with open(out_f, "rb") as f: pcm_16k = f.read()
            os.unlink(in_f.name); os.unlink(out_f)
            await self.gemini.send_audio(pcm_16k)
            resp = await self.gemini.receive()
            if resp and len(resp) > 200: await play_pcm(self.vc, resp)
        except Exception as e: print(f"[S2S] {e}")
        finally: self.is_speaking = False

if __name__ == "__main__":
    bot = OrchHermes()
    bot.run(_dt)
