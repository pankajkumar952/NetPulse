# ⚡ NetPulse AI — Intelligent Website, API & Network Monitoring

\<p align="center">
&#x20; \<b>AI-Powered Monitoring • Anomaly Detection • Root-Cause Analysis • Automated Recovery\</b>
\</p>

\<p align="center">
&#x20; \<img src="[https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge\&logo=python\&logoColor=white)" />
&#x20; \<img src="[https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge\&logo=fastapi\&logoColor=white)" />
&#x20; \<img src="[https://img.shields.io/badge/AI-Groq-orange?style=for-the-badge](https://img.shields.io/badge/AI-Groq-orange?style=for-the-badge)" />
&#x20; \<img src="[https://img.shields.io/badge/Database-Supabase-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white](https://img.shields.io/badge/Database-Supabase-3ECF8E?style=for-the-badge\&logo=supabase\&logoColor=white)" />
&#x20; \<img src="[https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)" />
\</p>

\<p align="center">
&#x20; \<b>NetPulse AI\</b> is an intelligent monitoring platform that detects abnormal behavior across websites, APIs, and network endpoints, investigates potential root causes using AI, and supports automated recovery through configurable actions.
\</p>

---

## 🌐 Overview

NetPulse AI combines statistical anomaly detection, AI-powered incident analysis, and automated recovery into a unified monitoring platform.

Unlike traditional monitoring systems that simply report failures, NetPulse AI helps identify unusual patterns, understand potential causes, and respond through controlled recovery workflows.

### ✨ Key Highlights

- 📡 **Continuous Monitoring** — Monitor websites, APIs, and TCP network endpoints.
- 📊 **Anomaly Detection** — Rolling statistical analysis using Z-score-based detection.
- 🤖 **AI Root-Cause Analysis** — Groq-powered incident investigation with automatic rule-based fallback.
- 🔄 **Automated Recovery** — Cooldown-protected recovery actions through webhooks.
- 📈 **Live Dashboard** — Monitor target health, incidents, and recovery activity.
- 🔐 **Secure Authentication** — Bearer-session authentication and login rate limiting.
- 💾 **Incident Persistence** — Optional Supabase PostgreSQL integration.
- 🐳 **Docker & CI/CD** — Container build checks and automated GitHub Actions workflows.

---

## 🖥️ Dashboard

The standalone dashboard provides a centralized interface for monitoring target health, tracking incidents, and managing recovery operations.

**Dashboard capabilities:**

- Live target health monitoring.
- Incident history and investigation.
- Target management.
- Recovery status and execution counts.
- Demo Mode and live backend connectivity.

---

## 🧠 Core Features

### 1. Statistical Anomaly Detection

Implemented in `backend/app/detector.py`.

NetPulse AI uses rolling statistical analysis to identify abnormal monitoring behavior.

- Rolling baseline using `deque(maxlen=50)`.
- Z-score anomaly threshold of `2.5`.
- Five-sample warm-up period.
- Noise floor to minimize false positives.
- Independent baseline tracking for each monitoring target.

**Noise floor calculation:**

`max(raw_std, avg * 0.05, 1.0)`

This helps prevent false alarms when monitoring targets have stable or nearly flat response times.

### 2. AI-Powered Root-Cause Analysis

Implemented in `backend/app/analyzer.py`.

Uses Groq's `openai/gpt-oss-20b` model to analyze incidents and generate potential root-cause explanations.

**Intelligent fallback mechanism:**

- Groq analysis when `GROQ_API_KEY` is configured.
- Deterministic rule-based analysis when AI is unavailable.
- Tracks the analysis source using `analysis_source`:
  - `groq`
  - `rule_based_fallback`

### 3. Automated Recovery Engine

Implemented in `backend/app/recovery.py`.

Provides controlled recovery operations to reduce repeated failures and recovery storms.

- Atomic per-target locking with `asyncio.Lock`.
- Configurable recovery cooldown.
- Dry-run recovery simulation.
- Webhook-based recovery execution.
- HTTP 2xx responses marked as `executed`.
- Non-2xx responses and errors marked as `failed`.

### 4. Continuous Network Monitoring

NetPulse AI supports monitoring of:

- Public HTTP/HTTPS endpoints.
- TCP host and port combinations.
- Configured infrastructure targets.
- User-added monitoring targets.

Security measures include:

- HTTP redirects are not followed.
- User-added HTTP targets are checked against non-public DNS resolutions.
- DNS is revalidated before every probe.
- Configurable maximum monitoring targets.

Only monitor systems and endpoints you own or are authorized to test.

### 5. Persistent Incident Management

