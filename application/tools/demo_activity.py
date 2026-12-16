"""Private demo administration and minimal, bounded activity records.

No interview answers, report text, IP, user agent or referer are stored here.
Browser events are optional declarations, never evidence of a real S0 trial.
"""

import hashlib
import hmac
import json
import secrets
import sqlite3
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

RETENTION = 30 * 86400
SESSION_TTL = 4 * 3600
COOKIE = "simuemploi_demo_admin"
TESTER_COOKIE = "simuemploi_tester"
TESTER_TTL = 24 * 3600
VISITOR_COOKIE = "simuemploi_visitor"
VISITOR_TTL = 24 * 3600
EVENT_LABELS = {
    "page_open": "Page demandée",
    "pdf_requested": "PDF demandé",
    "video_download_requested": "Téléchargement vidéo demandé",
    "test_started": "Essai déclaré démarré",
    "task_viewed": "Consigne affichée",
    "example_viewed": "Exemple demandé",
    "mode_changed": "Espace choisi",
    "report_checked": "Complétude vérifiée",
    "report_download_requested": "Export JSON demandé",
    "video_play": "Lecture vidéo lancée",
    "video_ended": "Fin de vidéo signalée",
}
PAGES = {
    "guide",
    "video",
    "candidate",
    "media",
    "application",
    "pdf",
    "video_file",
    "admin",
}


def password_digest(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1, dklen=32)


