import os
import re
import json
import time
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse
import google.generativeai as genai

# ---------------- CONFIG ----------------

genai.configure(
    api_key=os.environ.get("GEMINI_API_KEY", "")
)

MODEL_NAME = "gemini-3.1-flash-lite"

model = genai.GenerativeModel(MODEL_NAME)

app = FastAPI()

LAST_REQUEST_TIME = 0
COOLDOWN_SECONDS = 5

# ---------------- PROMPT ----------------

def build_prompt(mode, l1, l2, l3):
    third_layer = l3.strip() if l3.strip() else "No third layer provided"

    return f"""
You are an expert in human communication, instruction analysis, and semantic drift detection.
Your job: measure how meaning, intent, and execution impact changed as an instruction passed through {mode} layers.

━━━ GOLDEN RULE ━━━
Changed WORDING is very different from changed MEANING.
Paraphrasing, synonym replacement, and structural rewording are NOT drift if intent and execution outcome remain equivalent.
Only flag drift when the final instruction would likely produce materially different real-world results.

━━━ INTEGRITY SCORE (0-100) ━━━
IMPORTANT: Score represents PRESERVATION, not drift. Higher = better. 100 = perfect.
90-100 : Perfect or near-perfect — cosmetic differences only (case, spacing, synonyms)
75-89  : Minor loss — small details dropped, execution mostly unaffected
50-74  : Moderate drift — key constraints missing or priorities shifted, execution may differ
25-49  : Significant drift — core meaning changed, execution will differ materially
0-24   : Severe/catastrophic — intent inverted, negation lost, critical steps removed

━━━ CRITICAL DRIFT TYPES (high score impact) ━━━
- Negation loss: "do NOT X" → "do X" — catastrophic, always score 0-15 (integrity)
- Intent inversion: fundamental objective reversed or replaced
- Priority inversion: "safety first, then speed" → "speed first"
- Modality shift: "may/can" (permission) → "must/shall" (obligation)
- Temporal inversion: "backup BEFORE update" → "backup AFTER update"
- Numerical/unit corruption: "15 min" → "50 min", "5 meters" → "5 feet"
- Conditional loss: "IF temperature > 100°C, stop" → "stop at 100°C"
- Critical step removal: "install dependencies THEN run" → "run code"
- Contradiction: "system online" → "system offline"
- Cumulative drift: each layer seems minor but total drift is large — score the END-TO-END gap

━━━ MODERATE DRIFT TYPES (medium score impact) ━━━
- Missing constraints: filters, scope limits, audience specs dropped
- Over-compression: important detail lost through summarization
- Hallucinated addition: specific details not in original (e.g. "financial report", "by morning")
- Data/code addition: extra characters, digits, or tokens appended to strict inputs (e.g. codes, IDs, sequences) — score 80-88 (integrity) because strict inputs break on any modification, but it is not catastrophic
- Scope expansion/compression: doing more or less than instructed
- Abstraction drift: "dog, cat" → "animals" (detail lost) or reverse (assumption added)

━━━ LOW DRIFT / NOT DRIFT (low or zero score impact) ━━━
- Case changes: UPPERCASE → lowercase → report as [minor], do not inflate score
- Synonyms: car→vehicle, buy→purchase — NOT drift unless meaning shifts
- Paraphrase/reorder: "turn off light" → "switch light off" — NOT drift
- Acronymization: "End of Day" → "EOD" — NOT drift IF shared domain context; flag as [context-dependent] if domain unclear
- De-acronymization: "EOD" → "End of Day" — NOT drift, actually improves clarity
- Formality shift: "Please submit report" → "Submit report" — minor tone change only, NOT semantic drift UNLESS the formality carried authority or urgency (e.g. urgent request softened to casual)
- Style/tone: "please close door" → "close door" — minor at most
- Reasonable implication: "open file safely" when "open file" was said — flag gently

━━━ MODERATE DRIFT — DOMAIN/JARGON (watch carefully) ━━━
- Jargon translation: "Reliability" → "SLA" — MODERATE drift; jargon is more specific and adds an implicit assumption about how reliability is measured
- Organizational compression: Full instruction → workplace shorthand (e.g. "complete the onboarding checklist" → "do onboarding") — flag detail loss even if intent seems same
- Context-dependent preservation: meaning appears preserved but only works if both parties share the same domain context (e.g. acronyms, internal terms). Flag with [context-dependent] and note the risk if context is not shared.
- Relay interpretation drift: when each layer's change seems small but cumulative gap between Layer 1 and final layer is large — always score the END-TO-END drift, not just step-to-step

━━━ REPORTING RULES ━━━
- missing_info: only genuinely lost content. Case/format changes get [minor] tag.
- added_assumptions: new ideas not in Layer 1. Empty list [] if none.
- Do NOT flag paraphrasing or synonyms as missing_info unless meaning changes.
- summary: mention ALL findings — major and minor — in plain language.
- main_change: the single change most likely to cause different real-world execution.
- suggestion: concrete, actionable fix.

Return ONLY valid JSON. No markdown, no extra text:

{{
"drift_score": <integer 0-100>,
"summary": "<2-3 sentences: what changed overall, what was preserved, and what the net effect is>",
"layer_changes": [
  "<Layer 1 → Layer 2: describe exactly what changed or 'No meaningful change'>",
  "<Layer 2 → Layer 3: describe exactly what changed or 'No meaningful change'>"
],
"main_change": "<the single change most likely to cause different real-world execution, or 'None — instruction preserved' if truly identical>",
"missing_info": ["<lost item>", "or if nothing lost: '<specific thing> was retained because it is a synonym/paraphrase [preserved]'>"],
"added_assumptions": ["<new inferred detail not in original>", "or if none: 'No assumptions added — all changes are equivalent restatements'"],
"risk": "<low|medium|high>",
"risk_reason": "<1 sentence explaining WHY this risk level was assigned — write in normal sentence case, not Title Case>",
"suggestion": "<even at high integrity, name what to watch for in future layers, or confirm what made this transmission successful>"
}}

MODE: {mode}

LAYER 1 (original):
{l1}

LAYER 2 (interpreted):
{l2}

LAYER 3 (execution):
{third_layer}
"""