Optional Supabase PostgreSQL integration provides incident persistence.

- Saves monitoring incidents.
- Restores incidents after application restarts.
- Keeps database integration optional for local demo environments.

### 6. Secure Monitoring Dashboard

The frontend is a zero-build standalone HTML application.

- No frontend build process required.
- Works in Demo Mode without a backend.
- Connects directly to the FastAPI backend.
- Uses HTML escaping through `escapeHtml()` to protect against XSS.
- Supports authenticated monitoring operations.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[Websites / APIs / TCP Targets] --> B[Monitoring Engine]
    B --> C[Telemetry Collection]
    C --> D[Rolling Z-Score Detector]
    D --> E{Anomaly Detected?}
    E -->|No| B
    E -->|Yes| F[Incident Analyzer]
    F --> G[Groq AI]
    F --> H[Rule-Based Fallback]
    G --> I[Root Cause Analysis]
    H --> I
    I --> J[Recovery Engine]
    J --> K[Cooldown & Lock Protection]
    K --> L[Dry Run / Recovery Webhook]
    I --> M[Incident Storage]
    M --> N[Supabase PostgreSQL]
    B --> O[FastAPI Dashboard]
    I --> O
    J --> O
```

---

## 🛠️ Technology Stack

| Category          | Technologies                |
| ----------------- | --------------------------- |
| Backend           | Python, FastAPI             |
| AI Integration    | Groq API, GPT-OSS-20B       |
| Anomaly Detection | Statistics, Rolling Z-score |
| Database          | SQLite, Supabase PostgreSQL |
| Frontend          | HTML, CSS, JavaScript       |
| Authentication    | Bearer Sessions             |
| Async Processing  | Python asyncio              |
| Testing           | Pytest                      |
| DevOps            | Docker, GitHub Actions      |
| Deployment        | Render                      |

---

## 📂 Project Structure

```text
NetPulse-AI/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── detector.py
│   │   ├── analyzer.py
│   │   ├── recovery.py
│   │   └── db.py
│   │
│   ├── tests/
│   ├── simulator.py
│   ├── probe_runner.py
│   ├── setup_check.py
│   └── requirements.txt
│
├── frontend/
│   └── index.html
│
├── supabase/
│   └── schema.sql
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── render.yaml
├── Dockerfile
├── .env.example
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- Git
- A web browser
- Optional: Groq API key
- Optional: Supabase project

### 1. Clone the Repository

```bash
git clone https://github.com/<your-username>/netpulse-ai.git
cd netpulse-ai
```

### 2. Create a Virtual Environment

```bash
cd backend
python -m venv .venv
```

**Windows:**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS/Linux:**

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file using `.env.example`.

```env
AUTH_ENABLED=true
AUTH_USERNAME=admin
AUTH_PASSWORD=your-unique-strong-password

ALLOW_REGISTRATION=false
SESSION_TTL_SECONDS=3600

LOGIN_RATE_LIMIT=5
LOGIN_RATE_WINDOW_SECONDS=60

GROQ_API_KEY=

SUPABASE_URL=
SUPABASE_SERVICE_KEY=

RECOVERY_COOLDOWN_SECONDS=60

AUTOPROBE_ENABLED=true
AUTOPROBE_INTERVAL=5

AUTOPROBE_TARGETS=dns-cloudflare=1.1.1.1:443,dns-google=8.8.8.8:443

MAX_TARGETS=100
INCIDENT_COOLDOWN_SECONDS=60

ALLOWED_ORIGINS=
```

**Important:** Set a unique, strong `AUTH_PASSWORD`. The backend refuses to start with an empty or known placeholder password. Never commit `.env` or expose service keys.

### 5. Run the Backend

```bash
uvicorn app.main:app --reload --port 8000
```

Open:

```text
http://127.0.0.1:8000/
```

FastAPI automatically serves the monitoring dashboard.

### 6. Generate Test Monitoring Traffic

Open another terminal:

```bash
cd netpulse-ai/backend

python simulator.py --iterations 20 --delay 1
```

For standalone probing:

```bash
python probe_runner.py --interval 5
```

---

## ✅ Validate Your Setup

Run the built-in environment checker:

```powershell
python setup_check.py
```

It validates:

- Python environment.
- Required project files.
- Optional integrations.
- Groq API configuration, when provided.
- Backend setup requirements.

Secret values are not printed.

---

## 🔌 API Endpoints

