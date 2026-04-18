from collections import Counter
from dataclasses import dataclass

from app.storage import sessions


TOPIC_KEYWORDS = {
    "team & people": ["team", "manager", "lead", "report", "buddy", "mentor"],
    "tools & systems": ["github", "slack", "jira", "vpn", "laptop", "access", "login"],
    "processes": ["standup", "sprint", "review", "pr", "deploy", "oncall", "incident"],
    "culture & norms": ["feedback", "meeting", "culture", "values", "communication"],
    "benefits & logistics": ["pto", "benefit", "office", "badge", "payroll", "holiday"],
}


@dataclass
class WeeklySummary:
    intern_id: str
    total_questions: int
    blocked_questions: int
    topic_coverage: dict[str, int]
    well_covered: list[str]
    gaps: list[str]
    narrative: str


def _topic_for(text: str) -> str | None:
    text_l = text.lower()
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(k in text_l for k in keywords):
            return topic
    return None


def build_summary(intern_id: str) -> WeeklySummary:
    turns = sessions.load_turns(intern_id)
    coverage: Counter[str] = Counter()
    blocked = 0
    for t in turns:
        if t.blocked:
            blocked += 1
            continue
        topic = _topic_for(t.question)
        if topic:
            coverage[topic] += 1

    all_topics = list(TOPIC_KEYWORDS.keys())
    well = [t for t in all_topics if coverage.get(t, 0) >= 2]
    gaps = [t for t in all_topics if coverage.get(t, 0) == 0]

    well_str = ", ".join(well) if well else "nothing yet — keep going!"
    gaps_str = ", ".join(gaps) if gaps else "nice breadth across all onboarding topics"
    narrative = (
        f"This week you asked {len(turns) - blocked} onboarding questions. "
        f"You're building a solid grasp of {well_str}. "
        f"For next week, consider exploring: {gaps_str}."
    )

    return WeeklySummary(
        intern_id=intern_id,
        total_questions=len(turns) - blocked,
        blocked_questions=blocked,
        topic_coverage=dict(coverage),
        well_covered=well,
        gaps=gaps,
        narrative=narrative,
    )
