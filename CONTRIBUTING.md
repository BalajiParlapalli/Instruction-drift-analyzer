# Contributing to Instruction Drift Analyzer

Thank you for your interest in contributing!

## How to Run Locally

### Prerequisites
- Python 3.11+
- Google Gemini API key (free at [aistudio.google.com](https://aistudio.google.com))

### Setup

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/instruction-drift-analyzer.git
cd instruction-drift-analyzer

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set your API key
export GEMINI_API_KEY=your_key_here

# 4. Run
python app.py
# App runs at http://localhost:7860
```

### Using Docker (same as production)
```bash
docker build -t drift-analyzer .
docker run -p 7860:7860 -e GEMINI_API_KEY=your_key drift-analyzer
```

## What to Contribute

- New drift detection categories
- UI improvements
- Better prompt engineering
- Test cases for edge cases
- Documentation

## Pull Request Guidelines

1. Fork the repo
2. Create a branch: `git checkout -b feature/your-feature`
3. Commit clearly: `git commit -m "Add: negation loss visual indicator"`
4. Push and open a PR

## Reporting Issues

Open a GitHub Issue with:
- Input example that failed
- Expected behavior
- Actual output received
