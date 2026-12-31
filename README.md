

\<h1 align="center">⚡ NetPulse AI\</h1>

\<p align="center">
&#x20; \<b>Intelligent Website, API & Network Monitoring Platform\</b>
\</p>

\<p align="center">
&#x20; Monitor endpoints, detect anomalies, investigate incidents with AI, and automate recovery.
\</p>

\<p align="center">
&#x20; \<a href="[https://netpulse-ai-api.onrender.com/](https://netpulse-ai-api.onrender.com/)">Live Demo\</a> •
&#x20; \<a href="[https://github.com/pankajkumar952/NetPulse](https://github.com/pankajkumar952/NetPulse)">GitHub Repository\</a>
\</p>

---

## 📌 About

NetPulse AI is an intelligent monitoring platform designed to monitor websites, APIs, and TCP endpoints. It uses rolling Z-score anomaly detection to identify unusual performance behavior, Groq-powered AI to analyze potential root causes, and webhook-based automation to support incident recovery.

The platform also includes a monitoring dashboard, rule-based fallback analysis, and optional Supabase persistence.

## ✨ Features

- **Multi-Target Monitoring:** Monitor HTTP, HTTPS, and TCP endpoints.
- **Anomaly Detection:** Identify unusual latency patterns using rolling Z-score analysis.
- **AI-Powered Analysis:** Use Groq AI to investigate detected anomalies and provide root-cause insights.
- **Rule-Based Fallback:** Continue analysis when AI services are unavailable.
- **Automated Recovery:** Trigger webhook-based recovery actions with cooldown protection.
- **Interactive Dashboard:** View monitoring status, response times, and incident information.
- **Persistent Storage:** Optional Supabase PostgreSQL integration.
- **Docker Support:** Run the application in a containerized environment.
- **Testing:** Automated tests using Pytest.
- **CI Workflow:** GitHub Actions integration.

## 🧠 Anomaly Detection

NetPulse AI uses a rolling statistical baseline to identify unusual response-time behavior.

\<ul>
&#x20; \<li>Maintains a rolling history of up to 50 latency samples.\</li>
&#x20; \<li>Uses a five-sample warm-up period before anomaly evaluation.\</li>
&#x20; \<li>Calculates Z-scores to identify unusual latency deviations.\</li>
&#x20; \<li>Uses a configurable threshold of 2.5 for anomaly detection.\</li>
&#x20; \<li>Maintains independent baselines for individual monitoring targets.\</li>
&#x20; \<li>Applies a noise floor to reduce false-positive alerts.\</li>
\</ul>

## 🤖 AI-Powered Root Cause Analysis

NetPulse AI integrates Groq AI to analyze detected monitoring anomalies.

- Generates AI-powered incident insights.
- Helps identify possible causes of performance degradation.
- Uses rule-based analysis when AI analysis is unavailable.
- Tracks the analysis source as `groq` or `rule_based_fallback`.

## 🔄 Automated Recovery

The platform supports automated recovery through webhook integration.

- Triggers configured webhook actions.
- Uses cooldown protection to prevent repeated recovery attempts.
- Supports dry-run execution.
- Uses asynchronous locking to protect recovery operations.
- Tracks recovery outcomes, including successful and failed executions.

## 🛠️ Technology Stack