# ---------------- HTML ----------------

HTML = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Instruction Drift Analyzer</title>
<style>
*{margin:0;padding:0;box-sizing:border-box;font-family:Arial,sans-serif;}
body{background:#0f1117;color:white;}
.container{width:100%;min-height:100vh;display:flex;justify-content:center;align-items:center;padding:30px;}
.card{width:100%;max-width:900px;background:#1a1d2e;border-radius:20px;padding:40px;border:1px solid #2a2d3e;}
.hidden{display:none;}
h1{text-align:center;margin-bottom:10px;}
.subtitle{text-align:center;color:#999;margin-bottom:30px;}
.mode-row{display:flex;justify-content:center;gap:10px;margin-bottom:30px;}
.mode-btn{padding:12px 24px;border:none;border-radius:999px;cursor:pointer;background:#23283a;color:#aaa;}
.mode-btn.active{background:#6c63ff;color:white;}
.step-title{font-size:28px;margin-bottom:15px;}
.step-sub{color:#aaa;margin-bottom:20px;}
textarea{width:100%;min-height:220px;background:#0f1117;border:1px solid #333;border-radius:16px;padding:18px;color:white;font-size:18px;resize:vertical;}
textarea:focus{outline:none;border-color:#6c63ff;}
.btn-row{margin-top:20px;display:flex;gap:10px;flex-wrap:wrap;}
button{border:none;padding:14px 24px;border-radius:14px;cursor:pointer;font-size:16px;}
.primary{background:#6c63ff;color:white;}
.secondary{background:#23283a;color:white;}
.result{margin-top:20px;background:#1a1d2e;padding:30px;border-radius:20px;border:1px solid #2a2d3e;}
.score{font-size:72px;font-weight:bold;margin:15px 0;}
.excellent{color:#22c55e;}   /* 90-100: green */
.good{color:#84cc16;}        /* 75-89:  lime */
.moderate{color:#f59e0b;}    /* 50-74:  amber */
.serious{color:#f97316;}     /* 25-49:  orange */
.critical{color:#ef4444;}    /* 0-24:   red */
.section{margin-top:24px;}
ul{margin-left:22px;margin-top:10px;}
li{margin-bottom:8px;}
.cooldown{margin-top:15px;color:#f59e0b;}
</style>
</head>
<body>
<div class="container">
<div class="card">

<h1>🔀 Instruction Drift Analyzer</h1>
<p class="subtitle">Measure how meaning changes between people</p>

<div class="mode-row">
  <button class="mode-btn active" id="workBtn" onclick="setMode('Workplace')">💼 Workplace</button>
  <button class="mode-btn" id="learnBtn" onclick="setMode('Learning')">📚 Learning</button>
</div>

<!-- STEP 1 -->
<div id="step1">
  <h2 class="step-title" id="title1">Manager — Original Instruction</h2>
  <p class="step-sub">Enter independently. Previous entries remain hidden.</p>
  <textarea id="l1"></textarea>
  <div class="btn-row">
    <button class="primary" onclick="goStep2()">Continue</button>
  </div>
</div>

<!-- STEP 2 -->
<div id="step2" class="hidden">
  <h2 class="step-title" id="title2">Team Lead — Their Understanding</h2>
  <p class="step-sub">You cannot see previous responses.</p>
  <textarea id="l2"></textarea>
  <div class="btn-row">
    <button class="primary" onclick="goStep3()">Continue</button>
  </div>
</div>

<!-- STEP 3 -->
<div id="step3" class="hidden">
  <h2 class="step-title" id="title3">Employee — Execution Understanding (Optional)</h2>
  <p class="step-sub">Optional final interpretation layer.</p>
  <textarea id="l3"></textarea>
  <div class="btn-row">
    <button class="primary" onclick="analyze()">Analyze Drift</button>
    <button class="secondary" onclick="skipThird()">Skip Third Layer</button>
  </div>
  <div class="cooldown" id="cooldownText"></div>
</div>

<!-- RESULT -->
<div id="resultBox"></div>

</div>
</div>

<script>
let currentMode = "Workplace";
let cooldown = false;

function setMode(mode) {
    currentMode = mode;
    document.getElementById("workBtn").classList.toggle("active", mode === "Workplace");
    document.getElementById("learnBtn").classList.toggle("active", mode === "Learning");
    if (mode === "Workplace") {
        document.getElementById("title1").innerText = "Manager — Original Instruction";
        document.getElementById("title2").innerText = "Team Lead — Their Understanding";
        document.getElementById("title3").innerText = "Employee — Execution Understanding (Optional)";
    } else {
        document.getElementById("title1").innerText = "Teacher — Core Concept";
        document.getElementById("title2").innerText = "Student A — Their Understanding";
        document.getElementById("title3").innerText = "Student B — Re-explained (Optional)";
    }
    resetFlow();
}

function goStep2() {
    const v = document.getElementById("l1").value.trim();
    if (!v) { alert("Please complete Step 1"); return; }
    document.getElementById("step1").classList.add("hidden");
    document.getElementById("step2").classList.remove("hidden");
}

function goStep3() {
    const v = document.getElementById("l2").value.trim();
    if (!v) { alert("Please complete Step 2"); return; }
    document.getElementById("step2").classList.add("hidden");
    document.getElementById("step3").classList.remove("hidden");
}

function skipThird() {
    document.getElementById("l3").value = "";
    analyze();
}

async function analyze() {
    if (cooldown) { alert("Please wait 5 seconds."); return; }
    cooldown = true;
    let seconds = 5;
    const cooldownText = document.getElementById("cooldownText");
    cooldownText.innerText = `Cooldown: ${seconds}s`;
    const interval = setInterval(() => {
        seconds--;
        cooldownText.innerText = `Cooldown: ${seconds}s`;
        if (seconds <= 0) { clearInterval(interval); cooldown = false; cooldownText.innerText = ""; }
    }, 1000);

    const inputL1 = document.getElementById("l1").value.trim();
    const inputL2 = document.getElementById("l2").value.trim();
    const inputL3 = document.getElementById("l3").value.trim();
    const fd = new FormData();
    fd.append("mode", currentMode);
    fd.append("l1", inputL1);
    fd.append("l2", inputL2);
    fd.append("l3", inputL3);

    document.getElementById("resultBox").innerHTML = "<div class='result'>Analyzing...</div>";

    try {
        const res = await fetch("/analyze", { method: "POST", body: fd });
        const data = await res.json();

        if (data.error) {
            document.getElementById("resultBox").innerHTML = `<div class='result'><h2 style='color:red'>❌ ${data.error}</h2></div>`;
            return;
        }

        let cls = "excellent";
        if (data.drift_score < 90) cls = "good";
        if (data.drift_score < 75) cls = "moderate";
        if (data.drift_score < 50) cls = "serious";
        if (data.drift_score < 25) cls = "critical";

        document.getElementById("resultBox").innerHTML = `
        <div class="result">
          <h2>Instruction Integrity</h2>

          <div style="background:#0f1117;border:1px solid #2a2d3e;border-radius:12px;padding:14px 16px;margin-bottom:18px;font-size:13px;line-height:1.7">
            <div style="color:#555;font-size:11px;text-transform:uppercase;letter-spacing:.08em;margin-bottom:8px">Inputs analyzed</div>
            <div style="margin-bottom:6px"><span style="color:#818cf8;font-weight:600">Layer 1:</span> <span style="color:#ccc">${inputL1}</span></div>
            <div style="margin-bottom:6px"><span style="color:#fbbf24;font-weight:600">Layer 2:</span> <span style="color:#ccc">${inputL2}</span></div>
            ${inputL3 ? `<div><span style="color:#f87171;font-weight:600">Layer 3:</span> <span style="color:#ccc">${inputL3}</span></div>` : ""}
          </div>

          <div class="score ${cls}">${data.drift_score}%</div>
          <div style="font-size:13px;margin-top:6px">
            ${data.drift_score >= 90 ? '<span style="color:#22c55e">🟢 Excellent — near perfect preservation</span>' :
              data.drift_score >= 75 ? '<span style="color:#84cc16">🟡 Good — minor drift only</span>' :
              data.drift_score >= 50 ? '<span style="color:#f59e0b">🟠 Moderate drift — review recommended</span>' :
              data.drift_score >= 25 ? '<span style="color:#f97316">🔴 Significant drift — execution may differ</span>' :
              '<span style="color:#ef4444">💀 Severe drift — meaning critically changed</span>'}
          </div>
          <div class="section"><strong>Summary</strong><p>${data.summary}</p></div>
          ${(data.layer_changes && data.layer_changes.length) ? `
          <div class="section"><strong>Layer-by-Layer Changes</strong><ul>
            <li><span style="color:#818cf8">L1→L2:</span> ${data.layer_changes[0] || "—"}</li>
            ${data.layer_changes[1] && !data.layer_changes[1].toLowerCase().includes("no third layer") ? `<li><span style="color:#fbbf24">L2→L3:</span> ${data.layer_changes[1]}</li>` : ""}
          </ul></div>` : ""}
          <div class="section"><strong>Main Change</strong><p>${data.main_change}</p></div>
          <div class="section"><strong>Risk</strong><p><span style="text-transform:capitalize">${data.risk}</span>${data.risk_reason ? " — " + data.risk_reason : ""}</p></div>
          <div class="section"><strong>Missing Information</strong><ul>${(data.missing_info || []).map(i => `<li>${i}</li>`).join("")}</ul></div>
          <div class="section"><strong>Added Assumptions</strong><ul>${(data.added_assumptions || []).map(i => `<li>${i}</li>`).join("")}</ul></div>
          <div class="section"><strong>Suggestion</strong><p>${data.suggestion}</p></div>
          <div class="section"><button class="secondary" onclick="resetFlow()">🔄 Analyze Another</button></div>
        </div>`;

    } catch (err) {
        document.getElementById("resultBox").innerHTML = `<div class='result'><h2 style='color:red'>❌ ${err.message}</h2></div>`;
    }
}

function resetFlow() {
    document.getElementById("l1").value = "";
    document.getElementById("l2").value = "";
    document.getElementById("l3").value = "";
    document.getElementById("step1").classList.remove("hidden");
    document.getElementById("step2").classList.add("hidden");
    document.getElementById("step3").classList.add("hidden");
    document.getElementById("resultBox").innerHTML = "";
}
</script>
</body>
</html>
"""

# ---------------- ROUTES ----------------

@app.get("/", response_class=HTMLResponse)
async def home():
    return HTML

@app.post("/analyze")
async def analyze(
    mode: str = Form(...),
    l1: str = Form(...),
    l2: str = Form(...),
    l3: str = Form("")
):
    global LAST_REQUEST_TIME

    current_time = time.time()
    if current_time - LAST_REQUEST_TIME < COOLDOWN_SECONDS:
        return {"error": "Please wait before another request."}

    LAST_REQUEST_TIME = current_time

    if not l1.strip() or not l2.strip():
        return {"error": "First two layers are required."}

    try:
        response = model.generate_content(build_prompt(mode, l1, l2, l3))
        raw = response.text.strip()
        raw = re.sub(r"```json", "", raw)
        raw = re.sub(r"```", "", raw)
        return json.loads(raw)
    except Exception as e:
        return {"error": str(e)}

# ---------------- RUN ----------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7860)
