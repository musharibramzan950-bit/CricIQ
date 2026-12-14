import csv
import io
import json
import logging
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import JSON, Boolean, Integer, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from .engine import Engine
from .sim import simulate, tournament


class Base(DeclarativeBase):
    pass


class Prediction(Base):
    __tablename__ = "predictions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created: Mapped[str] = mapped_column(String)
    favorite: Mapped[bool] = mapped_column(Boolean, default=False)
    match: Mapped[dict] = mapped_column(JSON)
    result: Mapped[dict] = mapped_column(JSON)


class Match(BaseModel):
    model_config = ConfigDict(extra="forbid")
    c: str
    a: str
    b: str
    v: str
    toss: str = ""
    decision: Literal["", "bat", "field"] = ""
    xa: tuple[str, ...] = Field(default=(), max_length=11)
    xb: tuple[str, ...] = Field(default=(), max_length=11)


class Live(Match):
    runs: int = Field(ge=0, le=1500)
    wickets: int = Field(ge=0, le=10)
    overs: str
    target: int = Field(ge=0, le=1500, default=0)
    p: str = ""
    q: str = ""
    bow: str = ""


class Simulation(Match):
    seed: int | None = Field(None, ge=0)


class Cup(BaseModel):
    c: str
    teams: list[str]
    v: str
    locks: dict[str, str] = {}
    seed: int | None = Field(None, ge=0)


class Mark(BaseModel):
    favorite: bool


log = logging.getLogger("criciq")
db = create_engine(
    "sqlite:///" + os.getenv("CRICIQ_DB", "data/criciq.db"),
    connect_args={"check_same_thread": False},
)
Base.metadata.create_all(db)
engine = Engine()
job = {"running": False, "message": "Ready"}
guard = threading.Lock()
app = FastAPI(
    docs_url=None,
    redoc_url=None,
    title="CricIQ",
    version="1.0",
    description="Local cricket analytics. Scores and probabilities are statistical estimates.",
)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)


@app.exception_handler(ValueError)
async def invalid(request, exc):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.middleware("http")
async def monitor(req: Request, call_next):
    if (
        req.method != "GET"
        and req.headers.get("origin")
        and req.headers["origin"]
        not in [
            "http://" + req.headers.get("host", ""),
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    ):
        return JSONResponse({"detail": "Local requests only"}, status_code=403)
    start = time.monotonic()
    try:
        resp = await call_next(req)
        if req.url.path.startswith("/api/"):
            log.info(
                "%s %s %s %.3fs",
                req.method,
                req.url.path,
                resp.status_code,
                time.monotonic() - start,
            )
        return resp
    except Exception:
        log.exception("API failure")
        return JSONResponse(
            {"detail": "Request failed. See criciq.log for details."}, status_code=500
        )


@app.get("/docs", include_in_schema=False)
def swagger():
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="CricIQ API",
        swagger_js_url="/api-docs/swagger-ui-bundle.js",
        swagger_css_url="/api-docs/swagger-ui.css",
        swagger_favicon_url="/logo.svg",
        swagger_ui_parameters={"validatorUrl": None},
    )


@app.get("/api/catalog")
def catalog():
    return dict(
        competitions=engine.catalog,
        start=engine.start,
        end=engine.end,
        matches=engine.n,
        recent=engine.latest[::-1],
        version=engine.version,
        manifest=json.loads(Path("data/manifest.json").read_text()),
    )


@app.post("/api/predict")
def predict(m: Match, record: bool = True):
    result = engine.predict(**m.model_dump())
    if not record:
        return result
    with Session(db) as session:
        row = Prediction(
            match=m.model_dump(),
            result=result,
            created=datetime.now(timezone.utc).isoformat(),
        )
        session.add(row)
        session.commit()
        return dict(result, id=row.id)


@app.post("/api/live")
def live(m: Live):
    return engine.live(m)


@app.post("/api/simulate")
def simulation(m: Simulation):
    return simulate(engine, m)


@app.post("/api/tournament")
def competition(m: Cup):
    return tournament(engine, m)


@app.post("/api/teams")
def teams(m: Match):
    return engine.predict(**m.model_dump())["teams"]


@app.post("/api/players")
def players(m: Match):
    return [engine.players(m.c, t, m.v, u) for t, u in [(m.a, m.b), (m.b, m.a)]]


@app.post("/api/xi")
def lineup(m: Match, keeper: str = ""):
    return engine.xi(m.c, m.a, m.v, m.b, m.xb, keeper)


@app.get("/api/models")
def models():
    return dict(
        version=engine.version,
        results=engine.scores,
        job=job,
        history=sorted([p.stem for p in Path("models").glob("*.json")], reverse=True),
    )


