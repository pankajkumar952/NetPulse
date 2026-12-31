# ⚡ NetPulse AI — Intelligent Website, API & Network Monitoring

\<p align="center">
&#x20; \<img src="[https://img.shields.io/badge/NetPulse-AI-00C9A7?style=for-the-badge&logo=activitypub&logoColor=white](https://img.shields.io/badge/NetPulse-AI-00C9A7?style=for-the-badge\&logo=activitypub\&logoColor=white)" />
&#x20; \<img src="[https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge\&logo=python\&logoColor=white)" />
&#x20; \<img src="[https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge\&logo=fastapi\&logoColor=white)" />
&#x20; \<img src="[https://img.shields.io/badge/Groq-AI-orange?style=for-the-badge](https://img.shields.io/badge/Groq-AI-orange?style=for-the-badge)" />
&#x20; \<img src="[https://img.shields.io/badge/Supabase-Database-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white](https://img.shields.io/badge/Supabase-Database-3ECF8E?style=for-the-badge\&logo=supabase\&logoColor=white)" />
&#x20; \<img src="[https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge\&logo=docker\&logoColor=white)" />
&#x20; \<img src="[https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)" />
\</p>

\<p align="center">
&#x20; \<b>Detect Early. Understand Faster. Recover Smarter.\</b>
\</p>

\<p align="center">
&#x20; An intelligent monitoring and incident management platform combining statistical anomaly detection, AI-powered root-cause analysis, and automated recovery.
\</p>

\<p align="center">
&#x20; \<a href="[https://netpulse-ai-api.onrender.com/](https://netpulse-ai-api.onrender.com/)">
&#x20;   \<img src="[https://img.shields.io/badge/🚀\_LIVE_DEMO-Open_NetPulse_AI-00C9A7?style=for-the-badge&logo=render&logoColor=white](https://img.shields.io/badge/🚀_LIVE_DEMO-Open_NetPulse_AI-00C9A7?style=for-the-badge\&logo=render\&logoColor=white)" />
&#x20; \</a>
&#x20; \<a href="[https://github.com/pankajkumar952/NetPulse](https://github.com/pankajkumar952/NetPulse)">
&#x20;   \<img src="[https://img.shields.io/badge/GitHub-Source_Code-181717?style=for-the-badge&logo=github](https://img.shields.io/badge/GitHub-Source_Code-181717?style=for-the-badge\&logo=github)" />
&#x20; \</a>
\</p>

---

## 🌐 Live Demo

\<details open>
\<summary>\<b>🚀 Explore NetPulse AI Live\</b>\</summary>

\<br/>

