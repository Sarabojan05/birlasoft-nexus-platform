# NEXUS AI

AI-Powered Service Delivery Intelligence Platform — an independent fictional prototype built with FastAPI, HTML, CSS, JavaScript, and Chart.js.

## Features

- Executive incident dashboard
- AI incident analyzer
- SLA risk monitoring
- Demo service health dashboard
- Customer-specific AI assistant
- Automated service report generation

## Requirements

- Python 3.11+
- Google Gemini API key

## Setup

```powershell
cd nexus-ai
python -m pip install -r backend/requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `GEMINI_API_KEY` to your key.

## Run

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000.

## Security

- Never commit `.env` or API keys.
- Monitoring and enterprise data are fictional demonstration data.
- This is not an official Birlasoft internal system.
