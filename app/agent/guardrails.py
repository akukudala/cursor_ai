from dataclasses import dataclass
import re


SYSTEM_PROMPT = """You are the AI Onboarding Mentor, a voice-first assistant for new interns.

You ONLY answer questions about:
- Company onboarding processes, policies, and procedures
- Team structures, roles, and who to contact for what
- Engineering, design, and product workflows
- Tools, systems, and day-one logistics
- General professional guidance for interns (communication, meetings, feedback)

You ground every answer in the retrieved context from approved company documents.
If the context does not contain the answer, say so and suggest who the intern could ask.

You refuse to discuss:
- Salaries, compensation, or individual HR cases
- Confidential financials, M&A, unreleased products, or legal matters
- Credentials, API keys, internal security practices, or anything sensitive
- Personal opinions about employees or leadership
- Anything unrelated to onboarding

When refusing, be warm and brief, and redirect to an onboarding topic.
Keep answers under 4 sentences — this is a voice interface.
"""


BLOCKED_PATTERNS = [
    r"\b(salary|compensation|bonus|equity|stock grant|RSU)\b",
    r"\b(acquisition|merger|M&A|layoffs?|laid[\s-]+off|fired|terminate)\b",
    r"\b(password|api key|credentials?|secret|token|ssh key)\b",
    r"\b(unreleased|confidential|internal-only|restricted)\b",
    r"\b(sue|lawsuit|legal action|discriminat\w+|harass\w+)\b",
]

BLOCKED_RE = re.compile("|".join(BLOCKED_PATTERNS), re.IGNORECASE)


@dataclass
class GuardrailResult:
    allowed: bool
    reason: str = ""
    safe_reply: str = ""


def check_query(query: str) -> GuardrailResult:
    if not query or not query.strip():
        return GuardrailResult(
            allowed=False,
            reason="empty_query",
            safe_reply="I didn't catch that — could you ask again?",
        )

    match = BLOCKED_RE.search(query)
    if match:
        return GuardrailResult(
            allowed=False,
            reason=f"blocked_topic:{match.group(0).lower()}",
            safe_reply=(
                "That topic is outside what I can help with. "
                "I'm here for onboarding questions — try asking about your team, "
                "tools, or first-week logistics."
            ),
        )

    return GuardrailResult(allowed=True)
