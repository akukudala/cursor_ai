from dataclasses import dataclass

from app.storage import sessions


@dataclass
class QuizQuestion:
    prompt: str
    expected_keywords: list[str]
    source_turn: str


BADGES = {
    5: "Onboarding Explorer",
    10: "Team Navigator",
    20: "Company Cartographer",
    40: "Onboarding Champion",
}


def build_weekly_quiz(intern_id: str, n: int = 5) -> list[QuizQuestion]:
    """Generate a short retention quiz from the intern's last week of questions.

    Picks the most substantive turns (non-blocked, long enough to contain content)
    and turns them into short-answer prompts referencing the same topic.
    """
    turns = [t for t in sessions.load_turns(intern_id) if not t.blocked]
    turns.sort(key=lambda t: t.ts, reverse=True)

    quiz: list[QuizQuestion] = []
    for t in turns:
        if len(quiz) >= n:
            break
        if len(t.answer) < 40:
            continue
        keywords = [w.strip(".,").lower() for w in t.answer.split() if len(w) > 5][:3]
        quiz.append(
            QuizQuestion(
                prompt=f"Earlier you asked: \"{t.question}\" — in one sentence, what did you learn?",
                expected_keywords=keywords,
                source_turn=t.ts,
            )
        )
    return quiz


def grade(quiz: list[QuizQuestion], answers: list[str]) -> dict:
    correct = 0
    for q, a in zip(quiz, answers):
        hits = sum(1 for kw in q.expected_keywords if kw in a.lower())
        if hits >= max(1, len(q.expected_keywords) // 2):
            correct += 1

    total = len(quiz) or 1
    pct = round(100 * correct / total)
    earned = [name for threshold, name in sorted(BADGES.items()) if correct >= threshold]
    return {"correct": correct, "total": total, "pct": pct, "badges": earned}
