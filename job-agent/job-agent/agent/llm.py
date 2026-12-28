"""Free cloud AI wrapper: Gemini (with Google Search grounding) first, Groq as fallback."""
import os, json, re, time, requests

GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL") or "gemini-2.5-flash"
GROQ_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL") or "llama-3.3-70b-versatile"


def _extract_json(text):
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    for opener, closer in (("[", "]"), ("{", "}")):
        i, j = text.find(opener), text.rfind(closer)
        if i != -1 and j > i:
            try:
                return json.loads(text[i:j + 1])
            except Exception:
                pass
    return None


def gemini(prompt, search=False, retries=3):
    if not GEMINI_KEY:
        raise RuntimeError("GEMINI_API_KEY missing")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_KEY}"
    body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.2}}
    if search:
        body["tools"] = [{"google_search": {}}]
    for a in range(retries):
        r = requests.post(url, json=body, timeout=120)
        if r.status_code == 429:  # free-tier rate limit: wait and retry
            time.sleep(30 * (a + 1)); continue
        r.raise_for_status()
        cand = r.json()["candidates"][0]
        text = "".join(p.get("text", "") for p in cand["content"]["parts"])
        sources = [c["web"]["uri"] for c in cand.get("groundingMetadata", {}).get("groundingChunks", []) if "web" in c]
        return text, sources
    raise RuntimeError("Gemini rate-limited")


def groq(prompt, retries=3):
    if not GROQ_KEY:
        raise RuntimeError("GROQ_API_KEY missing")
    for a in range(retries):
        r = requests.post("https://api.groq.com/openai/v1/chat/completions",
                          headers={"Authorization": f"Bearer {GROQ_KEY}"},
                          json={"model": GROQ_MODEL, "temperature": 0.2,
                                "messages": [{"role": "user", "content": prompt}]}, timeout=120)
        if r.status_code == 429:
            time.sleep(20 * (a + 1)); continue
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    raise RuntimeError("Groq rate-limited")


def ask(prompt, search=False, want_json=True):
    """Ask any available free model. Returns (parsed_or_text, sources)."""
    try:
        text, src = gemini(prompt, search=search)
    except Exception as e:
        print("  Gemini failed:", e, "-> Groq")
        if search:
            return (None if want_json else ""), []  # Groq cannot search the web
        text, src = groq(prompt), []
    return (_extract_json(text) if want_json else text), src
