"""Check each new notice against the profile: hard rules in code, judgement by AI."""
import json, datetime as dt, re
from llm import ask

RELAX = {"SC": 5, "ST": 5, "OBC": 3, "General": 0, "EWS": 0}


def age_on(dob, on=None):
    d = dt.date.fromisoformat(dob); on = on or dt.date.today()
    return on.year - d.year - ((on.month, on.day) < (d.month, d.day))


def parse_date(s):
    for f in ("%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y", "%d %b %Y", "%d %B %Y", "%Y-%m-%d"):
        try: return dt.datetime.strptime(s.strip(), f).date()
        except Exception: pass
    return None


def judge(batch, profile):
    prof = {k: profile[k] for k in ("dob", "gender", "category", "education", "experience", "skills", "target_roles", "preferred_locations")}
    prompt = f"""You screen job notices for one candidate. Be strict and factual; never assume facts not in the notice.
Candidate profile JSON: {json.dumps(prof)}
Age today: {age_on(profile['dob'])}. Category relaxation in years: {RELAX.get(profile['category'],0)}.
For EACH notice below return one JSON object with keys:
id, eligible ("yes"|"likely"|"no"), score (0-100 fit for this candidate), post, org, salary, last_date (DD-MM-YYYY or ""),
location, how_to_apply, reason (one short line: why eligible or why not).
Mark "no" if location is outside the candidate's preferred locations (except all-India exams), if a required degree/experience is missing,
or if the age limit (with relaxation) is crossed. Reply ONLY with a JSON array.
Notices: {json.dumps(batch, ensure_ascii=False)}"""
    res, _ = ask(prompt)
    return res or []


def match(items, profile, batch_size=10, judged=None):
    """judged: optional set that receives ids the AI actually checked (failed batches are retried next run)."""
    results = []
    for i in range(0, len(items), batch_size):
        batch = [{k: v for k, v in it.items() if k not in ("grounding",)} for it in items[i:i + batch_size]]
        try:
            verdicts = judge(batch, profile)
            if judged is not None and verdicts:
                judged |= {b["id"] for b in batch}
            for r in verdicts:
                src = next((x for x in items if x["id"] == r.get("id")), None)
                if not src: continue
                merged = {**src, **{k: v for k, v in r.items() if v not in (None, "")}}
                d = parse_date(merged.get("last_date", "") or "")
                if d and d < dt.date.today():
                    continue
                results.append(merged)
        except Exception as e:
            print("  judge failed:", e)
    results = [r for r in results if r.get("eligible") in ("yes", "likely")]
    results.sort(key=lambda r: (parse_date(r.get("last_date", "") or "") or dt.date(2100, 1, 1), -int(r.get("score", 0) or 0)))
    return results
