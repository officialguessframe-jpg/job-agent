"""Write docs/jobs.json (for the dashboard) and output/Job_Report_<date>.pdf."""
import json, datetime as dt, os
from xml.sax.saxutils import escape as X
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm

LABEL = {"govt_contract": "Govt Contract", "govt_exam": "Govt Exam", "private_mnc": "Private / MNC"}


def write_json(all_jobs, path="docs/jobs.json"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump({"updated": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "jobs": all_jobs}, open(path, "w"), ensure_ascii=False, indent=1)


def write_pdf(new_jobs, name, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ss = getSampleStyleSheet(); c = ParagraphStyle("c", parent=ss["BodyText"], fontSize=7.8, leading=9.5)
    s = [Paragraph(f"Job Report for {name} - {dt.date.today():%d %b %Y}", ss["Title"]),
         Paragraph(f"{len(new_jobs)} new eligible openings, sorted by last date.", ss["BodyText"]), Spacer(1, 6)]
    for kind in LABEL:
        rows = [j for j in new_jobs if j["type"] == kind]
        if not rows: continue
        s.append(Paragraph(LABEL[kind], ss["Heading2"]))
        data = [["Post / Org", "Salary", "Last date", "Fit", "Why", "Apply"]]
        for j in rows:
            data.append([Paragraph(f"<b>{X(str(j.get('post', j['title'])))}</b><br/>{X(str(j.get('org','')))}", c), Paragraph(X(str(j.get("salary", ""))), c),
                         Paragraph(X(str(j.get("last_date", ""))), c), Paragraph(f"{j.get('eligible','')} ({j.get('score','')})", c),
                         Paragraph(X(str(j.get("reason", ""))), c),
                         Paragraph(f'<link href="{X(str(j.get("link","")))}" color="blue">{X(str(j.get("how_to_apply",""))[:120]) or "Notice"}</link>', c)])
        t = Table(data, colWidths=[60*mm, 28*mm, 22*mm, 18*mm, 70*mm, 70*mm], repeatRows=1)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .4, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b57")),
                               ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTSIZE", (0, 0), (-1, 0), 8), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        s += [t, Spacer(1, 8)]
    SimpleDocTemplate(path, pagesize=landscape(A4), leftMargin=10*mm, rightMargin=10*mm, topMargin=10*mm, bottomMargin=10*mm).build(s)