**Live Application:** [https://netpulse-ai-api.onrender.com/](https://netpulse-ai-api.onrender.com/)

**Deployment:** Render
**Backend:** FastAPI
**Frontend:** HTML, CSS, JavaScript

Explore the monitoring dashboard, manage monitoring targets, view incidents, and experience the platform's monitoring and recovery interface.

\</details>

---

## 🌐 Overview

**NetPulse AI** is an intelligent monitoring platform designed to monitor websites, APIs, and network endpoints while identifying unusual performance patterns and potential infrastructure failures.

Unlike traditional monitoring systems, NetPulse AI goes beyond simply detecting failures. It combines:

- 📡 Continuous website, API, and TCP monitoring.
- 📊 Rolling Z-score statistical anomaly detection.
- 🤖 Groq-powered AI root-cause analysis.
- 🧠 Automatic rule-based fallback analysis.
- 🔄 Cooldown-protected automated recovery.
- 📈 Interactive monitoring and incident dashboard.
- 💾 Persistent incident management using Supabase.

The goal is to transform monitoring from passive alerting into intelligent incident detection, investigation, and recovery.

## ✨ Key Features

| Feature                   | Description                                                   |
| ------------------------- | ------------------------------------------------------------- |
| 📡 Continuous Monitoring  | Monitor HTTP, HTTPS, and TCP endpoints.                       |
| 📊 Anomaly Detection      | Detect unusual latency patterns using rolling Z-scores.       |
| 🤖 AI Root-Cause Analysis | Investigate incidents using Groq AI.                          |
| 🧠 Intelligent Fallback   | Rule-based analysis when AI is unavailable.                   |
| 🔄 Automated Recovery     | Execute configurable recovery webhooks.                       |
| 🛡️ Recovery Protection   | Prevent repeated recovery attempts using cooldowns and locks. |
| 📈 Interactive Dashboard  | Visualize target health, incidents, and recovery activity.    |
| 🔐 Authentication         | Bearer-session authentication and login rate limiting.        |
| 💾 Incident Persistence   | Optional Supabase PostgreSQL integration.                     |
| 🐳 Containerization       | Docker-based application deployment.                          |
| ⚙️ CI/CD                  | Automated validation using GitHub Actions.                    |

---

## 🧠 Core Capabilities

### 1. 📊 Statistical Anomaly Detection

**Implementation:** `backend/app/detector.py`

NetPulse AI uses rolling statistical analysis to identify abnormal monitoring behavior.

**Detection mechanism:**

- Rolling baseline using `deque(maxlen=50)`.
- Z-score anomaly threshold of `2.5`.
- Five-sample warm-up period.
- Independent baseline tracking for each target.
- Noise-floor protection to reduce false positives.

**Noise-floor calculation:**

```python
max(raw_std, avg * 0.05, 1.0)
```

This approach identifies unusual latency variations while reducing false alerts caused by extremely stable baseline measurements.

### 2. 🤖 AI-Powered Root-Cause Analysis

**Implementation:** `backend/app/analyzer.py`

Integrates Groq AI using the `openai/gpt-oss-20b` model to investigate monitoring incidents and generate potential root-cause explanations.

**Intelligent fallback mechanism:**

- Uses Groq when `GROQ_API_KEY` is configured.
- Automatically switches to deterministic rule-based analysis when AI is unavailable.
- Tracks the analysis source through `analysis_source`.

**Supported analysis sources:**

- `groq`
- `rule_based_fallback`

This ensures incident analysis remains available even when the external AI service cannot be accessed.

### 3. 🔄 Cooldown-Guarded Automated Recovery

**Implementation:** `backend/app/recovery.py`

Provides controlled recovery operations through configurable webhooks.

**Key mechanisms:**

- Atomic per-target locking using `asyncio.Lock`.
- Configurable recovery cooldown.
- Dry-run recovery simulation.
- Webhook-based recovery execution.
- HTTP 2xx responses marked as `executed`.
- Non-2xx responses and execution errors marked as `failed`.

These protections help prevent duplicate recovery operations and uncontrolled execution attempts.

### 4. 🌍 Website, API & Network Monitoring

Supports multiple monitoring target types:

- HTTP endpoints.
- HTTPS endpoints.
- TCP host and port combinations.
- Environment-configured infrastructure targets.
- User-added monitoring targets.

**Security protections:**

- HTTP redirects are not followed.
- DNS validation for user-added HTTP targets.
- DNS revalidation before every probe.
- Configurable maximum monitoring targets.

> Only monitor endpoints and infrastructure you own or are authorized to test.

### 5. 💾 Incident Management & Persistence

Optional Supabase PostgreSQL integration provides persistent incident storage.

- Saves monitoring incidents.
- Restores persisted incidents after application restarts.
- Supports local operation without Supabase.
- Prevents repeated incident processing through configurable cooldowns.

### 6. 📈 Interactive Monitoring Dashboard

A standalone frontend built with HTML, CSS, and JavaScript.

**Dashboard capabilities:**

- Demo Mode without a backend connection.
- Live FastAPI backend connectivity.
- Target health monitoring.
- Incident history.
- Monitoring target management.
- Recovery activity tracking.
- HTML escaping through `escapeHtml()` for XSS protection.

---

## 🏗️ System Architecture

NetPulse AI follows a modular architecture connecting monitoring, statistical detection, AI analysis, recovery, and incident storage.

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

    G --> I[Root-Cause Analysis]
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

### 🔁 Monitoring Workflow

1. Collect telemetry from configured monitoring targets.
2. Calculate rolling statistical baselines.
3. Detect anomalies using Z-score analysis.
4. Generate incident analysis using Groq AI or rule-based fallback.
5. Execute recovery operations according to configured policies.
6. Store incident information when persistence is enabled.
7. Display monitoring status and incident history on the dashboard.

---

## 🛠️ Technology Stack

| Category             | Technologies                |
| -------------------- | --------------------------- |
| Programming Language | Python 3.11+                |
| Backend Framework    | FastAPI                     |
| AI Integration       | Groq API, GPT-OSS-20B       |
| Anomaly Detection    | Rolling Statistics, Z-score |
| Database             | SQLite, Supabase PostgreSQL |
| Frontend             | HTML5, CSS3, JavaScript     |
| Authentication       | Bearer Sessions             |
| Async Processing     | Python asyncio              |
| Testing              | Pytest                      |
| Containerization     | Docker                      |
| CI/CD                | GitHub Actions              |
| Deployment           | Render                      |

---

## 📂 Project Structure

```text
NetPulse/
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
├── Dockerfile
├── render.yaml
├── .env.example
└── README.md
```

---

## 🚀 Getting Started

Follow these steps to run NetPulse AI locally.

### Prerequisites

Make sure you have:

- Python 3.11 or later.
- Git.
- A modern web browser.
- Groq API key (optional).
- Supabase account (optional).

### 1. Clone the Repository

```bash
git clone https://github.com/pankajkumar952/NetPulse.git

cd NetPulse
```

### 2. Create a Virtual Environment

```bash
cd backend

python -m venv .venv
```

**Windows (PowerShell):**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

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

**🔐 Security Guidelines**

- Use a unique and strong admin password.
- Never commit your `.env` file.
- Never expose API keys or database service credentials.
- Groq and Supabase integrations are optional.

### 5. Start the Backend

Run from the `backend` directory:

```bash
uvicorn app.main:app --reload --port 8000
```

Open the monitoring dashboard:

[**http://127.0.0.1:8000/**](http://127.0.0.1:8000/)

FastAPI automatically serves the frontend dashboard.

### 6. Generate Test Monitoring Traffic

Open another terminal:

```bash
cd NetPulse/backend

python simulator.py --iterations 20 --delay 1
```

For standalone network probing:

```bash
python probe_runner.py --interval 5
```

---

## ⚙️ Configuration Reference

| Environment Variable        | Purpose                               |
| --------------------------- | ------------------------------------- |
| `GROQ_API_KEY`              | Enables AI-powered incident analysis. |
| `SUPABASE_URL`              | Supabase project URL.                 |
| `SUPABASE_SERVICE_KEY`      | Supabase service credentials.         |
| `AUTOPROBE_ENABLED`         | Enables automatic monitoring.         |
| `AUTOPROBE_INTERVAL`        | Monitoring interval in seconds.       |
| `AUTOPROBE_TARGETS`         | Default TCP monitoring targets.       |
| `RECOVERY_COOLDOWN_SECONDS` | Recovery cooldown duration.           |
| `INCIDENT_COOLDOWN_SECONDS` | Incident processing cooldown.         |
| `MAX_TARGETS`               | Maximum monitoring targets.           |
| `ALLOWED_ORIGINS`           | Allowed browser origins.              |

---

## 🔌 API Endpoints

NetPulse AI exposes RESTful endpoints through FastAPI.

| Method | Endpoint                       | Description                         |
| ------ | ------------------------------ | ----------------------------------- |
| GET    | `/`                            | Serves monitoring dashboard.        |
| GET    | `/health`                      | Public application health.          |
| GET    | `/api/config`                  | Public UI configuration.            |
| GET    | `/api/metrics`                 | Target metrics and recovery counts. |
| GET    | `/api/targets`                 | Latest target status.               |
| POST   | `/api/targets`                 | Add monitoring target.              |
| DELETE | `/api/targets/{name}`          | Remove user-added target.           |
| GET    | `/api/incidents`               | Retrieve recent incidents.          |
| DELETE | `/api/incidents`               | Clear in-memory incident log.       |
| POST   | `/api/recovery/reset/{target}` | Reset target recovery cooldown.     |
| POST   | `/api/ingest`                  | Submit monitoring telemetry.        |

**Authentication:** Protected endpoints require a valid bearer session.

**Important:** The `DELETE /api/incidents` endpoint clears the in-memory incident log only. Existing Supabase records remain unchanged and may reappear after an application restart.

---

## 🧪 Testing & Validation

### Run Automated Tests

Execute from the repository root:

```bash
PYTHONPATH=backend pytest backend/tests -v
```

### Validate Local Configuration

Execute from the backend directory:

```powershell
python setup_check.py
```

The setup checker validates:

- Python environment.
- Required project files.
- Optional integrations.
- Groq API configuration when provided.
- Backend setup requirements.

Secret values are never printed.

### GitHub Actions CI/CD

The configured GitHub Actions workflow performs:

- Python compilation checks.
- Automated Pytest execution.
- Inline JavaScript syntax validation.
- Docker image build validation.

---

## ☁️ Deployment

### Deploy Using Render

1. Push the project to GitHub.
2. Visit [Render](https://render.com/).
3. Select **New + → Blueprint**.
4. Connect your repository: `pankajkumar952/NetPulse`.
5. Render detects the existing `render.yaml`.
6. Configure authentication credentials.
7. Add optional Groq and Supabase environment variables.
8. Deploy the application.

### Optional Supabase Integration

1. Create a project on [Supabase](https://supabase.com/).
2. Open the SQL Editor.
3. Execute `supabase/schema.sql`.
4. Configure `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`.

### Deployment Considerations

Render's free filesystem is ephemeral. SQLite sessions and dashboard-added targets can be lost after restarts.

- Environment-configured monitoring targets remain available.
- The admin account is recreated from environment variables at startup.
- Supabase can preserve incidents when configured.

---

## 🔐 Security

NetPulse AI incorporates multiple security mechanisms:

- Strong admin password validation.
- Login rate limiting.
- Bearer-session authentication.
- Registration disabled by default.
- HTML escaping against XSS.
- DNS validation for user-added HTTP targets.
- DNS revalidation before monitoring probes.
- No automatic HTTP redirect following.
- Per-target recovery locks.
- Configurable recovery cooldown protection.

Security is treated as an essential part of monitoring and automated recovery.

---

## 🔮 Future Enhancements

- Advanced anomaly detection models.
- Historical monitoring analytics.
- Multi-channel incident notifications.
- Advanced incident correlation.
- Extended monitoring visualizations.
- Additional automated recovery integrations.
- Multi-user role-based access control.

---

## 👨‍💻 Author

\<p align="center">   \<b>Er. Pankaj Kumar\</b>   \<br/>   Full Stack Developer | Software Engineer | AI Enthusiast   \<br/>\<br/>   \<a href="[https://github.com/pankajkumar952](https://github.com/pankajkumar952)">     \<img src="[https://img.shields.io/badge/GitHub-Pankaj%20Kumar-181717?style=for-the-badge&logo=github](https://img.shields.io/badge/GitHub-Pankaj%20Kumar-181717?style=for-the-badge\&logo=github)" />   \</a>   \<a href="[https://www.linkedin.com/in/pankaj-kumar-0b82a8238/](https://www.linkedin.com/in/pankaj-kumar-0b82a8238/)">     \<img src="[https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=for-the-badge&logo=linkedin](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=for-the-badge\&logo=linkedin)" />   \</a> \</p>

**Repository:** [NetPulse AI – GitHub](https://github.com/pankajkumar952/NetPulse)

**Live Application:** [https://netpulse-ai-api.onrender.com/](https://netpulse-ai-api.onrender.com/)

---

## 📜 License

This project is licensed under the **MIT License**.

Copyright © 2026 Er. Pankaj Kumar.

---

\<p align="center">
&#x20; \<b>⚡ NetPulse AI\</b>
&#x20; \<br/>
&#x20; \<i>Detect Early. Understand Faster. Recover Smarter.\</i>
&#x20; \<br/>\<br/>
&#x20; Made with ❤️ by \<b>Er. Pankaj Kumar\</b>
\</p>
