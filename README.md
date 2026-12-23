<div align="center">

# 🛡️ Cryptix

### _Spot the scam before it lands._

**An AI cyber defense platform that checks links, emails, calls, chats, media and AI prompts, from a web dashboard and a Chrome extension.**

[![Live Demo](https://img.shields.io/badge/Live%20Demo-cryptix--kes.vercel.app-orange?style=for-the-badge)](https://cryptix-kes.vercel.app)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/Frontend-React%2019-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![Hugging Face](https://img.shields.io/badge/Models-Hugging%20Face-FFD21E?style=for-the-badge&logo=huggingface&logoColor=black)

> **Student hackathon demo, not a security product.** Verdicts can be wrong. Don't enter real passwords or private data: all signed-in users see the same demo data. Sign up with any email and a throwaway password. Payments are mocked. The free backend sleeps when idle, so the first visit can take a few minutes, and accounts reset when it restarts.

</div>

---

## 🧭 Why Cryptix

Scams don't arrive through one door. The same person gets a phishing link on WhatsApp, a fake "bank" email, a phone call asking for an OTP and a cloned voice note. Most tools only watch one of these, and many just say "blocked" without saying why.

**Cryptix** covers them together:

1. A **web dashboard** that scans URLs, emails, audio, video and AI prompts, and explains what it flagged.
2. A **voice intercept** that follows a call as it happens, scores what the caller says and can cut it off.
3. A **Chrome extension** that warns you while you browse, before you click.

---

## 📐 Architecture

```mermaid
flowchart TB
    subgraph CLIENT["🖥️ CLIENT LAYER"]
        WEB["Web Dashboard<br/>React 19 · Vite · Tailwind"]
        SIM["Phone Simulator<br/>Call · SMS · WhatsApp in the browser"]
        EXT["Chrome Extension<br/>Manifest V3"]
    end

    subgraph API["⚙️ API LAYER — FastAPI (Uvicorn)"]
        ROUTES["REST · Server-Sent Events · Twilio-style webhooks<br/>/api/analyze-url · /api/analyze-email · /detect · /api/xai<br/>/api/analyze-prompt · /api/mitigation · /webhooks · /auth"]
    end

    subgraph SERVICES["🧩 SERVICE LAYER"]
        PHISH["Phishing & Email<br/>URL heuristics + DistilBERT"]
        DEEP["Deepfake Detection<br/>Image · video · audio"]
        VOICE["Voice Analyzer<br/>Scam phrase scoring"]
        PROMPT["Prompt Guard<br/>Injection patterns"]
        XAI["Explainability<br/>SHAP + score fusion"]
        MIT["Mitigation<br/>Report + PDF"]
    end

    subgraph DATA["🗄️ DATA LAYER"]
        FILES["JSON files<br/>threats, calls, feedback"]
        USERS["MongoDB or in-memory<br/>accounts"]
    end

    subgraph EXTERNAL["🌐 EXTERNAL SERVICES"]
        HF["Hugging Face<br/>model weights"]
        GROQ["Groq<br/>written explanations"]
        GOOGLE["Google Sign-In"]
        TWILIO["Twilio<br/>optional, real calls"]
    end

    WEB --> ROUTES
    SIM --> ROUTES
    EXT --> ROUTES
    TWILIO -. "webhook" .-> ROUTES

    ROUTES --> PHISH
    ROUTES --> DEEP
    ROUTES --> VOICE
    ROUTES --> PROMPT
    ROUTES --> XAI
    ROUTES --> MIT

    PHISH --> FILES
    VOICE --> FILES
    XAI --> FILES
    ROUTES --> USERS

    HF -. "download on start" .-> DEEP
    HF -. "download on start" .-> PHISH
    DEEP -. "explain" .-> GROQ
    MIT -. "summary" .-> GROQ
    ROUTES -. "verify token" .-> GOOGLE

    classDef client fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    classDef api fill:#0f172a,stroke:#f97316,color:#f8fafc
    classDef service fill:#f0fdf4,stroke:#16a34a,color:#14532d
    classDef data fill:#f1f5f9,stroke:#475569,color:#1e293b
    classDef external fill:#fff7ed,stroke:#ea580c,color:#7c2d12

    class WEB,SIM,EXT client
    class ROUTES api
    class PHISH,DEEP,VOICE,PROMPT,XAI,MIT service
    class FILES,USERS data
    class HF,GROQ,GOOGLE,TWILIO external
```

> Solid arrows = request/response · Dashed arrows = third-party calls. The simulator and real Twilio calls hit the **same webhooks**, so the demo runs the same code a phone call would.

**Stack at a glance:**

| Layer     | Technology                                                         |
| --------- | ------------------------------------------------------------------ |
| Frontend  | React 19, Vite, Tailwind CSS 4, react-router-dom                   |
| Backend   | FastAPI (Python 3.11), Uvicorn                                     |
| ML        | PyTorch, Transformers, SHAP, librosa, OpenCV                       |
| Data      | JSON files; MongoDB (optional) for accounts                        |
| Auth      | Google Sign-In or email + password (bcrypt), signed session tokens |
| AI text   | Groq-hosted LLM, with template fallbacks                           |
| Extension | Chrome Manifest V3                                                 |
| Hosting   | Vercel (web), Hugging Face Spaces (API)                            |

---

## ✨ Core Features

### 🔐 Sign In

<img src="readme/login.jpg" alt="Sign in page" width="100%">

Email and password, or Google. Set `ALLOWED_EMAILS` to restrict access to named Google accounts.

<br>

### 🏠 Dashboard

<img src="readme/overview.jpg" alt="Overview dashboard" width="100%">

<br>

### 🔗 Phishing Detection

<img src="readme/phishing.jpg" alt="URL investigation with a diagnostic report" width="100%">

- Heuristic URL checks: suspicious top-level domains, lookalike characters, shorteners, encoding tricks, missing HTTPS and more
- Every verdict lists the reasons behind the score
- Optional PhishTank cross-reference

<br>

### 📧 Email Security

<img src="readme/email.jpg" alt="Email analysis" width="100%">

Combines three signals: what the text is trying to make you do (DistilBERT and urgency phrases), where its links go, and anomalies in the sender.

<br>

### 🎭 Deepfake Detection

<img src="readme/deepfake.jpg" alt="Audio deepfake verdict" width="100%">

- **Audio:** AI-generated or human voice
- **Video:** sampled frames scored together
- **Image:** through the Chrome extension or a chat attachment in the simulator
- A written explanation accompanies the verdict; the detection model decides it

<br>

### 📞 Voice Intercept

<img src="readme/voice-live.jpg" alt="A live call flagged while it happens" width="100%">

- Speech from a call is scored for urgency, requests for OTPs or passwords, payment pressure and impersonating authority
- The transcript and score appear live
- **Kill Signal** hangs up a simulated call
- It reads **what** is said. It does not verify who is speaking

<br>

### 📱 Phone Simulator — _No Twilio account required_

<img src="readme/phone-simulator.jpg" alt="Phone simulator with a call and a WhatsApp message" width="100%">

- Play the caller by typing or using the microphone (browser speech-to-text, best in Chrome)
- Send SMS or WhatsApp text, links, images, audio or video and get the reply in the chat
- Open Voice Intercept in a second tab, or a second login, and watch the call live

<br>

### 🧠 Explainable AI

<img src="readme/xai.jpg" alt="SHAP token attribution for a URL" width="100%">

SHAP shows which parts of a link pushed the model towards its verdict. The final score mixes rules (40%) and model (60%). On the free server, long text can time out and return the score without the breakdown.

<br>

### 💉 Prompt Guard

<img src="readme/prompt-guard.jpg" alt="Prompt injection detected" width="100%">

47 patterns in 5 categories: role manipulation, information extraction, jailbreaks, encoding tricks and command injection.

<br>

### 📊 Mitigation Reports

<img src="readme/mitigation.jpg" alt="Mitigation center with an executive summary" width="100%">

Pulls together what the channels caught into a summary and prioritised recommendations, exportable as PDF. Falls back to a template when the LLM is unavailable.

<br>

### 🧩 Chrome Extension — PhishGuard

<img src="readme/extension-warning.jpg" alt="Extension warning page for a dangerous link" width="100%">

<br>

<img src="readme/extension-deepfake.jpg" alt="Extension deepfake result for an image" width="100%">

- Stops navigation to risky URLs and explains why
- Right-click an image, video or audio clip to check it
- Watches text boxes for prompt injection
- Adds a warning banner to suspicious Gmail messages

The extension currently talks to a backend on `localhost:7860`, so run the backend locally to use it.

---

## 🗺️ End-to-End User Flow

```
                      ┌─────────────────────────┐
                      │  Something looks fishy   │
                      └────────────┬────────────┘
                                   │
        ┌──────────────────┬───────┴────────┬──────────────────┐
        │                  │                │                  │
     A link            An email        A phone call       A media file
        │                  │                │                  │
        ▼                  ▼                ▼                  ▼
  URL heuristics     Text + links +    Speech → text →    Audio / video /
    + SHAP            sender check     phrase scoring     image models
        │                  │                │                  │
        └──────────────────┴───────┬────────┴──────────────────┘
                                   ▼
                     Risk score + reasons shown
                                   │
                    High risk? Warn, or cut the call
                                   │
                                   ▼
                      Mitigation report (PDF)
```

---

## 🤖 Models

| Model                                                     | Purpose                      |
| --------------------------------------------------------- | ---------------------------- |
| `cybersectony/phishing-email-detection-distilbert_v2.4.1` | Email intent, XAI            |
| `CrabInHoney/urlbert-tiny-v3-malicious-url-classifier`    | URL scoring                  |
| `Hemgg/Deepfake-audio-detection`                          | AI vs. human voice           |
| `Wvolf/ViT_Deepfake_Detection`                            | Image and video frames       |
| `prithivMLmods/Deep-Fake-Detector-v2-Model`               | Fallback for image and video |

---

## 🚀 Local Setup

Needs Python 3.11 and Node 20.

```bash
cd backend
python3.11 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python -m src.main                  # http://localhost:7860, API docs at /docs

cd ../frontend
npm install
npm run dev                         # http://localhost:5173
```

Set `VITE_API_URL=http://localhost:7860` in `frontend/.env`. The first scan is slow while models download.

**Extension:** open `chrome://extensions`, enable Developer mode, choose **Load unpacked** and pick the `extension` folder.

Tests (from `backend/`): `pip install pytest "httpx<0.28" && pytest tests/`

## 📦 Deploy

**Backend → Hugging Face Docker Space.** Upload `Dockerfile`, `README.md`, `requirements.txt`, `.dockerignore` and `src/` from `backend/`, then add the settings below as Space secrets. Health check: `GET /health`. Expect the models to need about 1.5 GB of RAM, so 512 MB hosts won't work.

**Frontend → Vercel.** Deploy the `frontend` folder with `VITE_API_URL` and `VITE_GOOGLE_CLIENT_ID` set, then add the site to `CORS_ORIGINS` and to the Google OAuth client's authorised origins.

## 🔑 Settings (`backend/.env`)

| Variable                                                                                                             | Needed for                                                            |
| -------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| `AUTH_SECRET`                                                                                                        | Keeping users signed in across restarts                               |
| `ALLOWED_EMAILS`                                                                                                     | Limiting access to these Google accounts (turns password sign-in off) |
| `GOOGLE_CLIENT_ID`                                                                                                   | Google Sign-In; same value as `VITE_GOOGLE_CLIENT_ID`                 |
| `CORS_ORIGINS`                                                                                                       | The frontend's address, when hosted                                   |
| `MONGO_CONNECTION_STRING`                                                                                            | Permanent accounts (otherwise kept in memory)                         |
| `GROQ_API_KEY`, `GROQ_MODEL`                                                                                         | Written explanations and reports                                      |
| `PHISHTANK_API_KEY`                                                                                                  | PhishTank lookups                                                     |
| `ENABLE_PHONE_SIMULATOR`                                                                                             | `false` turns the simulator off                                       |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER`, `TWILIO_WHATSAPP_NUMBER`, `ALERT_RECIPIENT_NUMBER` | Real calls and alerts                                                 |
| `TWILIO_VALIDATE_SIGNATURES`                                                                                         | Set to `true` when using Twilio                                       |

---

<div align="center">

**🌐 Live at [cryptix-kes.vercel.app](https://cryptix-kes.vercel.app)**

</div>
