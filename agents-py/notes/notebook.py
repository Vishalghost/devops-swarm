"""Shared agent notebook — persistent, searchable notes across sessions."""
from sqlmodel import SQLModel, Field, create_engine, Session, select
from datetime import datetime
from typing import Optional

class Note(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    agent: str
    topic: str
    content: str
    tags: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)

engine = create_engine("sqlite:///notes.db")
SQLModel.metadata.create_all(engine)

def write(agent: str, topic: str, content: str, tags: list[str] | None = None) -> int:
    with Session(engine) as s:
        n = Note(agent=agent, topic=topic, content=content, tags=",".join(tags or []))
        s.add(n); s.commit(); s.refresh(n)
        return n.id

def search(query: str = "", agent: str | None = None, limit: int = 50) -> list[dict]:
    with Session(engine) as s:
        stmt = select(Note)
        if agent: stmt = stmt.where(Note.agent == agent)
        rows = s.exec(stmt.order_by(Note.created_at.desc()).limit(limit)).all()
        q = query.lower()
        return [r.model_dump() for r in rows if not q or q in r.content.lower() or q in r.topic.lower()]
