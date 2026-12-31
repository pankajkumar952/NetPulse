

\<h1 align="center">⚡ NetPulse AI\</h1>

\<p align="center">
&#x20; \<strong>Intelligent Website, API & Network Monitoring Platform\</strong>
\</p>

\<p align="center">
&#x20; AI-Powered Monitoring • Anomaly Detection • Root-Cause Analysis • Automated Recovery
\</p>

\<p align="center">
&#x20; \<a href="[https://netpulse-ai-api.onrender.com/](https://netpulse-ai-api.onrender.com/)">Live Demo\</a> •
&#x20; \<a href="[https://github.com/pankajkumar952/NetPulse](https://github.com/pankajkumar952/NetPulse)">GitHub Repository\</a>
\</p>

---

## 📌 About

NetPulse AI is an intelligent monitoring platform designed to monitor websites, APIs, and network endpoints. It combines statistical anomaly detection, AI-powered root-cause analysis, and automated recovery workflows to help identify performance issues and respond to incidents efficiently.

The platform integrates Groq AI for incident analysis, rule-based fallback mechanisms, webhook-based recovery, and an interactive monitoring dashboard.

## ✨ Key Features

- **Multi-Target Monitoring:** Monitor websites, APIs, and TCP network endpoints.
- **Anomaly Detection:** Identify unusual response-time patterns using rolling Z-score analysis.
- **AI Root-Cause Analysis:** Analyze detected anomalies using Groq AI.
- **Rule-Based Fallback:** Maintain incident analysis when AI services are unavailable.
- **Automated Recovery:** Trigger webhook-based recovery actions with cooldown protection.
- **Interactive Dashboard:** Monitor endpoint health, performance, incidents, and recovery activity.
- **Secure Authentication:** Bearer-session authentication and login rate limiting.
- **Incident Persistence:** Optional Supabase PostgreSQL integration.
- **Docker Support:** Containerized application deployment.
- **Automated Testing:** Pytest-based testing and GitHub Actions workflows.

## 🧠 Anomaly Detection Engine

NetPulse AI uses rolling statistical analysis to identify unusual endpoint response-time behavior.

- Maintains a rolling baseline of up to 50 latency samples.
- Uses a five-sample warm-up period.
- Calculates Z-scores to detect unusual latency deviations.
- Uses a threshold of 2.5 for anomaly detection.
- Maintains independent statistical baselines for monitoring targets.
- Applies a noise floor to help reduce false-positive alerts.

## 🤖 AI-Powered Root-Cause Analysis

Groq AI integration helps investigate detected monitoring anomalies and generate incident insights.

- AI-powered incident analysis.
- Potential root-cause identification.
- Automatic rule-based fallback when AI analysis is unavailable.
- Analysis source tracking through `groq` and `rule_based_fallback`.

## 🔄 Automated Recovery

NetPulse AI supports controlled recovery workflows through configurable webhooks.

- Webhook-based recovery execution.
- Cooldown protection against repeated recovery attempts.
- Dry-run support.
- Asynchronous locking for recovery operations.
- Execution status tracking for successful and failed recovery actions.

## 🛠️ Technology Stack

| Category         | Technologies           |
| ---------------- | ---------------------- |
| Backend          | Python, FastAPI        |
| AI Integration   | Groq AI                |
| Database         | Supabase, PostgreSQL   |
| Frontend         | HTML, CSS, JavaScript  |
| Monitoring       | HTTP, HTTPS, TCP       |
| Containerization | Docker, Docker Compose |
| Testing          | Pytest                 |
| CI/CD            | GitHub Actions         |
| Deployment       | Render                 |

## 🏗️ Project Structure

```text
NetPulse/
│
├── .github/
│   └── workflows/
│
├── backend/
│   ├── app/
│   ├── tests/
│   └── requirements.txt
│
├── frontend/
│   ├── HTML
│   ├── CSS
│   └── JavaScript
│
├── supabase/
│   └── Database configuration
│
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── render.yaml
├── LICENSE
└── README.md
```

## 🚀 Getting Started

### Prerequisites

Make sure you have installed:

- Python 3.11 or later
- Git
- Docker Desktop (optional)

### 1. Clone the Repository

```bash
git clone https://github.com/pankajkumar952/NetPulse.git
```

### 2. Navigate to the Project

```bash
cd NetPulse
```

### 3. Configure Environment Variables

Create your environment file using the example configuration:

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**Linux / macOS**

```bash
cp .env.example .env
```

Configure the required credentials in `.env` according to `.env.example`.

Typical integrations include:

- Groq API credentials.
- Supabase project URL.
- Supabase service key.

Keep all credentials private. Never commit your `.env` file to GitHub.

### 4. Install Backend Dependencies

```bash
cd backend
python -m venv venv
```

Activate the virtual environment.

**Windows PowerShell**

```powershell
.\venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 5. Run the Backend

From the `backend` directory:

```bash
uvicorn app.main:app --reload
```

The backend will be available at:

```text
http://127.0.0.1:8000
```

### 6. Run with Docker

You can also start the application using Docker Compose from the project root:

```bash
docker compose up --build
```

To stop the containers:

```bash
docker compose down
```

## 🧪 Testing

Run the backend test suite from the backend directory:

```bash
pytest
```

## 🔐 Security

- Bearer-session authentication.
- Login rate limiting.
- Registration disabled by default.
- Monitoring target DNS validation and revalidation.
- HTTP redirects are not automatically followed.
- Sensitive credentials are stored through environment variables.

## 🌐 Live Demo

\<p align="center">
&#x20; \<a href="[https://netpulse-ai-api.onrender.com/](https://netpulse-ai-api.onrender.com/)">
&#x20;   \<strong>🚀 Explore NetPulse AI\</strong>
&#x20; \</a>
\</p>

## 👨‍💻 Author

\<p align="center">   \<strong>Er. Pankaj Kumar\</strong>   \<br>   \<a href="[https://github.com/pankajkumar952](https://github.com/pankajkumar952)">GitHub\</a> •   \<a href="[https://www.linkedin.com/in/pankaj-kumar-0b82a8238/](https://www.linkedin.com/in/pankaj-kumar-0b82a8238/)">LinkedIn\</a> \</p>

## 📄 License

This project is licensed under the [MIT License](LICENSE).

---

\<p align="center">
&#x20; \<strong>Built with ❤️ by Er. Pankaj Kumar\</strong>
&#x20; \<br>
&#x20; \<i>Making monitoring smarter with AI and automation.\</i>
\</p>

