import logging
import os
import re
import ast
import operator

import httpx

logger = logging.getLogger("netpulse.chatbot")

SUGGESTED_QUESTIONS = [
    "Who created this website?",
    "What is this website?",
    "How does it work?",
    "What are the benefits?",
    "What is the live status?",
]

SYSTEM_PROMPT = """You are the built-in AI assistant for NetPulse AI (created by Er. Pankaj Kumar).
Always answer in clear, concise English only.
Key facts:
- Creator / Author: Er. Pankaj Kumar (MIT License, 2026).
- NetPulse AI is an AI-powered website, API, and network monitoring dashboard with safe automated recovery.
- It collects latency and error-rate telemetry, detects anomalies using rolling Z-score, performs root-cause triage, and logs incidents.
- Groq AI provides triage when configured; deterministic rule-based fallback is used otherwise.
- Recovery is protected by a per-target cooldown to prevent repeated restart storms.
- The core stack is Python 3.11, FastAPI, HTML, Tailwind CSS, Vanilla JavaScript, optional Groq, optional Supabase, Docker, and GitHub Actions.
"""


def _local_answer(message: str, stats: dict) -> str:
    q = message.lower()

    if q.strip().strip("!?.") in {"hi", "hello", "hey", "good morning", "good evening"}:
        return "Hello! I am the NetPulse AI Assistant. I can help with this dashboard, NetPulse live status, and general questions."

    if re.fullmatch(r"what is \d+\s*[+*/-]\s*\d+\?", q.strip()):
        expression = re.sub(r"[^0-9+\-*/().]", "", q.strip().rstrip("?"))
        try:
            operations = {
                ast.Add: operator.add,
                ast.Sub: operator.sub,
                ast.Mult: operator.mul,
                ast.Div: operator.truediv,
            }

            def calculate(node):
                if isinstance(node, ast.Expression):
                    return calculate(node.body)
                if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                    return node.value
                if isinstance(node, ast.BinOp) and type(node.op) in operations:
                    return operations[type(node.op)](calculate(node.left), calculate(node.right))
                raise ValueError("Unsupported expression")

            result = calculate(ast.parse(expression, mode="eval"))
            return f"The answer is **{result}**."
        except (SyntaxError, ZeroDivisionError, ValueError, TypeError):
            pass

    if any(k in q for k in ["thank you", "thanks"]):
        return "You are welcome. Ask me another NetPulse or general question."

    if any(k in q for k in ["movie name", "movies name", "movie names", "any movie", "any movies", "recommend a movie", "suggest a movie"]):
        return (
            "Here are some popular movie suggestions:\n"
            "1. **Inception** - science fiction thriller\n"
            "2. **The Dark Knight** - action and drama\n"
            "3. **Interstellar** - science fiction and adventure\n"
            "4. **The Shawshank Redemption** - drama\n"
            "5. **Forrest Gump** - drama and comedy\n"
            "6. **Avatar** - science fiction and adventure"
        )

    if "capital" in q and "india" in q:
        return "The capital of India is **New Delhi**."

    if "capital" in q and ("usa" in q or "united states" in q):
        return "The capital of the United States is **Washington, D.C.**."

    if any(k in q for k in ["your name", "who are you"]):
        return "I am the **NetPulse AI Assistant**, an English-first assistant for the NetPulse monitoring dashboard."

    if q.strip().strip("!?.") in {"hi", "hello", "hey", "good morning", "good evening"}:
        return (
            "Hello! I am **NetPulse AI Assistant**. I can show the live target status, "
            "recent incidents, recovery cooldown, root-cause guidance, and dashboard activity."
        )

    if any(k in q for k in ["what are you doing", "what're you doing", "what do you do", "your purpose", "can you do"]):
        return (
            "I monitor and explain the live NetPulse dashboard. I can report target health, "
            "latency, error rate, Z-score, incident history, and recovery status."
        )

    if any(k in q for k in ["who made", "who built", "creator", "author", "founder", "owner", "pankaj", "created"]):
        return (
            "**NetPulse AI** was created by **Er. Pankaj Kumar** under the MIT License in 2026. "
            "It is a monitoring and automated recovery platform that can be hosted using GitHub and free cloud services."
        )

    if any(k in q for k in ["benefit", "advantage", "profit", "why use"]):
        return (
            "**NetPulse AI benefits:**\n"
            "1. **24/7 monitoring** for websites, APIs, and servers\n"
            "2. **Fast root-cause analysis** using Groq AI or a rule-based fallback\n"
            "3. **Safe recovery** protected by a per-target cooldown\n"
            "4. **Low-cost deployment** using free-tier hosting options\n"
            "5. **Offline fallback** that works without Groq or Supabase credentials"
        )

    if any(k in q for k in ["how it works", "how does", "workflow", "process", "working"]):
        return (
            "**How NetPulse AI works:**\n"
            "1. **Ingest:** Probes send latency and error-rate data to `POST /api/ingest`.\n"
            "2. **Detect:** A rolling Z-score baseline identifies anomalies.\n"
            "3. **Analyze:** Groq AI or the rule-based fallback identifies a likely root cause.\n"
            "4. **Recover:** The recovery engine applies a dry-run or webhook action after cooldown checks.\n"
            "5. **Log:** Incidents appear in the dashboard and can be persisted to Supabase."
        )

    if any(k in q for k in ["status", "live", "health", "incident", "how many", "target", "degraded"]):
        total_t = stats.get("total_targets", 0)
        healthy = stats.get("healthy", 0)
        degraded = stats.get("degraded", 0)
        warming_up = stats.get("warming_up", 0)
        total_i = stats.get("total_incidents", 0)
        cd = stats.get("cooldown_s", 60)
        targets = stats.get("targets", [])
        target_lines = ""
        if targets:
            target_lines = "\n" + "\n".join(
                f"- **{item['name']}**: {item['status']}, latency {item['latency_ms']} ms, "
                f"error {item['error_rate'] * 100:.0f}%, Z-score {item['z_score']}, "
                f"cooldown {item['cooldown_remaining_s']}s"
                for item in targets
            )
        return (
            f"**Current Live Status:**\n"
            f"- Monitored targets: **{total_t}** ({healthy} healthy, {warming_up} warming up, {degraded} degraded)\n"
            f"- Incidents logged: **{total_i}**\n"
            f"- Recovery cooldown: **{cd}s** per target\n"
            f"{target_lines}"
        )

    if any(k in q for k in ["tech", "stack", "language", "framework", "api", "deployment", "deploy", "github", "host", "render", "supabase"]):
        return (
            "**Technology:** Python 3.11 and FastAPI provide the backend; HTML, Tailwind CSS, and JavaScript provide the dashboard. "
            "Groq AI and Supabase are optional integrations, while Docker and GitHub Actions support deployment and validation."
        )

    if any(k in q for k in ["what is", "about", "meaning", "purpose", "website"]):
        return (
            "**NetPulse AI** is an AI-powered monitoring dashboard for websites, APIs, and networks. "
            "It detects latency spikes and error-rate problems, explains probable root causes, and safely triggers recovery actions."
        )

    return (
        "Please tell me what you want to know. For example:\n"
        "- Who created this website?\n"
        "- What does this website do?\n"
        "- How does it work?\n"
        "- What are the benefits?\n"
        "- What is the live status?\n"
        "- Show monitored targets."
    )


