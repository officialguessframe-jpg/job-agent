# Job Agent: roz ki naukri updates, apne aap

Yeh app har subah 9 baje (IST) internet par Govt Contract, Govt Exam aur Private/MNC jobs dhundhti hai, aapke profile se eligibility check karti hai, aur:
- `docs/jobs.json` aur PDF report (`docs/reports/`) update karti hai
- Telegram par message aur PDF bhejti hai (optional)
- Web dashboard dikhati hai: Jobs, Live Search, CV Studio (tailored CV PDF), Form Filler (application PDF bharna + signature), Applied tracker

Sab free cloud par chalta hai: GitHub Actions (scheduler), GitHub Pages (dashboard), Google Gemini (AI + Google Search), Groq (backup AI).

---

## Step 1: Free API keys banaiye (10 min)
1. **Gemini key (zaroori):** https://aistudio.google.com/apikey par Google account se login karein, "Create API key" dabaiye, key copy karein.
2. **Groq key (backup, optional):** https://console.groq.com/keys par signup karein, "Create API Key", copy karein.
3. **Telegram (optional, alerts ke liye):**
   - Telegram mein `@BotFather` kholiye, `/newbot` bhejiye, naam dijiye. Jo token mile woh `TELEGRAM_BOT_TOKEN` hai.
   - Apne naye bot ko "Hi" bhejiye. Phir browser mein kholiye: `https://api.telegram.org/bot<TOKEN>/getUpdates` aur `"chat":{"id": ...}` wala number copy karein. Woh `TELEGRAM_CHAT_ID` hai.

## Step 2: GitHub repo banaiye
1. github.com par login, upar right **+ > New repository**.
2. Naam: `job-agent`. **Public** rakhiye (Actions aur Pages free milte hain). Aapka personal data repo mein nahi jata; woh secret mein rahega.
3. "Create repository" > "uploading an existing file" link > is zip ka **saara content** (folders samet) drag karke daaliye > "Commit changes".
   - `.github` folder dikhai na de to: zip kholte waqt hidden files dikhaiye (Windows: View > Hidden items). Ya repo mein **Add file > Create new file** mein naam `.github/workflows/daily.yml` likhkar us file ka content paste karein.

## Step 3: Secrets daaliye
Repo > **Settings > Secrets and variables > Actions > New repository secret**. Yeh banaiye:

| Name | Value |
|---|---|
| `PROFILE_JSON` | aapki profile JSON (pura content, `my_profile_PROFILE_JSON.json` wali file) |
| `GEMINI_API_KEY` | Gemini key |
| `GROQ_API_KEY` | Groq key (optional) |
| `TELEGRAM_BOT_TOKEN` | optional |
| `TELEGRAM_CHAT_ID` | optional |

## Step 4: Permissions aur Dashboard on karein
1. **Settings > Actions > General > Workflow permissions** > "Read and write permissions" > Save.
2. **Settings > Pages** > Source: "Deploy from a branch", Branch: `main`, Folder: `/docs` > Save.
3. 1-2 minute baad dashboard link milega: `https://<aapka-username>.github.io/job-agent/`

## Step 5: Pehli baar chalaiye
**Actions** tab > "Daily job hunt" > **Run workflow**. 3-6 minute mein green tick aayega. Phir dashboard refresh karein. Iske baad yeh roz 9 AM khud chalega (GitHub kabhi-kabhi 5-30 min late chalata hai).

## Step 6: Dashboard setup (ek baar, har device par)
1. Dashboard kholiye > **Settings** tab > Gemini (aur Groq) key daalkar Save > "Test AI".
2. Profile JSON paste karke "Save profile". (Keys aur profile sirf aapke browser mein rehte hain.)

---

