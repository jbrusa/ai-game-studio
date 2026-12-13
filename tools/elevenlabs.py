"""Audio avec l'API ElevenLabs (https://elevenlabs.io/docs).

  Effet sonore :
    python tools/elevenlabs.py sfx --agent sound-designer --prompt "..." --duration 1.5 --out game/assets/audio/sfx/saut.mp3 [--influence 0.5] [--force]
  Voix (text-to-speech) :
    python tools/elevenlabs.py voices
    python tools/elevenlabs.py tts --agent sound-designer --text "..." --voice <voice_id> --out game/assets/audio/voice/x.mp3 [--model eleven_multilingual_v2]
  Musique :
    python tools/elevenlabs.py music --agent compositeur --prompt "..." --length 90 --out game/assets/audio/music/x.mp3
  Solde (caractères/crédits utilisés sur la période) :
    python tools/elevenlabs.py balance

Le coût est mesuré par la différence du compteur de l'abonnement avant/après (character_count).
Si l'API a changé, vérifier https://elevenlabs.io/docs/api-reference et adapter les constantes ci-dessous.
"""
import argparse, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common.studio import (StudioError, get_key, http_bytes, http_json, load_config, log_generation, out_path, rel,
                           result, run_main, safe_status)

API = "https://api.elevenlabs.io"
SFX = f"{API}/v1/sound-generation"
TTS = f"{API}/v1/text-to-speech"
MUSIC = f"{API}/v1/music"
VOICES = f"{API}/v1/voices"
SUBSCRIPTION = f"{API}/v1/user/subscription"


def headers(extra=None):
    h = {"xi-api-key": get_key("ELEVENLABS_API_KEY"), "Accept": "audio/mpeg"}
    h.update(extra or {})
    return h


def usage():
    try:
        s = http_json("GET", SUBSCRIPTION, headers({"Accept": "application/json"}))
        return {"used": s.get("character_count"), "limit": s.get("character_limit"), "tier": s.get("tier"),
                "reset_unix": s.get("next_character_count_reset_unix")}
    except StudioError:
        return None


def finish(agent, tool_kind, prompt, out, audio, before, meta):
    out.write_bytes(audio)
    after = usage()
    used = None
    if before and after and before.get("used") is not None and after.get("used") is not None:
        used = after["used"] - before["used"]
    cost = {"elevenlabs_characters": used, "elevenlabs_remaining": (after["limit"] - after["used"]) if after and after.get("limit") is not None else None}
    log_generation("elevenlabs", agent, tool_kind, prompt, [out], cost, meta)
    safe_status(agent, "en_cours", f"Audio prêt : {rel(out)}")
    print(f"Audio : {rel(out)}  ({len(audio) // 1024} Ko)  crédits utilisés : {used}")
    result({"ok": True, "files": [rel(out)], "cost": cost})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sfx")
    s.add_argument("--prompt", required=True)
    s.add_argument("--duration", type=float, default=0)
    s.add_argument("--influence", type=float, default=0.3)
    t = sub.add_parser("tts")
    t.add_argument("--text", required=True)
    t.add_argument("--voice", default="")
    t.add_argument("--model", default="")
    m = sub.add_parser("music")
    m.add_argument("--prompt", required=True)
    m.add_argument("--length", type=int, default=60, help="durée en secondes")
    for p in (s, t, m):
        p.add_argument("--agent", default="")
        p.add_argument("--out", required=True)
        p.add_argument("--force", action="store_true")
    sub.add_parser("voices")
    sub.add_parser("balance")
    a = ap.parse_args()

    if a.cmd == "balance":
        u = usage()
        if not u:
            raise StudioError("Impossible de lire l'abonnement ElevenLabs (clé invalide, ou permission « User read » non cochée).")
        print(f"ElevenLabs : {u['used']} / {u['limit']} crédits utilisés (offre {u['tier']})")
        result({"ok": True, **u})
        return
    if a.cmd == "voices":
        v = http_json("GET", VOICES, headers({"Accept": "application/json"}))
        rows = [{"voice_id": x.get("voice_id"), "name": x.get("name"), "labels": x.get("labels")} for x in v.get("voices", [])]
        for r in rows:
            print(f"{r['voice_id']}  {r['name']:<24} {r['labels']}")
        result({"ok": True, "voices": rows})
        return

    out = out_path(a.out, a.force)
    before = usage()
    cfg = load_config().get("models", {})

    if a.cmd == "sfx":
        body = {"text": a.prompt, "prompt_influence": a.influence}
        if a.duration:
            body["duration_seconds"] = a.duration
        safe_status(a.agent, "attente", "ElevenLabs : génération SFX…")
        audio, _ = http_bytes("POST", SFX, headers(), body)
        finish(a.agent, "sfx", a.prompt, out, audio, before, {"duration": a.duration, "influence": a.influence})
    elif a.cmd == "tts":
        voice = a.voice or cfg.get("elevenlabs_default_voice_id")
        if not voice:
            raise StudioError("Aucune voix : passez --voice <voice_id> (liste : python tools/elevenlabs.py voices)")
        model = a.model or cfg.get("elevenlabs_tts_model", "eleven_multilingual_v2")
        safe_status(a.agent, "attente", "ElevenLabs : synthèse vocale…")
        audio, _ = http_bytes("POST", f"{TTS}/{voice}", headers(), {"text": a.text, "model_id": model})
        finish(a.agent, "tts", a.text, out, audio, before, {"voice": voice, "model": model})
    elif a.cmd == "music":
        safe_status(a.agent, "attente", f"ElevenLabs : composition ({a.length} s)…")
        audio, _ = http_bytes("POST", MUSIC, headers(), {"prompt": a.prompt, "music_length_ms": a.length * 1000}, timeout=600)
        finish(a.agent, "music", a.prompt, out, audio, before, {"length_s": a.length})


if __name__ == "__main__":
    run_main(main)
