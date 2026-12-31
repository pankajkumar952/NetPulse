# ⚡ NetPulse AI — Intelligent Website, API & Network Monitoring

\<p align="center">
&#x20; \<b>Detect Early. Understand Faster. Recover Smarter.\</b>
\</p>

\<p align="center">
&#x20; AI-powered monitoring platform combining statistical anomaly detection, intelligent root-cause analysis, and automated recovery.
\</p>

\<p align="center">
&#x20; \<a href="[https://github.com/pankajkumar952/NetPulse](https://github.com/pankajkumar952/NetPulse)">
&#x20;   \<img src="[https://img.shields.io/badge/GitHub-NetPulse_AI-181717?style=for-the-badge&logo=github](https://img.shields.io/badge/GitHub-NetPulse_AI-181717?style=for-the-badge\&logo=github)" />
&#x20; \</a>
&#x20; \<img src="[https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge\&logo=python\&logoColor=white)" />
&#x20; \<img src="[https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge\&logo=fastapi\&logoColor=white)" />
&#x20; \<img src="[https://img.shields.io/badge/AI-Groq-orange?style=for-the-badge](https://img.shields.io/badge/AI-Groq-orange?style=for-the-badge)" />
&#x20; \<img src="[https://img.shields.io/badge/Database-Supabase-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white](https://img.shields.io/badge/Database-Supabase-3ECF8E?style=for-the-badge\&logo=supabase\&logoColor=white)" />
&#x20; \<img src="[https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)" />
\</p>

---

## 🌐 Overview

**NetPulse AI** is an AI-powered monitoring and incident management platform designed to monitor websites, APIs, and network endpoints.

It goes beyond traditional monitoring by combining rolling Z-score anomaly detection with AI-powered root-cause analysis and cooldown-guarded automated recovery.

The platform identifies unusual performance patterns, investigates potential causes using Groq AI, and supports recovery through configurable webhooks.

## ✨ Key Features

| Feature                   | Description                                             |
| ------------------------- | ------------------------------------------------------- |
| 📡 Continuous Monitoring  | Monitor websites, APIs, and TCP endpoints.              |
| 📊 Anomaly Detection      | Rolling Z-score detection with statistical baselines.   |
| 🤖 AI Root-Cause Analysis | Groq-powered incident investigation.                    |
| 🧠 Intelligent Fallback   | Rule-based analysis when AI is unavailable.             |
| 🔄 Automated Recovery     | Cooldown-protected webhook recovery.                    |
| 📈 Monitoring Dashboard   | Track target health, incidents, and recovery activity.  |
| 🔐 Authentication         | Secure bearer-session authentication and rate limiting. |
| 💾 Incident Persistence   | Optional Supabase PostgreSQL integration.               |
| 🐳 CI/CD Integration      | Docker build checks and GitHub Actions automation.      |

---

## 🧠 Core Capabilities

### 1. Statistical Anomaly Detection

Implemented in `backend/app/detector.py`.

NetPulse AI uses rolling statistical analysis to identify unusual monitoring behavior.

- Rolling baseline using `deque(maxlen=50)`.
- Z-score anomaly threshold of `2.5`.
- Five-sample warm-up period.
- Independent baseline tracking for each target.
- Noise-floor protection to reduce false positives.

**Noise floor calculation:**

```python
max(raw_std, avg * 0.05, 1.0)
```

This approach helps identify abnormal latency patterns while avoiding unnecessary alerts when baseline measurements remain stable.

### 2. AI-Powered Root-Cause Analysis

Implemented in `backend/app/analyzer.py`.

Uses Groq's `openai/gpt-oss-20b` model to analyze monitoring incidents and generate potential root-cause explanations.

**Intelligent fallback mechanism:**

- Uses Groq when `GROQ_API_KEY` is configured.
- Automatically switches to deterministic rule-based analysis when AI is unavailable.
- Reports the analysis source through `analysis_source`.

Supported analysis sources:

- `groq`
- `rule_based_fallback`

### 3. Cooldown-Guarded Automated Recovery

Implemented in `backend/app/recovery.py`.

Provides controlled recovery operations to prevent repeated recovery attempts.

- Atomic per-target locking using `asyncio.Lock`.
- Configurable recovery cooldown.
- Dry-run recovery simulation.
- Webhook-based recovery execution.
- HTTP 2xx responses marked as `executed`.
- Non-2xx responses and errors marked as `failed`.

### 4. Continuous Website & Network Monitoring

Supports multiple monitoring target types:

- HTTP endpoints.
- HTTPS endpoints.
- TCP host and port combinations.
- Configured infrastructure targets.
- User-added monitoring targets.

Security protections include:

- HTTP redirects are not followed.
- DNS validation for user-added HTTP targets.
- DNS revalidation before every probe.
- Configurable maximum monitoring targets.

Only monitor endpoints and infrastructure you own or are authorized to test.

### 5. Incident Management & Persistence

Optional Supabase PostgreSQL integration provides incident persistence.

- Saves monitoring incidents.
- Restores persisted incidents after application restarts.
- Supports local operation without Supabase.
- Prevents repeated incident processing through configurable cooldowns.

### 6. Interactive Monitoring Dashboard

A standalone, zero-build frontend built using HTML, CSS, and JavaScript.

