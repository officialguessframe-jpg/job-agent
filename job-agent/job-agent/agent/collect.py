"""Collect fresh job notices: (1) scrape official pages, (2) AI web search via Gemini grounding."""
import json, hashlib, re, time, datetime as dt
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup
from llm import ask

UA = {"User-Agent": "Mozilla/5.0 (JobAgent personal use)"}
KEYS = re.compile(r"recruit|vacanc|advertis|walk.?in|young professional|project (assistant|associate|technical)|"
                  r"data entry|consultant|engagement|contract|notification|apply|exam|interview|post of", re.I)
SKIP = re.compile(r"result|answer key|admit card|corrigendum|tender|rti|archive", re.I)


def uid(*parts):
    return hashlib.sha1("|".join(p.strip().lower() for p in parts if p).encode()).hexdigest()[:16]


def scrape(src, kind):
    out = []
    try:
        r = requests.get(src["url"], headers=UA, timeout=40, verify=False)
        soup = BeautifulSoup(r.text, "html.parser")
    except Exception as e:
        print("  !", src["name"], e); return out
    for a in soup.find_all("a", href=True):
        text = " ".join(a.get_text(" ").split())
        row = a.find_parent(["tr", "li", "p", "div"])
        ctx = " ".join(row.get_text(" ").split())[:400] if row else text
        link = urljoin(src["url"], a["href"])
        if len(ctx) < 30 or link.rstrip("/") == src["url"].rstrip("/") or link.startswith(("mailto:", "javascript:")):
            continue
        if not KEYS.search(ctx) or SKIP.search(ctx):
            continue
        dates = re.findall(r"\b\d{1,2}[-./ ](?:\d{1,2}|[A-Za-z]{3,9})[-./ ]\d{2,4}\b", ctx)
        out.append({"id": uid(link), "type": kind, "org": src["name"], "title": ctx[:240],
                    "link": link, "dates_seen": dates[:3], "via": "scrape"})
    uniq = list({o["id"]: o for o in out}.values())[:25]  # newest notices are listed first on most sites
    print(f"  {src['name']}: {len(uniq)} links")
    return uniq


def ai_search(query, kind, profile):
    prompt = f"""You are a meticulous Indian job researcher. Search the web now for: {query}
Today is {dt.date.today():%d %b %Y}. Only include openings whose last date is today or later.
Candidate: {profile['education'][2]['degree']}, pursuing {profile['education'][3]['degree']}, category {profile['category']}, DOB {profile['dob']}, city {profile['city']}.
Return ONLY a JSON array (max 12 items) of objects with keys:
org, post, salary, qualification, age_limit, last_date (DD-MM-YYYY or ""), how_to_apply, link (official notice or official careers URL if found, else best source URL).
Never invent values; use "" when unknown."""
    data, sources = ask(prompt, search=True)
    out = []
    for j in data or []:
        if not isinstance(j, dict) or not j.get("post"):
            continue
        j.update({"id": uid(j.get("org", ""), j.get("post", ""), j.get("last_date", "")), "type": kind,
                  "title": f"{j.get('post')} - {j.get('org')}", "via": "ai_search", "grounding": sources[:5]})
        out.append(j)
    print(f"  AI search [{kind}] '{query[:50]}...': {len(out)}")
    return out


def collect(profile, sources):
    requests.packages.urllib3.disable_warnings()
    items = []
    for kind in ("govt_contract", "govt_exam", "private_mnc"):
        for s in sources.get(kind, []):
            items += scrape(s, kind); time.sleep(2)
        for q in sources.get("ai_search_queries", {}).get(kind, []):
            try:
                items += ai_search(q, kind, profile)
            except Exception as e:
                print("  AI search failed:", e)
            time.sleep(5)
    seen, uniq = set(), []
    for it in items:
        if it["id"] not in seen:
            seen.add(it["id"]); uniq.append(it)
    return uniq