def provision(root: Path, *, rotate: bool = False) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    config_file = root / "admin-auth.json"
    access_file = root / "admin-acces.txt"
    if config_file.exists() and not rotate:
        return access_file
    password = secrets.token_urlsafe(24)
    salt = secrets.token_bytes(16)
    config_file.write_text(
        json.dumps(
            {
                "version": 1,
                "username": "ouoba.admin",
                "salt": salt.hex(),
                "password_hash": password_digest(password, salt).hex(),
                "created_at": datetime.now(UTC).isoformat(),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    access_file.write_text(
        "SIMUEMPLOI - ACCES ADMIN PRIVE\nNe pas partager ce fichier avec les testeurs.\n\n"
        "Compte : ouoba.admin\nMot de passe : " + password + "\n\n"
        "Sur ce poste : http://127.0.0.1:5180/admin\n"
        "A distance : lien public courant suivi de /admin (HTTPS).\n"
        "Le lien courant est dans lien-public.txt, dans ce meme dossier.\n"
        "Session de 4 heures maximum. Utiliser Deconnexion apres consultation.\n"
        "Le mot de passe n'est ni dans le PDF public ni dans Git.\n",
        encoding="utf-8",
    )
    return access_file


class LoginInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=160)


class ActivityInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event: Literal[
        "test_started",
        "task_viewed",
        "example_viewed",
        "mode_changed",
        "report_checked",
        "report_download_requested",
        "video_play",
        "video_ended",
    ]
    session_code: str = Field(pattern=r"^S0-[A-F0-9]{8}$")
    task_id: str | None = Field(default=None, pattern=r"^(T(0[1-9]|10)|A0[1-3]|M0[1-4])$")
    mode: Literal["candidate", "application", "media"] | None = None
    task_count: int | None = Field(default=None, ge=0, le=10, strict=True)
    complete: bool | None = Field(default=None, strict=True)

    @model_validator(mode="after")
    def bounded_fields(self):
        if self.event in {"task_viewed", "example_viewed"}:
            if self.task_id is None or self.mode is None:
                raise ValueError("Task and mode required")
        elif self.task_id is not None:
            raise ValueError("Task is not allowed for this event")
        if self.event == "mode_changed" and self.mode is None:
            raise ValueError("Mode required")
        if (
            self.event not in {"task_viewed", "example_viewed", "mode_changed"}
            and self.mode is not None
        ):
            raise ValueError("Mode is not allowed for this event")
        if self.event in {"report_checked", "report_download_requested"}:
            if self.task_count is None or self.complete is None:
                raise ValueError("Progress required")
        elif self.task_count is not None or self.complete is not None:
            raise ValueError("Progress is not allowed for this event")
        return self


class TesterInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    pseudonym: str = Field(min_length=2, max_length=40, pattern=r"^[\wÀ-ÿ .'-]+$")
    country: Literal[
        "Burkina Faso",
        "Mali",
        "Niger",
        "France",
        "Côte d’Ivoire",
        "Autre pays",
        "Non précisé",
    ] = "Non précisé"
    objective: Literal["internship", "first_job", "unspecified"] = "unspecified"
    role: Literal["candidate", "reviewer"] = "reviewer"
    device: Literal["écran mobile / tablette", "écran ordinateur"]
    tracking_agreed: Literal[True]


class DemoActivity:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.database = root / "activity.sqlite3"
        path = root / "admin-auth.json"
        self.auth = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        with self.connect() as db:
            db.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY, at REAL NOT NULL, event TEXT NOT NULL,
                    page TEXT, session_code TEXT, detail TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS events_at ON events(at);
                CREATE INDEX IF NOT EXISTS events_session ON events(session_code, at);
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY, expires REAL NOT NULL, generation TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS login_attempts (at REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS testers (
                    session_code TEXT PRIMARY KEY, token_hash TEXT UNIQUE NOT NULL,
                    created_at REAL NOT NULL, updated_at REAL NOT NULL,
                    expires REAL NOT NULL, enabled INTEGER NOT NULL,
                    pseudonym TEXT NOT NULL, country TEXT NOT NULL,
                    objective TEXT NOT NULL, role TEXT NOT NULL, device TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS visitors (
                    visitor_code TEXT PRIMARY KEY, token_hash TEXT UNIQUE NOT NULL,
                    created_at REAL NOT NULL, last_seen REAL NOT NULL, expires REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS visitor_links (
                    visitor_code TEXT NOT NULL, session_code TEXT NOT NULL, at REAL NOT NULL,
                    PRIMARY KEY(visitor_code,session_code));
            """)
            # Preserve historical anonymous events; no identity can be inferred for them.
            if "visitor_code" not in {r[1] for r in db.execute("PRAGMA table_info(events)")}:
                db.execute("ALTER TABLE events ADD COLUMN visitor_code TEXT")
            db.execute("CREATE INDEX IF NOT EXISTS events_visitor ON events(visitor_code,at)")
            db.execute(
                "INSERT OR IGNORE INTO meta VALUES ('started_at', ?)",
                (str(time.time()),),
            )

    def connect(self):
        return sqlite3.connect(self.database, timeout=5)

    @staticmethod
    def prune(db):
        now = time.time()
        db.execute("DELETE FROM events WHERE at < ?", (now - RETENTION,))
        db.execute("DELETE FROM sessions WHERE expires < ?", (now,))
        db.execute("DELETE FROM login_attempts WHERE at < ?", (now - 300,))
        db.execute("DELETE FROM testers WHERE updated_at < ?", (now - RETENTION,))
        db.execute("DELETE FROM visitors WHERE last_seen < ?", (now - RETENTION,))
        db.execute(
            "DELETE FROM visitor_links WHERE at < ? OR visitor_code NOT IN "
            "(SELECT visitor_code FROM visitors) OR session_code NOT IN "
            "(SELECT session_code FROM testers)",
            (now - RETENTION,),
        )
        db.execute(
            "DELETE FROM events WHERE id <= "
            "(SELECT id FROM events ORDER BY id DESC LIMIT 1 OFFSET 19999)"
        )

    def record(
        self,
        event: str,
        *,
        page=None,
        session_code=None,
        visitor_code=None,
        detail=None,
    ) -> bool:
        now = time.time()
        with self.connect() as db:
            self.prune(db)
            # Bounds apply across workers; do not log rejected arbitrary payloads.
            if (
                db.execute("SELECT COUNT(*) FROM events WHERE at > ?", (now - 60,)).fetchone()[0]
                >= 600
            ):
                return False
            if (
                session_code
                and db.execute(
                    "SELECT COUNT(*) FROM events WHERE session_code = ? AND at > ?",
                    (session_code, now - 3600),
                ).fetchone()[0]
                >= 200
            ):
                return False
            db.execute(
                "INSERT INTO events(at,event,page,session_code,detail,visitor_code) "
                "VALUES (?,?,?,?,?,?)",
                (
                    now,
                    event,
                    page,
                    session_code,
                    json.dumps(detail or {}, ensure_ascii=False),
                    visitor_code,
                ),
            )
        return True

    def visitor(self, token: str | None) -> str | None:
        token_hash = self.tester_hash(token)
        if not token_hash:
            return None
        with self.connect() as db:
            row = db.execute(
                "SELECT visitor_code FROM visitors WHERE token_hash=? AND expires>?",
                (token_hash, time.time()),
            ).fetchone()
        return row[0] if row else None

    def ensure_visitor(self, token: str | None) -> tuple[str | None, str | None]:
        now = time.time()
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self.prune(db)
            row = db.execute(
                "SELECT visitor_code FROM visitors WHERE token_hash=? AND expires>?",
                (self.tester_hash(token), now),
            ).fetchone()
            if row:
                db.execute(
                    "UPDATE visitors SET last_seen=? WHERE visitor_code=?",
                    (now, row[0]),
                )
                return row[0], None
            if (
                db.execute(
                    "SELECT COUNT(*) FROM visitors WHERE created_at>?", (now - 60,)
                ).fetchone()[0]
                >= 120
            ):
                return None, None
            if db.execute("SELECT COUNT(*) FROM visitors").fetchone()[0] >= 10000:
                return None, None
            token = secrets.token_urlsafe(32)
            while True:
                code = "VIS-" + secrets.token_hex(6).upper()
                if not db.execute(
                    "SELECT 1 FROM visitors WHERE visitor_code=?", (code,)
                ).fetchone():
                    break
            db.execute(
                "INSERT INTO visitors VALUES (?,?,?,?,?)",
                (code, self.tester_hash(token), now, now, now + VISITOR_TTL),
            )
        return code, token

    def link_visitor(self, visitor_code: str | None, session_code: str):
        if visitor_code:
            with self.connect() as db:
                db.execute(
                    "INSERT OR IGNORE INTO visitor_links VALUES (?,?,?)",
                    (visitor_code, session_code, time.time()),
                )

    def expire_visitor(self, token: str | None):
        with self.connect() as db:
            db.execute(
                "UPDATE visitors SET expires=0 WHERE token_hash=?",
                (self.tester_hash(token),),
            )

    @staticmethod
    def tester_hash(token):
        if not token or len(token) > 100:
            return None
        return hashlib.sha256(token.encode()).hexdigest()

    def identify(self, token: str | None) -> dict | None:
        token_hash = self.tester_hash(token)
        if not token_hash:
            return None
        with self.connect() as db:
            row = db.execute(
                "SELECT session_code,pseudonym,country,objective,role,device FROM testers "
                "WHERE token_hash=? AND enabled=1 AND expires>? AND updated_at>?",
                (token_hash, time.time(), time.time() - RETENTION),
            ).fetchone()
        if not row:
            return None
        return dict(
            zip(
                ("session_code", "pseudonym", "country", "objective", "role", "device"),
                row,
                strict=True,
            )
        )

    def register_tester(self, profile: TesterInput, token: str | None) -> tuple[dict, str]:
        now = time.time()
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self.prune(db)
            own = db.execute(
                "SELECT session_code FROM testers WHERE token_hash=? AND enabled=1 AND expires>?",
                (self.tester_hash(token), now),
            ).fetchone()
            if own:
                code = own[0]
                db.execute(
                    "UPDATE testers SET pseudonym=?,country=?,objective=?,role=?,device=?,"
                    "updated_at=? WHERE session_code=?",
                    (
                        profile.pseudonym,
                        profile.country,
                        profile.objective,
                        profile.role,
                        profile.device,
                        now,
                        code,
                    ),
                )
            else:
                if (
                    db.execute(
                        "SELECT COUNT(*) FROM testers WHERE created_at>?", (now - 60,)
                    ).fetchone()[0]
                    >= 30
                ):
                    raise ValueError("Limite temporaire atteinte")
                if db.execute("SELECT COUNT(*) FROM testers").fetchone()[0] >= 5000:
                    raise ValueError("Limite de profils atteinte")
                token = secrets.token_urlsafe(32)
                while True:
                    code = "S0-" + secrets.token_hex(4).upper()
                    if not db.execute(
                        "SELECT 1 FROM testers WHERE session_code=?", (code,)
                    ).fetchone():
                        break
                db.execute(
                    "INSERT INTO testers VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        code,
                        self.tester_hash(token),
                        now,
                        now,
                        now + TESTER_TTL,
                        1,
                        profile.pseudonym,
                        profile.country,
                        profile.objective,
                        profile.role,
                        profile.device,
                    ),
                )
        return {
            "session_code": code,
            **profile.model_dump(exclude={"tracking_agreed"}),
        }, token

    def revoke_tester(self, token: str | None):
        with self.connect() as db:
            db.execute(
                "UPDATE testers SET enabled=0 WHERE token_hash=?",
                (self.tester_hash(token),),
            )

    def login(self, username: str, password: str) -> tuple[str | None, int]:
        if not self.auth:
            return None, 503
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self.prune(db)
            if db.execute("SELECT COUNT(*) FROM login_attempts").fetchone()[0] >= 5:
                return None, 429
            # Reserve an attempt before the expensive password hash.
            db.execute("INSERT INTO login_attempts VALUES (?)", (time.time(),))
        actual = password_digest(password, bytes.fromhex(self.auth["salt"]))
        valid_password = hmac.compare_digest(actual.hex(), self.auth["password_hash"])
        valid_name = hmac.compare_digest(username.encode(), self.auth["username"].encode())
        if not (valid_name and valid_password):
            return None, 401
        token = secrets.token_urlsafe(32)
        with self.connect() as db:
            db.execute("DELETE FROM login_attempts")
            # One administrator session at a time.
            db.execute("DELETE FROM sessions")
            db.execute(
                "INSERT INTO sessions VALUES (?,?,?)",
                (
                    hashlib.sha256(token.encode()).hexdigest(),
                    time.time() + SESSION_TTL,
                    self.auth["salt"],
                ),
            )
        return token, 200

    def authenticated(self, token: str | None) -> bool:
        if not self.auth or not token or len(token) > 100:
            return False
        with self.connect() as db:
            row = db.execute(
                "SELECT expires,generation FROM sessions WHERE token_hash=?",
                (hashlib.sha256(token.encode()).hexdigest(),),
            ).fetchone()
        return bool(row and row[0] > time.time() and row[1] == self.auth["salt"])

    def logout(self, token: str | None):
        if token:
            with self.connect() as db:
                db.execute(
                    "DELETE FROM sessions WHERE token_hash=?",
                    (hashlib.sha256(token.encode()).hexdigest(),),
                )

    def report(self, session_code: str | None = None, visitor_code: str | None = None) -> dict:
        with self.connect() as db:
            self.prune(db)
            query = "SELECT id,at,event,page,session_code,detail,visitor_code FROM events"
            filters, params = [], []
            if session_code:
                filters.append("session_code=?")
                params.append(session_code)
            if visitor_code:
                filters.append("visitor_code=?")
                params.append(visitor_code)
            rows = db.execute(
                query
                + (" WHERE " + " AND ".join(filters) if filters else "")
                + " ORDER BY id DESC LIMIT 300",
                params,
            ).fetchall()
            counts = dict(db.execute("SELECT event,COUNT(*) FROM events GROUP BY event").fetchall())
            pages = dict(
                db.execute(
                    "SELECT page,COUNT(*) FROM events WHERE event='page_open' GROUP BY page"
                ).fetchall()
            )
            distinct = db.execute(
                "SELECT COUNT(DISTINCT session_code) FROM events WHERE event='test_started'"
            ).fetchone()[0]
            since = float(db.execute("SELECT value FROM meta WHERE key='started_at'").fetchone()[0])
            tester_rows = db.execute("""
                SELECT t.session_code,t.pseudonym,t.country,t.objective,t.role,t.device,
                       t.created_at,t.updated_at,t.enabled,t.expires,
                       COUNT(e.id),MAX(e.at),
                       SUM(CASE WHEN e.event='report_download_requested' THEN 1 ELSE 0 END)
                FROM testers t LEFT JOIN events e ON e.session_code=t.session_code
                GROUP BY t.session_code ORDER BY COALESCE(MAX(e.at),t.updated_at) DESC LIMIT 300
            """).fetchall()
            visitor_count = db.execute("SELECT COUNT(*) FROM visitors").fetchone()[0]
            visitor_rows = db.execute("""
                SELECT v.visitor_code,v.created_at,v.last_seen,COUNT(e.id),
                       (SELECT page FROM events WHERE visitor_code=v.visitor_code
                        AND page IS NOT NULL ORDER BY id DESC LIMIT 1)
                FROM visitors v LEFT JOIN events e ON e.visitor_code=v.visitor_code
                GROUP BY v.visitor_code ORDER BY v.last_seen DESC LIMIT 300
            """).fetchall()
            links = {}
            for code, session in db.execute("SELECT visitor_code,session_code FROM visitor_links"):
                links.setdefault(code, []).append(session)
        return {
            "observed_since": datetime.fromtimestamp(since, UTC).isoformat(),
            "retention_days": 30,
            "counts": counts,
            "pages": pages,
            "declared_session_codes": distinct,
            "labels": EVENT_LABELS,
            "event_filter": session_code,
            "visitor_filter": visitor_code,
            "visitor_count": visitor_count,
            "visitors": [
                {
                    "visitor_code": v[0],
                    "created_at": datetime.fromtimestamp(v[1], UTC).isoformat(),
                    "last_seen": datetime.fromtimestamp(v[2], UTC).isoformat(),
                    "event_count": v[3],
                    "last_page": v[4],
                    "linked_sessions": links.get(v[0], []),
                    "identity_verified": False,
                }
                for v in visitor_rows
            ],
            "testers": [
                {
                    "session_code": t[0],
                    "pseudonym": t[1],
                    "country": t[2],
                    "objective": t[3],
                    "role": t[4],
                    "device": t[5],
                    "created_at": datetime.fromtimestamp(t[6], UTC).isoformat(),
                    "updated_at": datetime.fromtimestamp(t[7], UTC).isoformat(),
                    "tracking_active": bool(t[8] and t[9] > time.time()),
                    "event_count": t[10],
                    "last_action": datetime.fromtimestamp(t[11], UTC).isoformat()
                    if t[11]
                    else None,
                    "report_requests": t[12] or 0,
                    "identity_verified": False,
                }
                for t in tester_rows
            ],
            "events": [
                {
                    "id": r[0],
                    "at": datetime.fromtimestamp(r[1], UTC).isoformat(),
                    "event": r[2],
                    "page": r[3],
                    "session_code": r[4],
                    "detail": json.loads(r[5]),
                    "visitor_code": r[6],
                }
                for r in rows
            ],
            "human_review_required": True,
            "s0_received": False,
        }
