"""CSC336 DevOps Assignment 3 - Guestbook Flask app.

Stores notes in PostgreSQL (via SQLAlchemy + DATABASE_URL).
SQLite is used ONLY as a local smoke-test fallback when
DATABASE_URL is not set; the deployed app always uses Postgres.
"""

import os
from datetime import datetime, timezone

from flask import Flask, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

# Production (Jenkins Deploy stage) sets this to the Postgres URL.
# Local smoke test only: falls back to a throwaway SQLite file.
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:///guestbook.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Note(db.Model):
    """A single guestbook note."""

    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.String(500), nullable=False)
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc)
    )

    def __repr__(self):
        return f"<Note {self.id}: {self.text[:30]!r}>"


@app.route("/")
def index():
    """Home page: list all notes, newest first."""
    notes = Note.query.order_by(Note.created_at.desc()).all()
    return render_template("index.html", notes=notes)


@app.route("/add", methods=["POST"])
def add_note():
    """Add a note from the form, then redirect back to the list."""
    text = request.form.get("note", "").strip()
    if text:
        db.session.add(Note(text=text))
        db.session.commit()
    return redirect(url_for("index"))


@app.route("/health")
def health():
    """Liveness probe used by the Deploy stage curl check."""
    return "OK", 200


# Create tables on startup (no migrations needed for this assignment).
with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