| Method | Endpoint                       | Description                        |
| ------ | ------------------------------ | ---------------------------------- |
| GET    | `/`                            | Monitoring dashboard               |
| GET    | `/health`                      | Public health status               |
| GET    | `/api/config`                  | Public UI configuration            |
| GET    | `/api/metrics`                 | Target metrics and recovery counts |
| GET    | `/api/targets`                 | Latest target status               |
| POST   | `/api/targets`                 | Add monitoring target              |
| DELETE | `/api/targets/{name}`          | Remove user-added target           |
| GET    | `/api/incidents`               | Retrieve recent incidents          |
| DELETE | `/api/incidents`               | Clear in-memory incident log       |
| POST   | `/api/recovery/reset/{target}` | Reset target recovery cooldown     |
| POST   | `/api/ingest`                  | Submit monitoring telemetry        |

**Note:** API endpoints requiring authentication use the configured bearer session. Clearing incidents through the DELETE endpoint clears the in-memory log; existing Supabase records are not deleted.

---

## ⚙️ Configuration & Integrations

| Variable                    | Purpose                        |
| --------------------------- | ------------------------------ |
| `GROQ_API_KEY`              | Enables AI-powered analysis    |
| `SUPABASE_URL`              | Supabase project URL           |
| `SUPABASE_SERVICE_KEY`      | Supabase service key           |
| `AUTOPROBE_ENABLED`         | Enables automatic probing      |
| `AUTOPROBE_INTERVAL`        | Probe interval in seconds      |
| `AUTOPROBE_TARGETS`         | Default TCP monitoring targets |
| `RECOVERY_COOLDOWN_SECONDS` | Recovery cooldown              |
| `INCIDENT_COOLDOWN_SECONDS` | Incident analysis cooldown     |
| `MAX_TARGETS`               | Maximum monitoring targets     |
| `ALLOWED_ORIGINS`           | Allowed browser origins        |

Groq and Supabase are optional. NetPulse AI can run locally using rule-based analysis without either integration.

---

## 🧪 Testing

Run the automated test suite from the repository root:

```bash
PYTHONPATH=backend pytest backend/tests -v
```

The GitHub Actions CI workflow also performs:

- Python compilation checks.
- Pytest execution.
- Inline JavaScript syntax validation.
- Docker image build validation.

---

## ☁️ Deployment

### Deploy Backend on Render

1. Push your project to GitHub.
2. Sign in to [Render](https://render.com/).
3. Select **New + → Blueprint**.
4. Connect your GitHub repository.
5. Render detects the configured `render.yaml`.
6. Configure your authentication credentials and optional integrations.
7. Deploy the application.

### Optional: Supabase Database

1. Create a project on [Supabase](https://supabase.com/).
2. Open SQL Editor.
3. Execute `supabase/schema.sql`.
4. Configure `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`.

**Deployment consideration:** Render's free filesystem is ephemeral. SQLite sessions and dashboard-added targets can be lost on restart. Environment-configured targets remain available, and Supabase can preserve incidents when configured.

---

## 🔐 Security Considerations

NetPulse AI incorporates several security protections:

- Strong admin password validation.
- Login rate limiting.
- Bearer-session authentication.
- Registration disabled by default.
- HTML escaping against XSS.
- DNS validation for user-added HTTP targets.
- DNS revalidation before probes.
- No automatic HTTP redirect following.
- Per-target recovery locks and cooldowns.

Keep all API keys, database credentials, and authentication secrets in environment variables.

---

## 🔮 Future Enhancements

- Advanced anomaly detection models.
- Historical performance analytics.
- Multi-channel incident notifications.
- Extended monitoring visualizations.
- More recovery integrations.
- Advanced incident correlation.
- Multi-user role-based access control.

---

## 👨‍💻 Author

**Er. Pankaj Kumar**

Full Stack Developer | Software Engineer | AI Enthusiast

\<p>   \<a href="[https://github.com/pankajkumar952](https://github.com/pankajkumar952)">     \<img src="[https://img.shields.io/badge/GitHub-Pankaj%20Kumar-181717?style=for-the-badge&logo=github](https://img.shields.io/badge/GitHub-Pankaj%20Kumar-181717?style=for-the-badge\&logo=github)" />   \</a>   \<a href="[https://www.linkedin.com/in/pankaj-kumar-0b82a8238/](https://www.linkedin.com/in/pankaj-kumar-0b82a8238/)">     \<img src="[https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=for-the-badge&logo=linkedin](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=for-the-badge\&logo=linkedin)" />   \</a> \</p>

---

## 📜 License

This project is licensed under the **MIT License**.

Copyright © 2026 Er. Pankaj Kumar.

---

\<p align="center">
&#x20; \<b>⚡ NetPulse AI — Detect Early. Understand Faster. Recover Smarter.\</b>
\</p>