async def chat_with_assistant(message: str, stats: dict) -> dict:
    """Answer using Groq AI when configured, otherwise use the local English fallback."""
    cleaned = message.strip()
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    groq_url = os.getenv("GROQ_API_URL", "https://api.groq.com/openai/v1/chat/completions")

    live_context = (
        f"Live snapshot: targets={stats.get('total_targets', 0)}, "
        f"healthy={stats.get('healthy', 0)}, degraded={stats.get('degraded', 0)}, "
        f"warming_up={stats.get('warming_up', 0)}, "
        f"incidents={stats.get('total_incidents', 0)}, cooldown_s={stats.get('cooldown_s', 60)}. "
        f"Target details: {stats.get('targets', [])}. "
        f"Recent incidents: {stats.get('recent_incidents', [])}."
    )

    if groq_key:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                response = await client.post(
                    groq_url,
                    headers={"Authorization": f"Bearer {groq_key}"},
                    json={
                        "model": os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
                        "messages": [
                            {"role": "system", "content": f"{SYSTEM_PROMPT}\n{live_context}"},
                            {"role": "user", "content": cleaned},
                        ],
                        "max_completion_tokens": 1024,
                    },
                )
                if response.status_code == 200:
                    choices = response.json().get("choices") or []
                    if choices:
                        content = (choices[0].get("message") or {}).get("content", "").strip()
                        if content:
                            return {
                                "reply": content,
                                "source": "groq",
                                "suggested_questions": SUGGESTED_QUESTIONS,
                            }
                logger.warning("Groq chat returned HTTP %s; using fallback.", response.status_code)
        except Exception as exc:
            logger.warning("Groq chat error (%s); using fallback.", exc)

    return {
        "reply": _local_answer(cleaned, stats),
        "source": "knowledge_base_fallback",
        "suggested_questions": SUGGESTED_QUESTIONS,
    }
