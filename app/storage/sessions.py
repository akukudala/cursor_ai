import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

from app.config import SESSIONS_DIR


@dataclass
class Turn:
    ts: str
    intern_id: str
    question: str
    answer: str
    sources: list[str] = field(default_factory=list)
    blocked: bool = False
    block_reason: str = ""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def log_turn(
    intern_id: str,
    question: str,
    answer: str,
    sources: list[str] | None = None,
    blocked: bool = False,
    block_reason: str = "",
) -> Turn:
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    turn = Turn(
        ts=_now(),
        intern_id=intern_id,
        question=question,
        answer=answer,
        sources=sources or [],
        blocked=blocked,
        block_reason=block_reason,
    )
    path = SESSIONS_DIR / f"{intern_id}.jsonl"
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(asdict(turn)) + "\n")
    return turn


def load_turns(intern_id: str) -> list[Turn]:
    path = SESSIONS_DIR / f"{intern_id}.jsonl"
    if not path.exists():
        return []
    turns: list[Turn] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            turns.append(Turn(**json.loads(line)))
    return turns


def new_intern_id() -> str:
    return f"intern-{uuid.uuid4().hex[:8]}"
