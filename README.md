---
title: Instruction Drift Analyzer
emoji: 🔀
colorFrom: indigo
colorTo: purple
sdk: docker
pinned: false
tags:
- nlp
- text-analysis
- education
- enterprise
- communication
short_description: Detect instruction drift across human layers
---

<div align="center">

# 🔀 Instruction Drift Analyzer

**Measure how instructions lose meaning as they pass through human interpretation layers.**

[![Live Demo](https://img.shields.io/badge/🤗%20HuggingFace-Live%20Demo-orange)](https://huggingface.co/spaces/BalajiBaluP/Instruction-drift-analyzer)
[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104-green)](https://fastapi.tiangolo.com)
[![License](https://img.shields.io/badge/License-MIT-purple)](LICENSE)

</div>

---

## 🧠 The Problem

In teams, instructions degrade silently across interpretation layers:

```
Manager says  →  "Encrypt user passwords before storing them"
Lead hears    →  "Store passwords securely"
Dev executes  →  Stores with MD5 hash
Result        →  Security vulnerability in production
```

**Each step seemed reasonable. The cumulative drift was catastrophic.**

This is *information entropy in human communication* — and it's measurable.

---

## 🔍 What It Detects

| Drift Type | Example |
|---|---|
| Missing Constraints | `encrypt` → `store securely` |
| Negation Loss | `do NOT restart` → `restart` ⚠️ |
| Priority Inversion | `safety first, then speed` → `optimize for speed` |
| Modality Shift | `you may proceed` → `you must proceed` |
| Temporal Inversion | `backup BEFORE update` → `backup after update` |
| Numerical Drift | `wait 15 minutes` → `wait 50 minutes` |
| Metaphor Collapse | `the classroom is a zoo` → `noisy` |
| Hallucinated Addition | `submit report` → `submit financial report by morning` |
| Jargon Translation | `reliability` → `SLA` |
| Acronym Risk | `EOD` (context-dependent — risky if domain not shared) |

---

## 🚀 How It Works

Each person enters their understanding **independently** — no peeking at others.

```
Layer 1  →  Manager / Teacher       (original instruction)
Layer 2  →  Team Lead / Student A   (their interpretation)
Layer 3  →  Employee / Student B    (execution understanding — optional)
```

The AI analyzes end-to-end drift and returns:

- **Integrity Score** (0–100%, higher = better preserved)
- **Layer-by-layer breakdown** of where drift occurred
- **Missing constraints** — what was lost
- **Added assumptions** — what was hallucinated
- **Risk level** with explanation
- **Actionable suggestion** to fix the drift

---

## 🎯 Two Modes

| Mode | Use Case |
|---|---|
| 💼 **Workplace** | Manager → Team Lead → Employee |
| 📚 **Learning** | Teacher → Student A → Student B |

---

## 📊 Sample Output

```
Integrity Score: 65% 🟠 Moderate drift

Layer 1 → Layer 2: "encrypt" replaced with "store securely" — 
          specific technical constraint lost in favor of vague outcome

Missing: Encryption requirement
Added:   Assumes 'securely' implies encryption (may not)
Risk:    High — developer may choose hashing or obfuscation instead

Suggestion: Specify 'use AES-256 or bcrypt encryption' to prevent 
            implementation ambiguity
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI (Python 3.11) |
| AI Model | Google Gemini 3.1 Flash Lite |
| Frontend | Vanilla HTML / CSS / JS |
| Hosting | Hugging Face Spaces (Docker) |

---

## 🏃 Run Locally

```bash
# Clone
git clone https://github.com/BalajiBaluP/instruction-drift-analyzer.git
cd instruction-drift-analyzer

# Install
pip install -r requirements.txt

# Set API key
export GEMINI_API_KEY=your_gemini_key_here

# Run
python app.py
# → http://localhost:7860
```

Or with Docker:
```bash
docker build -t drift-analyzer .
docker run -p 7860:7860 -e GEMINI_API_KEY=your_key drift-analyzer
```

---

## 🌍 Real Use Cases

- **Enterprise** — catch requirement drift before development starts
- **Security** — detect critical constraint loss in security instructions
- **Education** — measure concept retention across student layers
- **Onboarding** — verify new hires understood training correctly
- **AI Alignment** — measure instruction fidelity in multi-agent chains

---

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup instructions and guidelines.

---

## 📄 License

MIT License — see [LICENSE](LICENSE)

---

<div align="center">

*Built to analyze information entropy in human communication chains.*

**[Try the live demo →](https://huggingface.co/spaces/BalajiBaluP/Instruction-drift-analyzer)**

</div>