\<table>
&#x20; \<tr>
&#x20;   \<th>Category\</th>
&#x20;   \<th>Technologies\</th>
&#x20; \</tr>
&#x20; \<tr>
&#x20;   \<td>Backend\</td>
&#x20;   \<td>Python, FastAPI\</td>
&#x20; \</tr>
&#x20; \<tr>
&#x20;   \<td>AI Integration\</td>
&#x20;   \<td>Groq AI\</td>
&#x20; \</tr>
&#x20; \<tr>
&#x20;   \<td>Database\</td>
&#x20;   \<td>Supabase, PostgreSQL\</td>
&#x20; \</tr>
&#x20; \<tr>
&#x20;   \<td>Frontend\</td>
&#x20;   \<td>HTML, CSS, JavaScript\</td>
&#x20; \</tr>
&#x20; \<tr>
&#x20;   \<td>Monitoring\</td>
&#x20;   \<td>HTTP, HTTPS, TCP Probes\</td>
&#x20; \</tr>
&#x20; \<tr>
&#x20;   \<td>Containerization\</td>
&#x20;   \<td>Docker\</td>
&#x20; \</tr>
&#x20; \<tr>
&#x20;   \<td>Testing\</td>
&#x20;   \<td>Pytest\</td>
&#x20; \</tr>
&#x20; \<tr>
&#x20;   \<td>CI/CD\</td>
&#x20;   \<td>GitHub Actions\</td>
&#x20; \</tr>
&#x20; \<tr>
&#x20;   \<td>Deployment\</td>
&#x20;   \<td>Render\</td>
&#x20; \</tr>
\</table>

## 🏗️ Project Architecture

\<pre>
NetPulse AI
│
├── Monitoring Engine
│   ├── HTTP / HTTPS Monitoring
│   ├── TCP Monitoring
│   └── Response Time Tracking
│
├── Anomaly Detection
│   ├── Rolling Baseline
│   ├── Z-Score Calculation
│   └── Anomaly Identification
│
├── AI Analysis
│   ├── Groq AI Integration
│   └── Rule-Based Fallback
│
├── Recovery Engine
│   ├── Webhook Integration
│   ├── Cooldown Protection
│   └── Dry-Run Support
│
├── Dashboard
│   ├── Monitoring Status
│   ├── Performance Insights
│   └── Incident Information
│
└── Database
&#x20;   └── Supabase / PostgreSQL
\</pre>

## 🚀 Getting Started

### Prerequisites

Make sure you have the following installed:

- Python 3.11 or later
- Git
- Docker (optional)

### 1. Clone the Repository

```bash
git clone https://github.com/pankajkumar952/NetPulse.git
```

### 2. Navigate to the Project Directory

```bash
cd NetPulse
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment:

**Windows PowerShell**

```powershell
.\venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create a `.env` file in the project root and configure the credentials required by your setup.

```env
GROQ_API_KEY=your_groq_api_key

SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_key
```

Supabase configuration is optional. Keep your API keys and credentials private. Never commit your `.env` file to GitHub.

### 6. Run the Application

Start the FastAPI application using the project's application entry point:

```bash
uvicorn main:app --reload
```

If your application entry point has a different module name, replace `main` with that module name.

Open the application at:

```text
http://127.0.0.1:8000
```

## 🧪 Testing

Run the automated test suite using:

```bash
pytest
```

## 🔐 Security Considerations

- Uses bearer-token-based session authentication.
- Includes login rate limiting.
- Registration is disabled by default.
- Validates and revalidates monitoring target DNS information.
- Does not automatically follow HTTP redirects.
- Keeps sensitive credentials outside the source code.

## 🌐 Live Demo

\<p align="center">
&#x20; \<a href="[https://netpulse-ai-api.onrender.com/](https://netpulse-ai-api.onrender.com/)">
&#x20;   \<b>🚀 Explore NetPulse AI\</b>
&#x20; \</a>
\</p>

## 👨‍💻 Author

\<p align="center">   \<b>Er. Pankaj Kumar\</b>   \<br>   \<a href="[https://github.com/pankajkumar952](https://github.com/pankajkumar952)">GitHub\</a> •   \<a href="[https://www.linkedin.com/in/pankaj-kumar-0b82a8238/](https://www.linkedin.com/in/pankaj-kumar-0b82a8238/)">LinkedIn\</a> \</p>

## 📄 License

This project is licensed under the MIT License.

---

\<p align="center">
&#x20; \<b>Built with ❤️ by Er. Pankaj Kumar\</b>
&#x20; \<br>
&#x20; \<i>Making monitoring smarter with AI and automation.\</i>
\</p>

