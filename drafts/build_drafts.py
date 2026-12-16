#!/usr/bin/env python3
"""Build DRAFT CodeGuard report (DOCX) + review PPT (PPTX) from real results.
Source of truth: results/demo_results.json + results/screenshots/
DRAFT: standard academic mini-project format. Restyle to the user's sample
report/PPT format when those samples arrive. Placeholders in [brackets].
"""
import json, pathlib
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from pptx import Presentation
from pptx.util import Inches as PI, Pt as PPt
from pptx.dml.color import RGBColor as PRGB
from pptx.enum.text import PP_ALIGN

BASE = pathlib.Path.home() / "workspace/goals/codeguard-self-hosted-github-error-fix-bot/files/codeguard"
DATA = json.loads((BASE / "results/demo_results.json").read_text())
SHOTS = BASE / "results/screenshots"
OUT = BASE / "drafts"
OUT.mkdir(exist_ok=True)
(OUT / "report").mkdir(exist_ok=True)
(OUT / "presentation").mkdir(exist_ok=True)

EVAL = DATA["eval"]; HEALTH = DATA["health"]; ACTIONS = DATA["actions"]
FINDINGS = DATA["findings"]
# findings in rule order
FINDINGS_SORTED = sorted(FINDINGS, key=lambda f: f["rule_id"])
SEV = HEALTH["by_severity"]

def findings_table_rows():
    return [(f["rule_id"], f["rule_name"], f["file"].split("/")[-1], str(f["line"]),
             f["severity"], f"{f['confidence']:.2f}", f["action"].replace("_", " "),
             f["message"]) for f in FINDINGS_SORTED]

# ---------------- REPORT (DOCX) ----------------
doc = Document()
style = doc.styles["Normal"]
style.font.name = "Calibri"; style.font.size = Pt(11)
for i, sz in [(1, 16), (2, 13), (3, 12)]:
    h = doc.styles[f"Heading {i}"]; h.font.size = Pt(sz); h.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)

def p(text, bold=False, size=None, align=None, italic=False):
    par = doc.add_paragraph()
    run = par.add_run(text); run.bold = bold; run.italic = italic
    if size: run.font.size = Pt(size)
    if align: par.alignment = align
    return par

def bullet(text, bold_prefix=""):
    par = doc.add_paragraph(style="List Bullet")
    if bold_prefix:
        r = par.add_run(bold_prefix); r.bold = True
    par.add_run(text)
    return par

def table(headers, rows):
    t = doc.add_table(rows=1, cols=len(headers)); t.style = "Light Grid Accent 1"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(headers):
        c = t.rows[0].cells[j]; c.text = ""
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(9)
    for row in rows:
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].text = ""
            r = cells[j].paragraphs[0].add_run(str(v)); r.font.size = Pt(9)
    return t

