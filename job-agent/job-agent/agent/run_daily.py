"""Daily pipeline: collect -> drop already-seen -> AI eligibility -> jobs.json + PDF -> Telegram."""
import json, os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
from collect import collect
from match import match, parse_date
from report import write_json, write_pdf
from notify import telegram

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
profile = json.loads(os.environ["PROFILE_JSON"]) if os.getenv("PROFILE_JSON") else json.load(open("profile.json" if os.path.exists("profile.json") else "profile.example.json"))
sources = json.load(open("sources.json"))
seen_path = "data/seen.json"; os.makedirs("data", exist_ok=True)
seen = set(json.load(open(seen_path))) if os.path.exists(seen_path) else set()

print("Collecting..."); items = collect(profile, sources)
fresh = [i for i in items if i["id"] not in seen]
print(f"{len(items)} found, {len(fresh)} new")
print("Matching..."); judged = set(); good = match(fresh, profile, judged=judged)
seen |= judged; json.dump(sorted(seen), open(seen_path, "w"))

old = json.load(open("docs/jobs.json"))["jobs"] if os.path.exists("docs/jobs.json") else []
today = dt.date.today()
keep = [j for j in old if not (parse_date(j.get("last_date", "") or "") or today) < today]
for j in good: j["found_on"] = today.isoformat()
write_json(good + [j for j in keep if j["id"] not in {g["id"] for g in good}])
pdf = f"docs/reports/Job_Report_{today}.pdf"
if good:
    write_pdf(good, profile["name"], pdf)
lines = [f"{len(good)} new jobs for {profile['name']} ({today:%d %b})"] + [f"- {j.get('post', j['title'])[:70]} | {j.get('org','')[:40]} | last {j.get('last_date','?')}" for j in good[:25]]
telegram("\n".join(lines), pdf if good else None)
print("\n".join(lines))