- Demo Mode without a backend connection.
- Live FastAPI backend connectivity.
- Target health monitoring.
- Incident history.
- Target management.
- Recovery activity tracking.
- HTML escaping through `escapeHtml()` for XSS protection.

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

---

## 🛠️ Technology Stack

| Category             | Technologies                |
| -------------------- | --------------------------- |
| Programming Language | Python                      |
| Backend Framework    | FastAPI                     |
| AI Integration       | Groq API, GPT-OSS-20B       |
| Anomaly Detection    | Rolling Statistics, Z-score |
| Database             | SQLite, Supabase PostgreSQL |
| Frontend             | HTML5, CSS3, JavaScript     |
| Authentication       | Bearer Sessions             |
| Async Processing     | Python asyncio              |
| Testing              | Pytest                      |
| DevOps               | Docker, GitHub Actions      |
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

### Prerequisites

- Python 3.11 or later
- Git
- Web browser
- Groq API key (optional)
- Supabase account (optional)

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

**Security Note:**

- Set a unique and strong `AUTH_PASSWORD`.
- Never commit your `.env` file.
- Never expose API keys or database service credentials.
- Groq and Supabase integrations are optional.

### 5. Start the Backend

Run from the `backend` directory:

```bash
uvicorn app.main:app --reload --port 8000
```

Open the dashboard:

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

## ⚙️ Configuration

| Environment Variable        | Purpose                              |
| --------------------------- | ------------------------------------ |
| `GROQ_API_KEY`              | Enables AI-powered analysis          |
| `SUPABASE_URL`              | Supabase project URL                 |
| `SUPABASE_SERVICE_KEY`      | Supabase service credentials         |
| `AUTOPROBE_ENABLED`         | Enables automatic monitoring         |
| `AUTOPROBE_INTERVAL`        | Monitoring interval in seconds       |
| `AUTOPROBE_TARGETS`         | Default TCP monitoring targets       |
| `RECOVERY_COOLDOWN_SECONDS` | Recovery cooldown duration           |
| `INCIDENT_COOLDOWN_SECONDS` | Incident processing cooldown         |
| `MAX_TARGETS`               | Maximum number of monitoring targets |
| `ALLOWED_ORIGINS`           | Allowed browser origins              |

---

## 🔌 API Endpoints

| Method | Endpoint                       | Description                        |
| ------ | ------------------------------ | ---------------------------------- |
| GET    | `/`                            | Serves monitoring dashboard        |
| GET    | `/health`                      | Public application health          |
| GET    | `/api/config`                  | Public UI configuration            |
| GET    | `/api/metrics`                 | Target metrics and recovery counts |
| GET    | `/api/targets`                 | Latest target status               |
| POST   | `/api/targets`                 | Add monitoring target              |
| DELETE | `/api/targets/{name}`          | Remove user-added target           |
| GET    | `/api/incidents`               | Retrieve recent incidents          |
| DELETE | `/api/incidents`               | Clear in-memory incident log       |
| POST   | `/api/recovery/reset/{target}` | Reset target recovery cooldown     |
| POST   | `/api/ingest`                  | Submit monitoring telemetry        |

**Authentication:** Protected endpoints require a valid bearer session.

**Incident deletion:** The DELETE `/api/incidents` endpoint clears the in-memory incident log only. Existing Supabase records remain unchanged and may reappear after a restart.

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

### Deploy on Render

1. Push the project to GitHub.
2. Sign in to [Render](https://render.com/).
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

**Deployment Considerations:**

Render's free filesystem is ephemeral. SQLite sessions and dashboard-added targets can be lost after restarts.

- Environment-configured monitoring targets remain available.
- The admin account is recreated from environment variables at startup.
- Supabase can preserve incidents when configured.

---

## 🔐 Security

NetPulse AI includes multiple security mechanisms:

- Strong admin password validation.
- Login rate limiting.
- Bearer-session authentication.
- Registration disabled by default.
- HTML escaping against XSS.
- DNS validation for user-added HTTP targets.
- DNS revalidation before monitoring probes.
- No automatic HTTP redirect following.
- Per-target recovery locks.
- Configurable cooldown protection.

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

**Er. Pankaj Kumar**

Full Stack Developer | Software Engineer | AI Enthusiast

\<p align="center">   \<a href="[https://github.com/pankajkumar952](https://github.com/pankajkumar952)">     \<img src="[https://img.shields.io/badge/GitHub-Pankaj%20Kumar-181717?style=for-the-badge&logo=github](https://img.shields.io/badge/GitHub-Pankaj%20Kumar-181717?style=for-the-badge\&logo=github)" />   \</a>   \<a href="[https://www.linkedin.com/in/pankaj-kumar-0b82a8238/](https://www.linkedin.com/in/pankaj-kumar-0b82a8238/)">     \<img src="[https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=for-the-badge&logo=linkedin](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=for-the-badge\&logo=linkedin)" />   \</a> \</p>

**Repository:** [NetPulse AI – GitHub](https://github.com/pankajkumar952/NetPulse)

---

## 📜 License

This project is licensed under the MIT License.

Copyright © 2026 Er. Pankaj Kumar.

---

\<p align="center">
&#x20; \<b>⚡ NetPulse AI\</b>
&#x20; \<br/>
&#x20; \<i>Detect Early. Understand Faster. Recover Smarter.\</i>
\</p>
