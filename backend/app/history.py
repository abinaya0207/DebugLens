from collections import Counter
from datetime import UTC, date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import delete, select

from .auth import required
from .db import Diagnostic, Record, session
from .schemas import Language, Result, Severity, Summary

router = APIRouter(prefix="/history")


def archive(db, user, result, code):
    stored = result.model_copy(deep=True)
    stored.code = code
    if code is None:
        stored.advice = stored.corrected = None
        stored.changes = []
        stored.notices.append(
            "Source, tool messages and generated content omitted by privacy settings."
        )
        for f in stored.findings:
            f.title = f.category + " · " + f.rule
            f.snippet = ""
            f.explanation = f"Reported by {f.source} at line {f.line}."
            f.action = "Reanalyse the original snippet for detailed guidance."
    counts = Counter(f.rule for f in stored.findings)
    summary = Summary(
        id=result.id,
        created=result.created,
        language=result.language,
        score=result.score,
        total=len(result.findings),
        errors=sum(f.severity == "error" for f in result.findings),
        saved=code is not None,
        complete=result.complete,
        frequent=counts.most_common(1)[0][0] if counts else "—",
    )
    db.add(
        Record(
            id=result.id,
            language=result.language,
            created=result.created,
            owner=user.id,
            summary=summary.model_dump(mode="json"),
            report=stored.model_dump(mode="json"),
        )
    )
    db.flush()
    db.add_all(
        Diagnostic(
            record=result.id, severity=f.severity, rule=f.rule, category=f.category
        )
        for f in result.findings
    )
    db.commit()


@router.get("")
def history(
    q: str = Query("", max_length=80),
    language: Language | None = None,
    severity: Severity | None = None,
    day: date | None = None,
    offset: int = Query(0, ge=0),
    u=Depends(required),
    db=Depends(session),
) -> list[Summary]:
    stmt = select(Record.summary).where(Record.owner == u.id)
    if language:
        stmt = stmt.where(Record.language == language)
    if severity:
        stmt = stmt.where(
            Record.id.in_(
                select(Diagnostic.record).where(Diagnostic.severity == severity)
            )
        )
    if day:
        start = datetime.combine(day, time(), UTC)
        stmt = stmt.where(Record.created >= start)
        if day != date.max:
            stmt = stmt.where(Record.created < start + timedelta(days=1))
    if q:
        stmt = stmt.where(
            Record.language.icontains(q, autoescape=True)
            | Record.id.icontains(q, autoescape=True)
            | Record.id.in_(
                select(Diagnostic.record).where(
                    Diagnostic.rule.icontains(q, autoescape=True)
                    | Diagnostic.category.icontains(q, autoescape=True)
                )
            )
        )
    return list(
        db.scalars(stmt.order_by(Record.created.desc()).offset(offset).limit(20))
    )


def owned(db, uid, key):
    r = db.scalar(select(Record).where(Record.id == key, Record.owner == uid))
    if not r:
        raise HTTPException(404, "Record not found.")
    return r


@router.get("/{key}")
def detail(key: str, u=Depends(required), db=Depends(session)) -> Result:
    return owned(db, u.id, key).report


@router.delete("/{key}", status_code=204)
def remove(key: str, u=Depends(required), db=Depends(session)):
    db.delete(owned(db, u.id, key))
    db.commit()


@router.delete("", status_code=204)
def clear(u=Depends(required), db=Depends(session)):
    db.execute(delete(Record).where(Record.owner == u.id))
    db.commit()
