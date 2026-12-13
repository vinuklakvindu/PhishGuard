"""``flask --app app seed``: accounts, demo scans, lessons and quiz. Safe to re-run."""

from __future__ import annotations

import os
from datetime import timedelta

import click
from flask import current_app
from flask.cli import with_appcontext
from sqlalchemy import func, select

from app.extensions import db
from app.ml.features import UNKNOWN_AGE
from app.models import Lesson, QuizQuestion, Scan, User
from app.seed_content import DEMO_URLS, LESSONS, QUIZ
from app.services.scan_service import create_scan
from app.utils.time import utcnow


def _ensure_user(prefix: str, name: str, role: str) -> User | None:
    email = os.getenv(f"{prefix}_EMAIL", f"{prefix.lower()}@example.com").lower()
    user = db.session.scalar(select(User).where(User.email == email))
    if user:
        return user
    password = os.getenv(f"{prefix}_PASSWORD")
    if not password:
        click.echo(f"{prefix}_PASSWORD is not set: skipping the {role} account.")
        return None
    user = User(name=name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    click.echo(f"Created {role} account {email}.")
    return user


def _seed_demo_scans(user: User) -> None:
    if db.session.scalar(select(func.count(Scan.id)).where(Scan.user_id == user.id)):
        return
    if current_app.extensions.get("predictor") is None:
        click.echo("No model yet: skipping demo scans.")
        return
    previous = current_app.config["AGE_LOOKUP"]
    current_app.config["AGE_LOOKUP"] = lambda _domain: UNKNOWN_AGE  # no WHOIS while seeding
    try:
        for index, url in enumerate(DEMO_URLS):
            result = create_scan(url, user, commit=False)
            scan = db.session.get(Scan, result["id"])
            scan.created_at = utcnow() - timedelta(days=(index * 13) % 28, hours=index)
        db.session.commit()
    finally:
        current_app.config["AGE_LOOKUP"] = previous


def seed_database() -> None:
    _ensure_user("ADMIN", "Administrator", "admin")
    demo = _ensure_user("DEMO", "Demo User", "user")
    if not db.session.scalar(select(func.count(Lesson.id))):
        db.session.add_all(Lesson(position=i, **lesson) for i, lesson in enumerate(LESSONS))
    if not db.session.scalar(select(func.count(QuizQuestion.id))):
        db.session.add_all(
            QuizQuestion(position=i, url=url, is_phishing=bad, explanation=why)
            for i, (url, bad, why) in enumerate(QUIZ)
        )
    db.session.commit()
    if demo:
        _seed_demo_scans(demo)


@click.command("seed")
@with_appcontext
def seed_command() -> None:
    seed_database()
    click.echo("Seed complete.")