def refit():
    try:
        from .train import train

        train(
            lambda msg: job.update(
                message=msg.split("  (")[0][:70]
                if not msg.startswith("{")
                else "Evaluating candidates"
            )
        )
        engine.load()
        engine.players.cache_clear()
        job.update(message="Training complete")
    except Exception:
        log.exception("Training failed")
        job.update(message="Training failed. See criciq.log.")
    finally:
        job.update(running=False)


@app.post("/api/retrain", status_code=202)
def retrain():
    with guard:
        if job["running"]:
            raise HTTPException(409, "Training is already in progress.")
        job.update(running=True, message="Starting training")
        threading.Thread(target=refit, daemon=True).start()
    return job


@app.get("/api/history")
def history(favorites: bool = False):
    with Session(db) as s:
        stmt = select(Prediction).order_by(Prediction.id.desc())
        if favorites:
            stmt = stmt.where(Prediction.favorite == True)
        return [
            dict(
                id=r.id,
                created=r.created,
                favorite=r.favorite,
                match=r.match,
                result=r.result,
            )
            for r in s.scalars(stmt)
        ]


def find(s, id):
    row = s.get(Prediction, id)
    if not row:
        raise HTTPException(404, "Prediction not found.")
    return row


@app.patch("/api/history/{id}")
def favorite(id: int, m: Mark):
    with Session(db) as s:
        r = find(s, id)
        r.favorite = m.favorite
        s.commit()
    return m


@app.delete("/api/history/{id}")
def delete(id: int):
    with Session(db) as s:
        s.delete(find(s, id))
        s.commit()
    return {"deleted": id}


@app.get("/api/history/{id}/report.{ext}")
def report(id: int, ext: Literal["csv", "pdf"]):
    with Session(db) as s:
        row = find(s, id)
        m = row.match
        r = row.result
        info = [
            ("Competition", m["c"]),
            ("Venue", m["v"]),
            ("Toss", m["toss"] or "Unknown"),
            ("Decision", m["decision"] or "Unknown"),
            (m["a"] + " win", str(r["p"]) + "%"),
            (m["b"] + " win", str(round(100 - r["p"], 1)) + "%"),
            ("First innings", str(r["score"]) + " runs"),
            ("Interval", f"{r['low']} to {r['high']} runs"),
            ("Model", r["model"]),
            ("Version", r["version"]),
            ("Created UTC", row.created[:19]),
        ]
    info.extend((x["label"], f"{x['value']:+.2f} pp") for x in r["factors"][:5])
    headers = {"Content-Disposition": f"attachment; filename=CricIQ-{id}.{ext}"}
    if ext == "csv":
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["Metric", "Value"])
        writer.writerows(info)
        return Response(buffer.getvalue(), headers=headers, media_type="text/csv")
    from reportlab.lib.colors import HexColor
    from reportlab.pdfgen.canvas import Canvas

    data = io.BytesIO()
    pdf = Canvas(data, pagesize=(595, 842))
    pdf.setTitle("CricIQ match report")
    pdf.setFillColor(HexColor("#0c1620"))
    pdf.rect(0, 706, 595, 136, fill=1, stroke=0)
    pdf.setFillColor(HexColor("#b3f747"))
    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawString(40, 794, "CricIQ    /    MATCH FORECAST")
    title = m["a"] + "  vs  " + m["b"]
    pdf.setFillColorRGB(1, 1, 1)
    pdf.setFont("Helvetica-Bold", min(24, 900 / len(title)))
    pdf.drawString(40, 740, title)
    for i, (k, v) in enumerate(info):
        y = 669 - i * 33
        pdf.setFillColor(HexColor("#435567"))
        pdf.setFont("Helvetica", 11)
        pdf.drawString(40, y, k)
        pdf.setFillColor(HexColor("#122436"))
        pdf.setFont("Helvetica-Bold", min(11, 540 / len(str(v))))
        pdf.drawRightString(553, y, str(v))
        pdf.setStrokeColor(HexColor("#dae2e9"))
        pdf.line(40, y - 11, 553, y - 11)
    pdf.setFont("Helvetica", 10)
    pdf.drawString(
        40,
        100,
        "Factors show estimated percentage point contributions for " + m["a"] + ".",
    )
    pdf.drawString(
        40,
        80,
        "Statistical estimates only. Based on historical data from Cricsheet.org (ODC-By).",
    )
    pdf.save()
    return Response(data.getvalue(), headers=headers, media_type="application/pdf")


app.mount("/", StaticFiles(directory="dist", html=True, check_dir=False), name="ui")