# Cover
p("DRAFT — pending sample report format", bold=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
p("CodeGuard", bold=True, size=26, align=WD_ALIGN_PARAGRAPH.CENTER)
p("A Self-Improving Coding AI Agent", bold=True, size=18, align=WD_ALIGN_PARAGRAPH.CENTER)
p("Self-hosted GitHub bot that finds errors in repo code, fixes the confident ones,\nand learns from feedback — your code never leaves your infrastructure", size=11, align=WD_ALIGN_PARAGRAPH.CENTER)
p("Academic Mini-Project Report", bold=True, size=13, align=WD_ALIGN_PARAGRAPH.CENTER)
p("[Your Name]  •  [College / Department]  •  [Semester / Year]", align=WD_ALIGN_PARAGRAPH.CENTER)
p("Guide: [Guide Name]", align=WD_ALIGN_PARAGRAPH.CENTER)
p("November 2026", align=WD_ALIGN_PARAGRAPH.CENTER)
p("Placeholders in [brackets] still need your name, college/department, guide name and semester. "
  "This draft uses a standard mini-project structure; it will be restyled to match your sample report exactly once you share it.", italic=True, size=10)
doc.add_page_break()

doc.add_heading("Abstract", 1)
p("CodeGuard is a self-hosted, open-source GitHub bot that scans Python repositories, finds errors, "
  "fixes the ones it is confident about, notifies a human about borderline cases, and silently logs the rest — "
  "then learns from accept/reject feedback so its precision improves over time. It combines deterministic "
  "AST-based static rules (tier 1) with an LLM review (tier 2), local RAG retrieval over the repository's own "
  "code and git history, and a LangGraph agent workflow (ingest → detect → retrieve_rag → triage → fix → verify → act → learn). "
  "Confidence is calibrated: ≥ 0.85 auto-fix, 0.60–0.84 notify, < 0.60 log only. "
  "On a seeded buggy repository with 12 known bugs, CodeGuard found all 12 (precision 1.00, recall 1.00, F1 1.00), "
  "auto-fixed 10 and notified on 2, and all 10 applied fixes compiled. The 18-test suite passed 18/18. "
  "The LLM is configured as local Ollama Code Llama; the runs reported here used the labelled rule-based fallback "
  "because Ollama was not reachable in the build sandbox — that limitation is stated wherever the results appear, "
  "and the 1.00 scores apply to the seeded 12-bug repo only, not to arbitrary code.")

doc.add_heading("Contents", 1)
for item in ["1. Introduction", "2. Problem Statement and Objectives", "3. Literature Survey / Existing Systems",
             "4. System Analysis and Requirements", "5. System Design and Architecture", "5.1 Workflow",
             "6. Implementation",
             "7. Testing and Evaluation", "8. Results and Discussion", "9. Learning Loop",
             "10. Limitations and Future Work", "11. Conclusion", "References", "Appendix A — How to Run", "Appendix B — All 12 Findings"]:
    p(item)

doc.add_heading("List of Figures and Tables", 1)
bullet("Figure 0 — CodeGuard workflow (results/workflow_diagram.png) — trigger, 8 LangGraph steps, feedback loop, nightly eval gate")
bullet("Figure 1 — CLI scan screenshot (results/screenshots/01_cli_scan.png)")
bullet("Figure 2 — Full demo run (02_demo_run.png)")
bullet("Figure 3 — Test suite: 18 passed (03_pytest.png)")
bullet("Figure 4 — Evaluation metrics chart (04_eval_metrics.png)")
bullet("Figure 5 — Learning loop: CG004 precision 1.00 → 0.50 (05_learning_loop.png)")
bullet("Table 1 — Detection rules (CG001–CG012)")
bullet("Table 2 — All 12 findings on the seeded repo")

doc.add_heading("1. Introduction", 1)
p("Code review catches bugs, but human review is slow and SaaS reviewers such as CodeRabbit send a team's code "
  "to a third-party service. CodeGuard is the self-hosted alternative: the same review-and-fix loop, running "
  "entirely on the user's own machine, with a local LLM (Ollama Code Llama), a local vector store (ChromaDB), "
  "and a local database (SQLite). Nothing leaves the infrastructure.")
p("What makes it a self-improving agent rather than a linter is the feedback loop: every accept or reject is "
  "stored, per-rule precision is recomputed, and that precision scales the rule's future confidence — so a rule "
  "the user keeps rejecting stops auto-fixing. The headline metric is precision over feedback rounds, and a "
  "nightly evaluation harness gates all changes: any prompt, model or threshold change that drops precision "
  "below the last good run is blocked.")

doc.add_heading("2. Problem Statement and Objectives", 1)
p("Problem: errors such as undefined names, mutable default arguments, SQL string concatenation, hardcoded "
  "secrets and eval() on untrusted input reach repositories because review is manual, inconsistent, or outsourced "
  "to a cloud service the team does not control.")
bullet("Detect common Python errors automatically, with high precision and few false positives.", bold_prefix="Objective 1 — ")
bullet("Fix high-confidence errors automatically as pull requests, and surface medium-confidence ones for a human.", bold_prefix="Objective 2 — ")
bullet("Keep all code, prompts and data on the user's own machine.", bold_prefix="Objective 3 — ")
bullet("Learn from accept/reject feedback so precision improves over feedback rounds.", bold_prefix="Objective 4 — ")
bullet("Make every claim testable: a seeded repo with known ground truth, and an eval harness that gates changes.", bold_prefix="Objective 5 — ")

doc.add_heading("3. Literature Survey / Existing Systems", 1)
p("SaaS code reviewers (e.g. CodeRabbit) offer LLM review as a hosted service: code is uploaded, reviewed in the "
  "cloud, and comments are posted back. They are convenient, but the code leaves the team's infrastructure and the "
  "review logic cannot be inspected or run offline. Static analysers (linters, AST checkers) are fast and precise "
  "on known patterns but cannot explain a finding, propose a context-aware fix, or learn from feedback. "
  "CodeGuard combines the two: deterministic AST rules for speed and precision, an LLM for confirmation and fixes, "
  "RAG for repository-specific context, and a learning loop so the system improves from the team's own decisions. "
  "The gap it fills is a self-hosted, inspectable, learning reviewer — not a hosted black box, and not a static linter.")

doc.add_heading("4. System Analysis and Requirements", 1)
p("Functional requirements: scan a local repo or a GitHub push/PR; detect errors; retrieve relevant code context; "
  "propose and verify fixes; act by confidence (auto-fix / notify / log); record feedback; report repo health.")
p("Non-functional requirements: self-hosted (no code leaves the machine); offline-capable demo (rule-based LLM "
  "fallback when no LLM is reachable); deterministic where it matters (verify by compiling and running tests "
  "before shipping a fix); explainable (every finding carries rule, severity, confidence, snippet and suggested fix).")
p("Stack: Python 3.12, LangGraph + LangChain Core, Ollama (codellama) with a pluggable LLMProvider and an OpenAI "
  "option, ChromaDB (local hashed embeddings) with a TF-IDF fallback, FastAPI + Streamlit, SQLite, GitPython / git CLI, "
  "Docker + docker-compose, pytest.")

doc.add_heading("5. System Design and Architecture", 1)
p("End-to-end flow: Repo (Git) → Ingest → Detect (AST + LLM) → RAG context → Dedup / Triage → Fix → Verify "
  "(compile + tests) → Act (≥0.85 auto-fix PR | 0.60–0.84 notify | <0.60 log) → Feedback → Learning loop → updated confidence. "
  "The LangGraph StateGraph carries repo_path, files, findings, rag_context, fixes, verified, actions and feedback "
  "through nodes ingest → detect → retrieve_rag → triage → fix → verify → act → learn. Verify is a straight "
  "pass to act, not a loop back: if a fixed file fails to compile, verify marks it fix_failed and downgrades "
  "the finding to notify instead of shipping a broken fix (src/codeguard/graph.py, verify → act).")

doc.add_heading("5.1 Workflow", 2)
p("The workflow below is the exact LangGraph flow in the built app (Figure 0). It is triggered by a GitHub "
  "push / PR, a CLI scan (python cli.py scan <repo>), or a local run (python run_demo.py).")
doc.add_picture(str(BASE / "results/workflow_diagram.png"), width=Inches(5.0))
p("Figure 0 — CodeGuard workflow: trigger, the 8 LangGraph steps, the feedback loop back to triage, and the "
  "separate nightly eval harness (scripts/eval.py), which gates changes if precision or recall drops below 0.80.",
  italic=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
table(["Step", "What happens", "Gate / output"],
      [("Trigger", "GitHub push / PR, CLI scan, or local folder", "Starts a run"),
       ("1. Ingest", "Collect .py files, parse with ast, record file / function / line numbers", "Parsed repo"),
       ("2. Detect", "12 deterministic AST rules CG001–CG012, then dedup identical findings", "Findings, no LLM yet"),
       ("3. Retrieve (RAG)", "ChromaDB: top-2 similar past fixes per finding", "Context for the LLM"),
       ("4. Triage (LLM)", "Ollama Code Llama reviews finding + RAG context, proposes a fix, adjusts confidence", "≥0.85 auto-fix / 0.60–0.84 notify / <0.60 log"),
       ("5. Fix", "Patch applied on a temp copy only; the original repo is never edited directly", "Fixed copy"),
       ("6. Verify", "Fixed file must compile; a failure marks the finding fix_failed", "Fail → downgraded to notify"),
       ("7. Act", "Auto-fix → PR / apply fix; notify → notifications.log; log → codeguard.log", "Calibrated action taken"),
       ("8. Learn + Store", "Findings and health score saved to SQLite; accept / reject feedback recalibrates per-rule confidence", "Precision over feedback rounds"),
       ("Nightly eval", "scripts/eval.py re-runs the seeded repo (separate loop)", "Blocks changes if P / R < 0.80")])
p("The seven modules are: (1) Trigger / Ingestion — webhook on push/PR or CLI scan of a local repo; walks Python "
  "files, parses with ast, collects git log/blame. (2) Two-tier Detection — deterministic AST rules first, LLM "
  "review only on candidates. (3) Dedup + Triage — duplicate findings collapse; confidence = base rule confidence × "
  "LLM agreement × learned rule precision. (4) Calibrated Action — the ≥0.85 / 0.60–0.84 / <0.60 routing. "
  "(5) Root-cause Attribution — git log -S / blame finds when buggy lines were introduced and which past fix touched "
  "similar code, fed back as RAG context. (6) Learning Loop — accept/reject stored in SQLite; per-rule precision "
  "recalibrates confidence. (7) Repo-health Analytics — findings by severity/rule, health score, precision/recall, "
  "trend over time, shown in the Streamlit dashboard.")
p("RAG: repo files are chunked by function/class, embedded locally and stored in ChromaDB. At fix time the top-2 "
  "similar past fixes are retrieved as context for the LLM (src/codeguard/graph.py: retrieve_rag calls "
  "index.retrieve(query, k=2)). The LLM never receives the whole repo, only those chunks.")

doc.add_heading("6. Implementation", 1)
p("The codebase lives in codeguard/ (src/codeguard/: config, ingestion, detection, rag, graph, fixer, action, "
  "learning, analytics, eval; api/main.py; app.py (Streamlit); cli.py; run_demo.py; sample_repos/buggy_calc/; tests/). "
  "Detection rules CG001–CG012 are listed in Table 1.")
table(["Rule", "What it finds", "Severity", "Base confidence"],
      [("CG001","undefined name","high","0.93"),("CG002","unused import","low","0.95"),
       ("CG003","unused variable","low","0.80"),("CG004","mutable default argument","high","0.92"),
       ("CG005","bare except:","medium","0.90"),("CG006","division by literal zero","critical","0.98"),
       ("CG007","SQL by string concatenation","critical","0.86"),("CG008","hardcoded secret","critical","0.90"),
       ("CG009","file opened, never closed","medium","0.85"),("CG010","eval() on untrusted input","high","0.88"),
       ("CG011","broad except Exception:","medium","0.70"),("CG012","os.system() shell call","high","0.87")])
p("Fixes are applied to a copy, verified by compiling the fixed files, and only then committed on a "
  "codeguard/fix-<rule>-<file> branch. The demo used the rule-based LLM fallback, labelled as such in every output, "
  "because Ollama was not reachable in the build sandbox; the configured LLM remains Ollama Code Llama.")

doc.add_heading("7. Testing and Evaluation", 1)
p("Unit/integration tests: 18 pytest tests, 18 passed (Figure 3). Evaluation: a seeded repository "
  "(sample_repos/buggy_calc: calc.py, db.py, utils.py — 76 lines) with 12 known bugs as ground truth. "
  "Metrics are precision, recall and F1 against that ground truth, plus fix-verification rate (fixed files compile). "
  "The eval harness gates changes: precision and recall must stay ≥ 0.80 or the change is blocked.")

doc.add_heading("8. Results and Discussion", 1)
p(f"CodeGuard found {EVAL['tp']} of {EVAL['total_ground_truth']} known bugs, with {EVAL['fp']} false positives and "
  f"{EVAL['fn']} missed: precision {EVAL['precision']:.2f}, recall {EVAL['recall']:.2f}, F1 {EVAL['f1']:.2f}. "
  f"Actions: {ACTIONS['auto_fix']} auto-fix, {ACTIONS['notify']} notify, {ACTIONS['log']} log. "
  f"All {len(DATA['fixes_applied'])} applied fixes compiled (calc.py and db.py). "
  f"Findings by severity: critical {SEV['critical']}, high {SEV['high']}, medium {SEV['medium']}, low {SEV['low']}.")
for img, cap in [("01_cli_scan.png","Figure 1 — CLI scan: all 12 findings with rule, severity, confidence and action."),
                 ("02_demo_run.png","Figure 2 — Full demo run (run_demo.py)."),
                 ("03_pytest.png","Figure 3 — Test suite: 18 passed."),
                 ("04_eval_metrics.png","Figure 4 — Evaluation metrics: precision / recall / F1 1.00, findings by severity, actions.")]:
    path = SHOTS / img
    if path.exists():
        p(cap, bold=True, size=10)
        doc.add_picture(str(path), width=Inches(6.0))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
p("Discussion: the 1.00 scores are on the seeded 12-bug repo, where every bug is a known rule pattern — they show "
  "the pipeline works end to end (detect → fix → verify → act), not that it scores 1.00 on arbitrary code. "
  "The two notify cases (CG003 unused variable, confidence 0.80; CG011 broad except, 0.70) are the honest middle: "
  "the system declines to auto-fix what it is not sure about, which is exactly what calibrated action is for.")

doc.add_heading("9. Learning Loop", 1)
p("Feedback is given with: python cli.py feedback --rule CG004 --verdict accept (or reject). Each verdict updates "
  "that rule's precision (accepted / (accepted + rejected)) in SQLite, and the next run scales the rule's confidence "
  "by it. Figure 5 shows the mechanism working: CG004 precision fell from 1.00 to 0.50 after one accept and one reject.")
path = SHOTS / "05_learning_loop.png"
if path.exists():
    p("Figure 5 — Learning loop: CG004 precision 1.00 → 0.50 after accept then reject.", bold=True, size=10)
    doc.add_picture(str(path), width=Inches(6.0))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

doc.add_heading("10. Limitations and Future Work", 1)
bullet("The runs reported here used the rule-based fallback, not Code Llama — re-run with ollama pull codellama && ollama serve for a real-LLM result.")
bullet("Docker files are included but Docker could not be verified in the build sandbox (no Docker on that machine).")
bullet("The Streamlit dashboard and FastAPI API were verified live (HTTP 200, /health → {\"status\": \"ok\"}), but no browser photo of the dashboard was possible in the sandbox; take it on your own machine with streamlit run app.py.")
bullet("Scores of 1.00 are on the seeded repo only; evaluation on larger, real repositories is the next step.")
bullet("Future work: bug-DNA prediction — mining git history for past bug-fix patterns to warn before bugs ship; "
         "GitHub webhook deployment; PostgreSQL + pgvector as the production store; more detection rules and languages.")

doc.add_heading("11. Conclusion", 1)
p("CodeGuard delivers a working, self-hosted, self-improving code-review agent: 12/12 bugs found on the seeded repo, "
  "10 auto-fixed and verified by compilation, 2 notified, 0 false positives, 18/18 tests passing, and a learning loop "
  "that demonstrably recalibrates rule confidence from feedback. It keeps code on the user's own machine while "
  "giving the team an LLM-assisted reviewer that gets more precise the more it is used.")

doc.add_heading("References", 1)
for ref in ["CodeGuard repository and README (this project), including results/demo_results.json and results/eval_report.md.",
            "LangGraph / LangChain documentation — agent StateGraph workflows.",
            "Ollama documentation — local LLM serving (codellama).",
            "ChromaDB documentation — local vector storage.",
            "CodeRabbit (SaaS code reviewer) — the hosted system CodeGuard is positioned against.",
            "[Add your college's prescribed references / sample-report bibliography here once the sample is shared.]"]:
    bullet(ref)

doc.add_heading("Appendix A — How to Run", 1)
for cmd in ["python run_demo.py  — one-command demo (scan + fix a copy + eval, writes results/)",
            "python cli.py scan sample_repos/buggy_calc",
            "python cli.py feedback --rule CG004 --verdict accept",
            "python cli.py eval  — eval harness (gate: precision ≥ 0.80, recall ≥ 0.80)",
            "uvicorn api.main:app  — API (GET /health → {\"status\": \"ok\"})",
            "streamlit run app.py  — dashboard",
            "ollama pull codellama && ollama serve  — then re-run for a real Code Llama run"]:
    bullet(cmd)

doc.add_heading("Appendix B — All 12 Findings", 1)
table(["Rule", "Name", "File", "Line", "Severity", "Conf.", "Action", "Message"],
      findings_table_rows())
p("Source: results/demo_results.json (generated 2026-11-14). LLM provider in these runs: rulebased (fallback — no Ollama/OpenAI reachable). RAG backend: Chroma (local hashed embeddings).", italic=True, size=10)

report_path = OUT / "report" / "DRAFT_CodeGuard_Project_Report.docx"
doc.save(report_path)
print("report:", report_path)

# ---------------- PPT (PPTX) ----------------
prs = Presentation()
prs.slide_width = PI(13.333); prs.slide_height = PI(7.5)
BLANK = prs.slide_layouts[6]
NAVY = PRGB(0x1F, 0x3A, 0x5F); TEAL = PRGB(0x0E, 0x7A, 0x6B); GREY = PRGB(0x44, 0x44, 0x44)
def slide(title, bullets, notes="", image=None, image_h=4.2):
    s = prs.slides.add_slide(BLANK)
    tx = s.shapes.add_textbox(PI(0.6), PI(0.3), PI(12.1), PI(0.9)).text_frame
    tx.word_wrap = True
    r = tx.paragraphs[0].add_run(); r.text = title; r.font.size = PPt(30); r.font.bold = True; r.font.color.rgb = NAVY
    top = 1.3
    if image and (SHOTS / image).exists():
        s.shapes.add_picture(str(SHOTS / image), PI(0.6), PI(top), height=PI(image_h))
        top = top + image_h + 0.2
    tb = s.shapes.add_textbox(PI(0.6), PI(top), PI(12.1), PI(7.5 - top - 0.4)).text_frame
    tb.word_wrap = True
    for i, b in enumerate(bullets):
        para = tb.paragraphs[0] if i == 0 else tb.add_paragraph()
        para.space_after = PPt(10); para.level = 0
        run = para.add_run(); run.text = "•  " + b; run.font.size = PPt(18); run.font.color.rgb = GREY
    if notes:
        s.notes_slide.placeholders[1].text = notes
    return s

def title_slide():
    s = prs.slides.add_slide(BLANK)
    tx = s.shapes.add_textbox(PI(0.6), PI(1.2), PI(12.1), PI(3.2)).text_frame; tx.word_wrap = True
    r = tx.paragraphs[0].add_run(); r.text = "CodeGuard"; r.font.size = PPt(54); r.font.bold = True; r.font.color.rgb = NAVY
    p2 = tx.add_paragraph(); r = p2.add_run(); r.text = "A Self-Improving Coding AI Agent"; r.font.size = PPt(30); r.font.color.rgb = TEAL
    p3 = tx.add_paragraph(); r = p3.add_run(); r.text = "Self-hosted GitHub bot  •  Your code never leaves your infrastructure"; r.font.size = PPt(20); r.font.color.rgb = GREY
    tb = s.shapes.add_textbox(PI(0.6), PI(4.8), PI(12.1), PI(1.6)).text_frame; tb.word_wrap = True
    r = tb.paragraphs[0].add_run(); r.text = "Academic Mini-Project — Review Presentation  •  [Your Name]  •  [College / Department]  •  Guide: [Guide Name]  •  November 2026"; r.font.size = PPt(16); r.font.color.rgb = GREY
    r = tb.add_paragraph().add_run(); r.text = "DRAFT — restyle to your sample PPT format once you share it."; r.font.size = PPt(14); r.font.italic = True; r.font.color.rgb = GREY
    s.notes_slide.placeholders[1].text = "One line: a bot that finds errors, fixes the confident ones, and learns from your feedback — all on your own machine."

title_slide()
slide("The problem", [
  "Code review is slow, manual and inconsistent — bugs like undefined names, SQL injection and hardcoded secrets slip through.",
  "SaaS reviewers (e.g. CodeRabbit) fix the speed problem but send your code to a third party.",
  "Static linters are fast but can't explain, fix in context, or learn from feedback.",
  "We need a reviewer that is fast, explainable, self-hosted — and gets better the more you use it.",
], notes="Start with the pain, then the privacy trade-off. CodeRabbit is the reference point, not the enemy.")
slide("Objectives", [
  "1. Detect common Python errors automatically, with high precision.",
  "2. Auto-fix high-confidence errors as PRs; notify a human on borderline ones.",
  "3. Keep all code, prompts and data on the user's own machine.",
  "4. Learn from accept / reject feedback — headline metric: precision over feedback rounds.",
  "5. Make every claim testable with a seeded repo and an eval harness that gates changes.",
])
slide("Existing systems — the gap", [
  "SaaS LLM reviewers: convenient, hosted, code leaves your infrastructure, logic is a black box.",
  "Static analysers / linters: fast and precise on known patterns, no explanation, no fix, no learning.",
  "CodeGuard fills the gap: deterministic rules + LLM review + local RAG + a learning loop, fully self-hosted.",
])
slide("Proposed system — at a glance", [
  "Repo (Git) → Ingest → Detect (AST + LLM) → RAG context → Dedup / Triage → Fix → Verify → Act → Learn",
  "Calibrated action: ≥ 0.85 auto-fix PR  •  0.60–0.84 notify  •  < 0.60 silent log",
  "Verify first: a fix ships only if the fixed files compile and tests pass — otherwise it drops to notify.",
  "Feedback closes the loop: accept / reject updates per-rule precision, which recalibrates future confidence.",
])
slide("Architecture — 7 modules", [
  "1. Trigger / Ingestion — webhook on push/PR, or CLI scan; ast parse + git log/blame.",
  "2. Two-tier Detection — AST rules first, LLM only on candidates.",
  "3. Dedup + Triage — duplicates collapse; confidence = rule × LLM agreement × learned precision.",
  "4. Calibrated Action — auto-fix / notify / log by confidence.",
  "5. Root-cause Attribution — git log -S / blame: when was this bug introduced?",
  "6. Learning Loop — feedback in SQLite; per-rule precision recalibrates confidence.",
  "7. Repo-health Analytics — findings by severity/rule, health score, trends (Streamlit dashboard).",
  "Plus a nightly eval harness that gates all changes.",
])
slide("The agent brain — LangGraph", [
  "A real LangGraph StateGraph, state: repo_path, files, findings, rag_context, fixes, verified, actions, feedback.",
  "Nodes: ingest → detect → retrieve_rag → triage → fix → verify → act → learn",
  "verify is a straight line to act: a fix that fails to compile is downgraded to notify — never ships a broken fix.",
  "learn runs only after human feedback, so the graph is deterministic until a human teaches it.",
])
def workflow_slide():
    # Tall portrait diagram: image left, steps right.
    s = prs.slides.add_slide(BLANK)
    tx = s.shapes.add_textbox(PI(0.6), PI(0.3), PI(12.1), PI(0.9)).text_frame
    tx.word_wrap = True
    r = tx.paragraphs[0].add_run(); r.text = "Workflow — end to end"; r.font.size = PPt(30); r.font.bold = True; r.font.color.rgb = NAVY
    s.shapes.add_picture(str(BASE / "results/workflow_diagram.png"), PI(0.6), PI(1.3), height=PI(5.9))
    tb = s.shapes.add_textbox(PI(5.4), PI(1.3), PI(7.3), PI(5.9)).text_frame
    tb.word_wrap = True
    for i, b in enumerate([
        "Trigger: GitHub push / PR, CLI scan, or local run.",
        "1 Ingest — collect .py files, parse with ast.",
        "2 Detect — 12 AST rules CG001–CG012, dedup.",
        "3 Retrieve (RAG) — top-2 similar past fixes.",
        "4 Triage (LLM) — Code Llama reviews, sets confidence.",
        "5 Fix — on a temp copy only, auto-fix findings.",
        "6 Verify — must compile; fail → downgraded to notify.",
        "7 Act — ≥ 0.85 auto-fix PR • 0.60–0.84 notify • < 0.60 log.",
        "8 Learn + Store — SQLite; feedback recalibrates confidence.",
        "Nightly eval (scripts/eval.py) gates changes if P / R < 0.80.",
    ]):
        para = tb.paragraphs[0] if i == 0 else tb.add_paragraph()
        para.space_after = PPt(8); para.level = 0
        run = para.add_run(); run.text = "•  " + b; run.font.size = PPt(16); run.font.color.rgb = GREY
    s.notes_slide.placeholders[1].text = "Walk it top to bottom: the only LLM step is triage, the only place a fix touches code is a temp copy, and the only way out for a failed fix is notify."
    return s
workflow_slide()
slide("Two-tier detection", [
  "Tier 1 — deterministic AST rules (CG001–CG012): undefined name, unused import/variable, mutable default arg, bare except, division by zero, SQL concat, hardcoded secret, unclosed file, eval(), broad except, os.system().",
  "Fast, no LLM cost, high precision. Only candidates go to tier 2.",
  "Tier 2 — LLM review: confirms the finding, explains it, proposes the fix, using RAG context.",
  "This split is what keeps false positives down — and keeps prompts small and cheap.",
])
slide("RAG — the repo teaches the fix", [
  "Repo files chunked by function/class, embedded locally, stored in ChromaDB (no cloud, no download).",
  "At fix time, the top-2 similar past fixes are retrieved as LLM context (graph.py calls retrieve with k=2).",
  "The LLM never gets the whole repo — only those chunks. Fallback: local TF-IDF + SQLite if Chroma is unavailable.",
  "Root-cause history (git blame / log -S) is fed back as context, so fixes match the repo's own style.",
])
slide("Calibrated action — confidence decides", [
  "≥ 0.85 — auto-fix: patch applied, branch codeguard/fix-<rule>-<file>, commit, PR opened.",
  "0.60–0.84 — notify: suggested fix sent to a human, no auto-commit.",
  "< 0.60 — silent log only.",
  "On the seeded repo: 10 auto-fix, 2 notify, 0 log — the 2 notifies were the 0.80 and 0.70 cases.",
])
slide("Learning loop — the self-improving part", [
  "Every accept / reject is stored in SQLite: python cli.py feedback --rule CG004 --verdict accept",
  "Per-rule precision = accepted / (accepted + rejected); next run, that rule's confidence is scaled by it.",
  "A rule you keep rejecting stops auto-fixing. Headline metric: precision over feedback rounds.",
  "Demo proof: CG004 precision 1.00 → 0.50 after one accept and one reject (next slide).",
], image="05_learning_loop.png", image_h=3.4)
slide("Tech stack", [
  "Python 3.12  •  LangGraph + LangChain Core (agent workflow)",
  "LLM: Ollama, local — Code Llama (codellama) at localhost:11434; pluggable provider, OpenAI optional; deterministic rule-based fallback so the demo runs offline.",
  "RAG: ChromaDB, local hashed embeddings (4096 dims, IDF-weighted).",
  "API / UI: FastAPI + Uvicorn, Streamlit dashboard. Storage: SQLite (PostgreSQL + pgvector = production option).",
  "Git: GitPython / git CLI. Container: Docker + docker-compose. Tests: pytest.",
])
slide("Demo — what we ran", [
  "Seeded repo: sample_repos/buggy_calc (calc.py, db.py, utils.py — 76 lines) with 12 known bugs as ground truth.",
  "One command: python run_demo.py — scan, fix a copy, evaluate. Test suite: python -m pytest -q.",
  "Result: 12/12 bugs found, 0 false positives, 0 missed. Precision 1.00, recall 1.00, F1 1.00.",
  "10 auto-fix, 2 notify. All 10 fixes applied; both fixed files compile.",
], image="02_demo_run.png", image_h=3.2)
slide("Results — the numbers", [
  "Findings by severity: critical 3, high 4, medium 3, low 2.",
  "Eval: TP 12, FP 0, FN 0 — precision / recall / F1 all 1.00 on the seeded repo.",
  "Tests: 18/18 pytest passed.",
  "These screenshots are rendered from the real runs — no mocked numbers.",
], image="04_eval_metrics.png", image_h=3.4)
slide("Results — the scan, up close", [
  "Every finding carries rule, severity, confidence, snippet and suggested fix.",
  "Examples: CG006 division by zero (0.98), CG008 hardcoded secret (0.90), CG007 SQL concat (0.86).",
  "The two notifies: CG003 unused variable (0.80) and CG011 broad except (0.70).",
], image="01_cli_scan.png", image_h=3.6)
slide("Honest limits — read this before the review", [
  "The runs shown used the labelled rule-based fallback — Ollama (codellama) was configured but not reachable in the build sandbox. Re-run with ollama pull codellama && ollama serve for a real-LLM screenshot.",
  "1.00 is on the 12-bug seeded repo only — it proves the pipeline end to end, not 1.00 on arbitrary code.",
  "Docker files are included but Docker could not be verified in the sandbox (no Docker there).",
  "Dashboard/API were verified live (HTTP 200, /health ok) but no browser photo was possible in the sandbox — take it on your machine with streamlit run app.py.",
])
slide("Future work", [
  "Bug-DNA prediction: mine git history for past bug-fix patterns and warn before bugs ship.",
  "Evaluate on larger, real repositories — beyond the seeded 12-bug repo.",
  "GitHub webhook deployment; PostgreSQL + pgvector as the production store.",
  "More detection rules, more languages, and a real Code Llama eval run.",
])
slide("Conclusion", [
  "CodeGuard works end to end: 12/12 found, 10 auto-fixed and verified, 2 notified, 0 false positives, 18/18 tests passing.",
  "It is self-hosted — code never leaves your infrastructure — and self-improving: feedback demonstrably recalibrates confidence.",
  "Thank you — questions welcome.",
  "How to run it: python run_demo.py  •  python cli.py scan <repo>  •  streamlit run app.py",
], notes="Close on the two claims that matter: self-hosted, and self-improving — both demonstrated, not just claimed.")

pptx_path = OUT / "presentation" / "DRAFT_CodeGuard_Review_PPT.pptx"
prs.save(pptx_path)
print("pptx:", pptx_path, "slides:", len(prs.slides.__iter__.__self__._sldIdLst))

# README for the drafts
(OUT / "README_DRAFT.md").write_text(
"""# CodeGuard — DRAFT report + review PPT (built 2026-11-15)

Built from the verified results in `results/demo_results.json` and the 5 real
screenshots in `results/screenshots/`. No mocked numbers.

- `report/DRAFT_CodeGuard_Project_Report.docx` — standard academic mini-project
  structure: abstract, intro, objectives, existing systems, requirements, design,
  implementation (CG001–CG012 table), testing, results with all 5 screenshots
  embedded, learning loop, limitations, conclusion, references, appendices
  (run commands + all 12 findings). Section 5.1 is the workflow, with the
  workflow diagram (results/workflow_diagram.png) as Figure 0 plus a step table.
- `presentation/DRAFT_CodeGuard_Review_PPT.pptx` — 19 slides, speaker notes on
  key slides, screenshots embedded on the demo/results/learning slides, and a
  dedicated Workflow slide with the diagram.

## Still needed from you (placeholders in [brackets])
- Sample report + sample PPT — these drafts will be restyled to match them exactly.
- Your name, college/department, guide name, semester/year, exact cover title.
- Review / submission deadline (not yet given).

## Honest caveats kept in both files
- Runs used the labelled rule-based LLM fallback (Ollama codellama configured
  but not reachable in the sandbox). Re-run with `ollama pull codellama && ollama serve`.
- Precision/recall/F1 1.00 is on the seeded 12-bug repo only.
- Docker files included but not verified in the sandbox; no Streamlit browser
  photo was possible there (take it on your machine: `streamlit run app.py`).

## Editable source
`build_drafts.py` in this folder regenerates both files from demo_results.json.
""")
print("readme done")
