"""Serve only the public S0 demo and the read-only example catalogue."""

import json
from pathlib import Path

from fastapi import HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from pydantic import ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.staticfiles import StaticFiles
from tools.demo_activity import (
    COOKIE,
    SESSION_TTL,
    TESTER_COOKIE,
    TESTER_TTL,
    VISITOR_COOKIE,
    VISITOR_TTL,
    ActivityInput,
    DemoActivity,
    LoginInput,
    TesterInput,
)

from simuemploi.app import create_app

APPLICATION = Path(__file__).resolve().parents[1]
PUBLIC = APPLICATION / "demo" / "public"
REVIEW = APPLICATION / "docs" / "sprints" / "S0-cloture" / "maquettes"
VIDEO_ROOT = APPLICATION / "demo" / "video"
VIDEO_FILE = APPLICATION.parent / "livrables" / "SimuEmploi_Demonstration_Commentee_v01.mp4"
PDF_FILE = APPLICATION.parent / "output/pdf/SimuEmploi_Guide_Essais_Autonomes_S0.pdf"


def create_demo_app(state_root: Path | None = None):
    app = create_app(environment="local")
    activity = DemoActivity(state_root or APPLICATION.parent / ".tooling/demo")
    app.state.demo_activity = activity
    # Reuse the real catalogue, without exposing Swagger or OpenAPI through the tunnel.
    allowed = {
        "/health/live",
        "/api/v1/scenarios",
        "/api/v1/scenarios/{scenario_id}",
    }
    app.router.routes = [r for r in app.router.routes if getattr(r, "path", None) in allowed]
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", "testserver", "*.trycloudflare.com"],
    )

    def set_visitor_cookie(response: Response, request: Request, token: str | None):
        if token:
            response.set_cookie(
                VISITOR_COOKIE,
                token,
                max_age=VISITOR_TTL,
                httponly=True,
                samesite="strict",
                path="/",
                secure=request.url.scheme == "https"
                or (request.url.hostname or "").endswith(".trycloudflare.com"),
            )

    @app.middleware("http")
    async def demo_headers(request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["X-Content-Type-Options"] = "nosniff"
        if request.url.path.startswith("/admin"):
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["X-Robots-Tag"] = "noindex, nofollow"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "connect-src 'self'; frame-src 'self'; frame-ancestors 'self'; "
            "object-src 'none'; base-uri 'self'; form-action 'self'"
        )
        if request.url.path.startswith("/admin"):
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; script-src 'self'; style-src 'self'; "
                "img-src 'self'; connect-src 'self'; frame-ancestors 'none'; "
                "object-src 'none'; base-uri 'none'; form-action 'self'"
            )
        if request.method == "GET" and response.status_code in {200, 206}:
            tester = activity.identify(request.cookies.get(TESTER_COOKIE))
            code = tester["session_code"] if tester else None
            page = {
                "/": "guide",
                "/video": "video",
                "/application/": "application",
                "/maquettes/candidat.html": "candidate",
                "/maquettes/medias.html": "media",
                "/admin": "admin",
            }.get(request.url.path)
            visitor_code = None
            if page or request.url.path in {"/guide-essais.pdf", "/video-demo.mp4"}:
                visitor_code, token = activity.ensure_visitor(request.cookies.get(VISITOR_COOKIE))
                set_visitor_cookie(response, request, token)
                if code:
                    activity.link_visitor(visitor_code, code)
            if page:
                activity.record(
                    "page_open", page=page, session_code=code, visitor_code=visitor_code
                )
            elif request.url.path == "/guide-essais.pdf":
                activity.record(
                    "pdf_requested",
                    page="pdf",
                    session_code=code,
                    visitor_code=visitor_code,
                )
            elif (
                request.url.path == "/video-demo.mp4"
                and request.query_params.get("download") == "true"
                and (
                    not request.headers.get("range")
                    or request.headers["range"].lower().startswith("bytes=0-")
                )
            ):
                # Ignore byte-range continuation requests for an existing download.
                activity.record(
                    "video_download_requested",
                    page="video_file",
                    session_code=code,
                    visitor_code=visitor_code,
                )
            elif request.url.path == "/video-demo.mp4" and (
                not request.headers.get("range")
                or request.headers["range"].lower().startswith("bytes=0-")
            ):
                activity.record(
                    "page_open",
                    page="video_file",
                    session_code=code,
                    visitor_code=visitor_code,
                )
        return response

    async def read_small_json(request: Request):
        # Same-origin POST required, including login/logout; no wildcard CORS.
        expected = str(request.base_url).rstrip("/")
        if request.headers.get("origin") != expected:
            raise HTTPException(status_code=403, detail="Origine refusée")
        if request.headers.get("content-type", "").split(";")[0] != "application/json":
            raise HTTPException(status_code=415, detail="JSON requis")
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > 2048:
                raise HTTPException(status_code=413, detail="Requête trop grande")
        try:
            return json.loads(body)
        except (ValueError, UnicodeDecodeError):
            raise HTTPException(status_code=400, detail="JSON invalide") from None

    def require_admin(request: Request):
        if not activity.authenticated(request.cookies.get(COOKIE)):
            raise HTTPException(status_code=401, detail="Connexion administrateur requise")

    @app.get("/admin", include_in_schema=False)
    def admin_page():
        return FileResponse(PUBLIC / "admin.html", media_type="text/html")

    @app.get("/admin/admin.js", include_in_schema=False)
    def admin_script():
        return FileResponse(PUBLIC / "admin.js", media_type="text/javascript")

    @app.get("/admin/admin.css", include_in_schema=False)
    def admin_style():
        return FileResponse(PUBLIC / "admin.css", media_type="text/css")

    @app.post("/admin/api/login", include_in_schema=False)
    async def admin_login(request: Request):
        data = await read_small_json(request)
        try:
            login = LoginInput.model_validate(data)
        except ValidationError:
            raise HTTPException(status_code=422, detail="Identifiants invalides") from None
        token, status = activity.login(login.username, login.password)
        if token is None:
            message = (
                "Attendez cinq minutes avant de réessayer."
                if status == 429
                else "Connexion refusée."
            )
            return JSONResponse({"detail": message}, status_code=status)
        response = JSONResponse({"authenticated": True, "expires_in": SESSION_TTL})
        public_host = (request.url.hostname or "").endswith(".trycloudflare.com")
        response.set_cookie(
            COOKIE,
            token,
            max_age=SESSION_TTL,
            httponly=True,
            secure=public_host or request.url.scheme == "https",
            samesite="strict",
            path="/admin",
        )
        return response

    @app.post("/admin/api/logout", include_in_schema=False)
    async def admin_logout(request: Request):
        await read_small_json(request)
        require_admin(request)
        activity.logout(request.cookies.get(COOKIE))
        response = JSONResponse({"authenticated": False})
        response.delete_cookie(COOKIE, path="/admin", httponly=True, samesite="strict")
        return response

    @app.get("/admin/api/activity", include_in_schema=False)
    def admin_activity(
        request: Request,
        session_code: str | None = Query(default=None, pattern=r"^S0-[A-F0-9]{8}$"),
        visitor_code: str | None = Query(default=None, pattern=r"^VIS-[A-F0-9]{12}$"),
    ):
        require_admin(request)
        return activity.report(session_code, visitor_code)

    @app.get("/admin/api/export", include_in_schema=False)
    def admin_export(
        request: Request,
        session_code: str | None = Query(default=None, pattern=r"^S0-[A-F0-9]{8}$"),
        visitor_code: str | None = Query(default=None, pattern=r"^VIS-[A-F0-9]{12}$"),
    ):
        require_admin(request)
        return Response(
            json.dumps(
                activity.report(session_code, visitor_code),
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="SimuEmploi_Activite_Demo.json"'},
        )

    @app.post("/api/demo/activity", include_in_schema=False)
    async def browser_activity(request: Request):
        data = await read_small_json(request)
        try:
            event = ActivityInput.model_validate(data)
        except ValidationError:
            # Do not echo submitted bodies, which might contain personal text.
            raise HTTPException(status_code=422, detail="Événement invalide") from None
        tester = activity.identify(request.cookies.get(TESTER_COOKIE))
        if not tester or tester["session_code"] != event.session_code:
            raise HTTPException(status_code=403, detail="Code non associé à ce navigateur")
        detail = event.model_dump(exclude={"event", "session_code"}, exclude_none=True)
        if not activity.record(
            event.event,
            session_code=event.session_code,
            detail=detail,
            visitor_code=activity.visitor(request.cookies.get(VISITOR_COOKIE)),
        ):
            raise HTTPException(status_code=429, detail="Limite temporaire atteinte")
        return Response(status_code=204)

    @app.get("/api/demo/visitor", include_in_schema=False)
    def own_visitor(request: Request):
        return {"visitor_code": activity.visitor(request.cookies.get(VISITOR_COOKIE))}

    @app.get("/api/demo/profile", include_in_schema=False)
    def own_tester_profile(request: Request):
        own = activity.identify(request.cookies.get(TESTER_COOKIE))
        return {"active": bool(own), "profile": own}

    @app.post("/api/demo/profile", include_in_schema=False)
    async def declare_tester(request: Request):
        data = await read_small_json(request)
        try:
            profile = TesterInput.model_validate(data)
        except ValidationError:
            raise HTTPException(status_code=422, detail="Profil invalide") from None
        try:
            own, token = activity.register_tester(profile, request.cookies.get(TESTER_COOKIE))
        except ValueError:
            raise HTTPException(status_code=429, detail="Limite temporaire atteinte") from None
        response = JSONResponse({"active": True, "profile": own})
        code, visitor_token = activity.ensure_visitor(request.cookies.get(VISITOR_COOKIE))
        activity.link_visitor(code, own["session_code"])
        set_visitor_cookie(response, request, visitor_token)
        response.set_cookie(
            TESTER_COOKIE,
            token,
            max_age=TESTER_TTL,
            httponly=True,
            secure=request.url.scheme == "https"
            or (request.url.hostname or "").endswith(".trycloudflare.com"),
            samesite="strict",
            path="/",
        )
        return response

    @app.post("/api/demo/profile/revoke", include_in_schema=False)
    async def stop_tester_tracking(request: Request):
        await read_small_json(request)
        activity.revoke_tester(request.cookies.get(TESTER_COOKIE))
        response = JSONResponse({"active": False, "profile": None})
        response.delete_cookie(TESTER_COOKIE, path="/", httponly=True, samesite="strict")
        # Keep old records but stop linking subsequent anonymous access to the profile.
        activity.expire_visitor(request.cookies.get(VISITOR_COOKIE))
        _, token = activity.ensure_visitor(None)
        response.delete_cookie(VISITOR_COOKIE, path="/", httponly=True, samesite="strict")
        set_visitor_cookie(response, request, token)
        return response

    @app.get("/guide-essais.pdf", include_in_schema=False)
    def trial_guide():
        if not PDF_FILE.is_file():
            raise HTTPException(status_code=404)
        return FileResponse(
            PDF_FILE,
            media_type="application/pdf",
            filename=PDF_FILE.name,
            content_disposition_type="inline",
        )

    @app.get("/", include_in_schema=False)
    def portal():
        return FileResponse(PUBLIC / "index.html", media_type="text/html")

    @app.get("/demo.css", include_in_schema=False)
    def style():
        return FileResponse(PUBLIC / "demo.css", media_type="text/css")

    @app.get("/demo.js", include_in_schema=False)
    def script():
        return FileResponse(PUBLIC / "demo.js", media_type="text/javascript")

    @app.get("/activity.js", include_in_schema=False)
    def activity_script():
        return FileResponse(PUBLIC / "activity.js", media_type="text/javascript")

    @app.get("/video", include_in_schema=False)
    def video_page():
        return FileResponse(PUBLIC / "video.html", media_type="text/html")

    @app.api_route("/video-demo.mp4", methods=["GET", "HEAD"], include_in_schema=False)
    def video_file(download: bool = False):
        if not VIDEO_FILE.is_file():
            raise HTTPException(status_code=404)
        return FileResponse(
            VIDEO_FILE,
            media_type="video/mp4",
            filename=VIDEO_FILE.name,
            content_disposition_type="attachment" if download else "inline",
        )

    @app.get("/video-poster.png", include_in_schema=False)
    def video_poster():
        return FileResponse(VIDEO_ROOT / "poster.png", media_type="image/png")

    @app.get("/video-demo.vtt", include_in_schema=False)
    def video_subtitles():
        return FileResponse(VIDEO_ROOT / "sous-titres.vtt", media_type="text/vtt")

    @app.get("/video-chapters.json", include_in_schema=False)
    def video_chapters():
        return FileResponse(VIDEO_ROOT / "chapitres.json", media_type="application/json")

    @app.get("/video.js", include_in_schema=False)
    def video_script():
        return FileResponse(PUBLIC / "video.js", media_type="text/javascript")

    @app.get("/maquettes/{filename}", include_in_schema=False)
    def mockup(filename: str):
        if filename not in {"candidat.html", "medias.html"}:
            raise HTTPException(status_code=404)
        source = (REVIEW / filename).read_text(encoding="utf-8")
        source = source.replace('href="../atelier.html"', 'href="/" target="_top"')
        source = source.replace("Retour à l’atelier", "Retour au guide des tests")
        return HTMLResponse(source)

    built = APPLICATION / "frontend" / "dist"
    if not (built / "index.html").is_file():
        raise RuntimeError("Construire le frontend avec --base=/application/ avant le lancement.")
    app.mount("/application", StaticFiles(directory=built, html=True), name="application")
    return app
