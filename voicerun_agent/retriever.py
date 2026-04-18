"""Knowledge retrieval for the onboarding mentor.

Primary source: pre-approved company docs bundled with the agent (APPROVED_DOCS below).
Optional augmentation: you.com Search API (if YOU_API_KEY is set via agent variables).

Everything in APPROVED_DOCS is considered authoritative for answering intern questions.
"""
from dataclasses import dataclass

import aiohttp


APPROVED_DOCS: dict[str, str] = {
    "01_first_week.md": (
        "# Your First Week\n"
        "On day one, you'll meet your manager and onboarding buddy. Your manager owns your goals, "
        "your buddy helps you unblock the small stuff. Both are listed in the welcome email you received.\n"
        "Daily standup is at 10:00 AM in the #eng-standup Slack channel — we do written standups "
        "Monday/Wednesday/Friday and video standups Tuesday/Thursday. Keep it to three lines: "
        "what I shipped, what I'm shipping, what's blocking me.\n"
        "Your laptop ships with the standard developer image. IT runs a hands-on laptop setup session at "
        "2:00 PM on your first Tuesday — bring your badge. If you're remote, IT will DM you a Zoom link.\n"
        "By end of week one you should have: Slack access, GitHub org membership, Jira account, "
        "VPN working, and a draft of your 30-day goals written up with your manager."
    ),
    "02_engineering_workflow.md": (
        "# Engineering Workflow\n"
        "We work in two-week sprints. Sprint planning is Monday morning, retro is the following Friday "
        "afternoon. Tickets live in Jira under the project that matches your team.\n"
        "Code review: every PR needs one approval from a code owner. Use draft PRs early. The deploy "
        "runbook lives in the engineering handbook under 'Deploy' and the on-call rotation is managed "
        "in PagerDuty.\n"
        "For incidents, we follow a blameless postmortem process. If you're on call and something breaks, "
        "page the incident commander for the affected service and open an incident channel in Slack named "
        "#inc-<short-description>.\n"
        "GitHub is the source of truth for code. Slack is the source of truth for decisions. If it matters, "
        "write it down — in a PR description, a design doc, or a Slack thread."
    ),
    "03_team_structure.md": (
        "# Team Structure\n"
        "The company is organized into four product groups: Platform, Growth, Enterprise, and "
        "Trust & Safety. Each group has its own engineering, design, and PM leads. Your offer letter tells "
        "you which group and team you're joining.\n"
        "Within engineering, each team typically has 4-8 engineers, one engineering manager, one PM, and "
        "shared design/research partners. Interns are paired with a senior engineer as a mentor for the "
        "duration of the internship.\n"
        "People Ops handles benefits, PTO, payroll, and onboarding logistics — reach them in #people-ops. "
        "IT handles hardware, accounts, and VPN — reach them in #it-help. For anything sensitive, DM "
        "People Ops directly or email peopleops@company.com."
    ),
    "04_tools.md": (
        "# Tools We Use\n"
        "- Slack: primary communication. Join #all-hands, #eng-announce, your team channel, #interns-2026.\n"
        "- GitHub: code and PR reviews. Your org invite arrives on day one.\n"
        "- Jira: ticket tracking. Each team has its own board.\n"
        "- Notion: docs, meeting notes, design docs, runbooks.\n"
        "- Zoom: meetings. Room links live in your calendar invites.\n"
        "- PagerDuty: on-call rotation (engineers only; interns shadow but don't page).\n"
        "- 1Password: shared credentials for non-sensitive tooling. IT will provision access.\n"
        "- VPN (Tailscale): required for internal dashboards and staging environments."
    ),
}


@dataclass
class Snippet:
    source: str
    text: str
    score: float = 0.0


def _local_search(query: str, k: int = 4) -> list[Snippet]:
    terms = [t.lower() for t in query.split() if len(t) > 2]
    results: list[Snippet] = []
    for name, text in APPROVED_DOCS.items():
        score = sum(text.lower().count(t) for t in terms)
        if score > 0:
            results.append(Snippet(source=name, text=text, score=float(score)))
    results.sort(key=lambda s: s.score, reverse=True)
    return results[:k]


async def _you_search(query: str, api_key: str, k: int = 4) -> list[Snippet]:
    url = "https://ydc-index.io/v1/search"
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get(
                url,
                headers={"X-API-Key": api_key},
                params={"query": f"employee onboarding guidance: {query}", "count": k},
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                resp.raise_for_status()
                data = await resp.json()
    except Exception:
        return []

    hits: list[Snippet] = []
    for hit in (data.get("results", {}).get("web") or [])[:k]:
        text = " ".join(hit.get("snippets") or []) or hit.get("description", "")
        if text:
            hits.append(Snippet(source=hit.get("url", "you.com"), text=text))
    return hits


async def retrieve(query: str, you_api_key: str | None = None, k: int = 4) -> list[Snippet]:
    local = _local_search(query, k)
    if not you_api_key:
        return local
    web = await _you_search(query, you_api_key, k=2)
    return local + web


def format_context(snippets: list[Snippet]) -> str:
    if not snippets:
        return "(no relevant context found in approved documents)"
    return "\n\n".join(f"[Source: {s.source}]\n{s.text}" for s in snippets)
