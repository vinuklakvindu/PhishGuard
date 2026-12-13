from __future__ import annotations

from flask import Blueprint
from sqlalchemy import select

from app.api.schemas import QuizSubmitIn
from app.extensions import db
from app.models import Lesson, QuizQuestion
from app.utils.errors import ApiError
from app.utils.request import parse_body

bp = Blueprint("learn", __name__)


def _lesson_card(lesson: Lesson) -> dict[str, object]:
    return {
        "slug": lesson.slug,
        "title": lesson.title,
        "summary": lesson.summary,
        "reading_minutes": lesson.reading_minutes,
    }


@bp.get("/learn/lessons")
def lessons():
    rows = db.session.scalars(select(Lesson).order_by(Lesson.position))
    return {"items": [_lesson_card(row) for row in rows]}


@bp.get("/learn/lessons/<slug>")
def lesson(slug: str):
    row = db.session.scalar(select(Lesson).where(Lesson.slug == slug))
    if row is None:
        raise ApiError("NOT_FOUND", "Lesson not found.", 404)
    return {**_lesson_card(row), "content": row.content}


@bp.get("/learn/quiz")
def quiz():
    rows = db.session.scalars(select(QuizQuestion).order_by(QuizQuestion.position).limit(10))
    # Answers are deliberately left out.
    return {"questions": [{"id": q.id, "url": q.url} for q in rows]}


@bp.post("/learn/quiz/submit")
def submit():
    body = parse_body(QuizSubmitIn)
    answers = {a.question_id: a.answer for a in body.answers}
    rows = db.session.scalars(
        select(QuizQuestion).where(QuizQuestion.id.in_(answers)).order_by(QuizQuestion.position)
    ).all()
    if len(rows) != len(answers):
        raise ApiError("VALIDATION_ERROR", "Unknown quiz question.", 422)
    results = []
    for q in rows:
        correct = "phishing" if q.is_phishing else "legitimate"
        results.append(
            {
                "question_id": q.id,
                "url": q.url,
                "your_answer": answers[q.id],
                "correct_answer": correct,
                "is_correct": answers[q.id] == correct,
                "explanation": q.explanation,
            }
        )
    return {
        "score": sum(r["is_correct"] for r in results),
        "total": len(results),
        "results": results,
    }
