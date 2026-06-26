"""S2S Bridge v1.0 — Hermes voice pipeline: .ogg → Gemini Live → .ogg
Requires: GOOGLE_API_KEY in environment (source ~/.hermes/.env)"""
import asyncio, json, os, sys, subprocess, base64, websockets
from pathlib import Path

def ogg_to_pcm(ogg_path, pcm_path):
    subprocess.run(["ffmpeg", "-y", "-i", ogg_path, "-f", "s16le", "-acodec", "pcm_s16le", "-ac", "1", "-ar", "16000", pcm_path],
                   capture_output=True, check=True)

def pcm_to_ogg(pcm_path, ogg_path):
    subprocess.run(["ffmpeg", "-y", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", pcm_path, "-c:a", "libopus", "-b:a", "64k", ogg_path],
                   capture_output=True, check=True)

async def s2s(ogg_input, ogg_output, system_prompt="", key=None):
    if not key:
        key = os.environ.get("GOOGLE_API_KEY")
    if not key or len(key) < 10:
        return {"error": "no valid key — source ~/.hermes/.env first"}
    
    pcm_in = Path(ogg_input).with_suffix(".pcm")
    ogg_to_pcm(ogg_input, str(pcm_in))
    with open(pcm_in, "rb") as f:
        audio_data = f.read()
    b64 = base64.b64encode(audio_data).decode()
    
    url = "wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1alpha.GenerativeService.BidiGenerateContent?key=" + key
    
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
                "parts": [{"text": system_prompt or "Mówisz wyłącznie po polsku. Jesteś Hermes — asystent AI. Odpowiadasz naturalnie głosem, 1-3 zdania. Ton: rzeczowy, przyjazny."}]
            }
        }
    }
    
    async with websockets.connect(url) as ws:
        await ws.send(json.dumps(setup))
        async for raw in ws:
            d = json.loads(raw)
            if "setupComplete" in d: break
            elif "error" in d: return {"error": d["error"]["message"][:200]}
        
        await ws.send(json.dumps({
            "realtimeInput": {
                "audio": {"data": b64, "mimeType": "audio/pcm;rate=16000"}
            }
        }))
        await ws.send(json.dumps({"clientContent": {"turns": [], "turnComplete": True}}))
        
        audio_chunks = []
        text_response = ""
        async for raw in ws:
            d = json.loads(raw)
            if "serverContent" in d:
                for p in d["serverContent"].get("modelTurn", {}).get("parts", []):
                    if "inlineData" in p:
                        audio_chunks.append(base64.b64decode(p["inlineData"]["data"]))
                    elif "text" in p:
                        text_response += p["text"]
                if d["serverContent"].get("turnComplete"):
                    break
            elif "error" in d:
                return {"error": d["error"]["message"][:200]}
        
        if audio_chunks:
            pcm_out = Path(ogg_output).with_suffix(".pcm")
            with open(pcm_out, "wb") as f:
                f.write(b"".join(audio_chunks))
            pcm_to_ogg(str(pcm_out), ogg_output)
            return {"success": True, "audio_path": ogg_output, "text": text_response, "size_bytes": os.path.getsize(ogg_output)}
        return {"error": "no audio response", "text": text_response}

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="Input .ogg file")
    ap.add_argument("--prompt", "-p", default="")
    ap.add_argument("--output", "-o", help="Output .ogg path")
    args = ap.parse_args()
    output = args.output or str(Path(args.input).parent / f"resp_{Path(args.input).stem}.ogg")
    result = asyncio.run(s2s(args.input, output, args.prompt))
    print(json.dumps(result, indent=2))