## Roz kaise use karein
- **Jobs:** aaj tak ki sab eligible openings, last date ke hisaab se. Filter: type, "Only Yes", search.
- **Live Search:** koi bhi waqt "Search now" dabaiye; Gemini Google Search se abhi ki jobs layega. Extra words jaise `AIIMS walk-in` ya `Power BI Gurugram` likh sakte hain.
- **CV Studio:**
  1. CV PDF upload karein (ek baar). "Update profile from CV" se profile khud ban jata hai.
  2. Kisi job par **Tailor CV** dabaiye (ya job description paste karein) > "Make tailored CV" > text par click karke edit > **Download PDF**.
  3. "Cover letter / email" se application email ban jata hai.
- **Form Filler:**
  - Fillable PDF: upload > **Auto-fill** > check > Download.
  - Normal/scanned govt form: upload > Auto-fill (AI dropdown mein values dega) > dropdown se value chuniye > page par jahan likhna hai wahan click > galat ho to drag ya double-click se hatao.
  - Signature: signature image chuniye, "place signature" tick karein, page par click karein.
  - **Download filled PDF**.
- **Applied:** "Mark applied" se tracker mein aata hai; status badliye (Shortlisted, Interview...).

## Customize
- `sources.json`: naye official pages (`govt_contract`, `govt_exam`, `private_mnc`) aur AI search queries jodiye. Jitne zyada sources, utni zyada coverage.
- Time badalna: `.github/workflows/daily.yml` mein `cron: "30 3 * * *"` (UTC). 9 PM IST ke liye `30 15 * * *`. Din mein do baar: dono lines rakhiye.
- Profile badla: `PROFILE_JSON` secret update karein aur dashboard Settings mein bhi.

## Limits (sach)
- Gemini aur Groq free tiers ki daily request limit hoti hai. Ek din ka run lagbhag 15-30 requests leta hai, jo free tier mein aaram se aata hai. Limit lage to app 30-60 sec ruk kar dobara try karti hai, phir Groq par jati hai. Jo notices us din check na ho payein, woh agle din dobara check hote hain.
- Kuch sarkari sites bot ko block karti hain ya scanned PDF deti hain; un par AI search kaam aata hai.
- AI galti kar sakta hai: apply karne se pehle **official notice zaroor padhiye**. Final submit hamesha aap khud karein.
- LinkedIn/Naukri ko scrape karna unke rules ke khilaf hai; unke liye unka job-alert email on karein.

## Problem aaye to
| Problem | Hal |
|---|---|
| Actions red cross | Actions > run kholiye > red step padhiye. Aksar secret ka naam galat ya `PROFILE_JSON` mein JSON galat hota hai |
| "Permission denied" push par | Step 4.1 dobara karein |
| Dashboard 404 | Pages `/docs` folder par set hai? 2 min wait karein |
| "Add Gemini key" error | Dashboard Settings mein key daalkar Save |
| Gemini model error | Settings mein model naam badaliye (jaise `gemini-2.0-flash`), aur repo Settings > Secrets and variables > Actions > Variables mein `GEMINI_MODEL` banaiye |
| Tests fail | `python -m pytest -q tests` chalaiye; error line batayegi |

## Laptop par chalana (optional)
```bash
pip install -r requirements.txt pytest
python -m pytest -q tests
set GEMINI_API_KEY=your_key        # Mac/Linux: export GEMINI_API_KEY=your_key
copy profile.example.json profile.json   # phir apni details bhariye
python agent/run_daily.py
```

## Folder map
```
agent/llm.py        Gemini + Groq wrapper (retry, fallback, JSON parsing)
agent/collect.py    Official site scraper + AI web search
agent/match.py      Age/date rules + AI eligibility check
agent/report.py     jobs.json + PDF report
agent/notify.py     Telegram alert
agent/run_daily.py  Pura daily pipeline
docs/index.html     Dashboard (Jobs, Live Search, CV Studio, Form Filler, Tracker)
sources.json        Kahan se jobs dhundhni hain
tests/              26 automatic tests (har run se pehle chalte hain)
```
