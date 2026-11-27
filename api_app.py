"""FastAPI entrypoint with JWT auth and JSON API endpoints."""

from __future__ import annotations

from dataclasses import asdict
import json
import os
from queue import Empty, Queue
from threading import Thread
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, EmailStr, Field

from app.env import load_env_file
from workbench.auth_storage import AuthStorage, UserRecord
from workbench.service import WorkbenchService, build_service_from_env_overrides

load_env_file()

JWT_SECRET = os.getenv("JWT_SECRET", "change-me-in-env")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))
DB_PATH = os.getenv("WORKBENCH_DB", "workbench.db")
KB_CHAT_VAULT = os.getenv("KB_CHAT_VAULT", os.getenv("OBSIDIAN_VAULT", "")).strip()
KB_RECIPE_VAULT = os.getenv("KB_RECIPE_VAULT", KB_CHAT_VAULT).strip()
KB_CHAT_COLLECTION = os.getenv("KB_CHAT_COLLECTION", "").strip() or None
KB_RECIPE_COLLECTION = os.getenv("KB_RECIPE_COLLECTION", "").strip() or None
KB_CHAT_CHROMA_PATH = os.getenv("KB_CHAT_CHROMA_PATH", "").strip() or None
KB_RECIPE_CHROMA_PATH = os.getenv("KB_RECIPE_CHROMA_PATH", "").strip() or None

app = FastAPI(title="Lab04 FastAPI", version="1.0.0")
auth_storage = AuthStorage(DB_PATH)
chat_service: WorkbenchService = build_service_from_env_overrides(
    kb_vault_override=KB_CHAT_VAULT or None,
    kb_collection_override=KB_CHAT_COLLECTION,
    chroma_path_override=KB_CHAT_CHROMA_PATH,
    notes_vault_override=KB_CHAT_VAULT or None,
)
recipe_service: WorkbenchService = build_service_from_env_overrides(
    kb_vault_override=KB_RECIPE_VAULT or None,
    kb_collection_override=KB_RECIPE_COLLECTION,
    chroma_path_override=KB_RECIPE_CHROMA_PATH,
    notes_vault_override=KB_CHAT_VAULT or None,
)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    name: str = Field(min_length=1)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict[str, Any]


class AskRequest(BaseModel):
    question: str = Field(min_length=1)


class TeamRequest(BaseModel):
    request: str = Field(min_length=1)


class SaveNoteRequest(BaseModel):
    title: str = Field(min_length=1)
    fact_text: str = Field(min_length=1)
    source: str = ""
    related_run_id: str | None = None


class RecipePersistRequest(BaseModel):
    recipe: dict[str, Any]
    source_run_id: str | None = None
    report_json: dict[str, Any] | None = None


class RunRatingRequest(BaseModel):
    run_id: str = Field(min_length=1)
    rating: int


def _create_access_token(user: UserRecord) -> str:
    expire = datetime.now(UTC) + timedelta(minutes=JWT_EXPIRE_MINUTES)
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "name": user.name,
        "is_admin": user.is_admin,
        "exp": expire,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def _decode_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc


def _extract_bearer(authorization: str | None) -> str:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing Authorization header")
    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Authorization header")
    return parts[1]


def get_current_user(authorization: str | None = Header(default=None)) -> UserRecord:
    token = _extract_bearer(authorization)
    payload = _decode_token(token)
    try:
        user_id = int(payload.get("sub") or 0)
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid subject in token") from exc

    user = auth_storage.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def require_admin(user: UserRecord = Depends(get_current_user)) -> UserRecord:
    if not user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin privileges required")
    return user


def _auth_response(user: UserRecord) -> AuthResponse:
    token = _create_access_token(user)
    return AuthResponse(
        access_token=token,
        user={"id": user.id, "email": user.email, "name": user.name, "is_admin": user.is_admin},
    )


@app.post("/auth/register", response_model=AuthResponse)
def auth_register(payload: RegisterRequest) -> AuthResponse:
    try:
        user = auth_storage.register_user(email=payload.email, password=payload.password, name=payload.name)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _auth_response(user)


@app.post("/auth/login", response_model=AuthResponse)
def auth_login(payload: LoginRequest) -> AuthResponse:
    user = auth_storage.authenticate_user(email=payload.email, password=payload.password)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    return _auth_response(user)


@app.get("/auth/me")
def auth_me(user: UserRecord = Depends(get_current_user)) -> dict[str, Any]:
    return {"id": user.id, "email": user.email, "name": user.name, "is_admin": user.is_admin}


@app.post("/api/ask")
def api_ask(payload: AskRequest, user: UserRecord = Depends(get_current_user)) -> dict[str, Any]:
    response = chat_service.ask(payload.question)
    return {
        "run_id": response.run_id,
        "answer": response.answer,
        "sources": response.sources,
        "user": {"id": user.id, "email": user.email},
    }


@app.post("/api/team/generate")
def api_team_generate(payload: TeamRequest, user: UserRecord = Depends(get_current_user)) -> dict[str, Any]:
    result = recipe_service.run_team(payload.request)
    return {
        "run_id": result.run_id,
        "report_json": result.report_json,
        "report_md": result.report_md,
        "trace": result.trace,
        "llm_trace": result.llm_trace,
        "kb_context": result.kb_context,
        "user": {"id": user.id, "email": user.email},
    }


@app.post("/api/team/generate-stream")
def api_team_generate_stream(payload: TeamRequest, user: UserRecord = Depends(get_current_user)) -> StreamingResponse:
    queue: Queue[Any] = Queue()
    done_marker = object()

    def _emit_event(event: dict[str, Any]) -> None:
        queue.put({"type": "event", "event": event})

    def _worker() -> None:
        try:
            result = recipe_service.run_team(payload.request, on_event=_emit_event)
            queue.put(
                {
                    "type": "result",
                    "result": {
                        "run_id": result.run_id,
                        "report_json": result.report_json,
                        "report_md": result.report_md,
                        "trace": result.trace,
                        "llm_trace": result.llm_trace,
                        "kb_context": result.kb_context,
                        "user": {"id": user.id, "email": user.email},
                    },
                }
            )
        except Exception as exc:
            queue.put({"type": "error", "detail": str(exc)})
        finally:
            queue.put(done_marker)

    Thread(target=_worker, daemon=True).start()

    def _stream():
        while True:
            try:
                item = queue.get(timeout=20)
            except Empty:
                yield json.dumps({"type": "keepalive"}, ensure_ascii=False) + "\n"
                continue

            if item is done_marker:
                break

            yield json.dumps(item, ensure_ascii=False) + "\n"

    return StreamingResponse(_stream(), media_type="application/x-ndjson")


@app.post("/api/notes/save")
def api_save_note(payload: SaveNoteRequest, admin: UserRecord = Depends(require_admin)) -> dict[str, Any]:
    saved = chat_service.save_note(
        title=payload.title,
        fact_text=payload.fact_text,
        source=payload.source,
        related_run_id=payload.related_run_id,
    )
    return {
        "saved": saved,
        "by_admin": {"id": admin.id, "email": admin.email, "name": admin.name},
    }


@app.post("/api/recipes/review-save")
def api_review_and_save_recipe(payload: RecipePersistRequest, user: UserRecord = Depends(get_current_user)) -> dict[str, Any]:
    result = recipe_service.review_and_save_recipe_to_db(
        recipe=payload.recipe,
        source_run_id=payload.source_run_id,
        created_by_user_id=user.id,
        report_json=payload.report_json,
    )
    if result.get("review") is not None:
        result["review"] = asdict(result["review"])
    result["user"] = {"id": user.id, "email": user.email}
    return result


@app.get("/api/recipes")
def api_list_recipes(limit: int = 500, user: UserRecord = Depends(get_current_user)) -> dict[str, Any]:
    records = recipe_service.list_saved_recipes(limit=limit)
    return {
        "recipes": [asdict(record) for record in records],
        "user": {"id": user.id, "email": user.email},
    }


@app.get("/api/recipes/{recipe_id}")
def api_get_recipe(recipe_id: int, user: UserRecord = Depends(get_current_user)) -> dict[str, Any]:
    record = recipe_service.get_saved_recipe(recipe_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
    return {
        "recipe": asdict(record),
        "user": {"id": user.id, "email": user.email},
    }


@app.post("/api/recipes/{recipe_id}/export/github-issue")
def api_export_recipe_to_github_issue(recipe_id: int, user: UserRecord = Depends(get_current_user)) -> dict[str, Any]:
    try:
        result = recipe_service.export_recipe_to_github_issue(recipe_id, exported_by=user.email)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    return {
        **result,
        "user": {"id": user.id, "email": user.email},
    }


@app.get("/api/ingredients")
def api_ingredients(limit: int = 1000, user: UserRecord = Depends(get_current_user)) -> dict[str, Any]:
    items = recipe_service.list_ingredients_catalog(limit=limit)
    return {
        "ingredients": items,
        "user": {"id": user.id, "email": user.email},
    }


@app.get("/api/history")
def api_history(limit: int = 200, user: UserRecord = Depends(get_current_user)) -> dict[str, Any]:
    history = recipe_service.history(limit=limit)
    return {
        "metrics": history.get("metrics") or {},
        "runs": [asdict(run) for run in history.get("runs") or []],
        "user": {"id": user.id, "email": user.email},
    }


@app.post("/api/runs/rate")
def api_rate_run(payload: RunRatingRequest, user: UserRecord = Depends(get_current_user)) -> dict[str, Any]:
    try:
        recipe_service.rate_run(payload.run_id, payload.rating)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {
        "ok": True,
        "run_id": payload.run_id,
        "rating": payload.rating,
        "user": {"id": user.id, "email": user.email},
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api_app:app", host="127.0.0.1", port=8000, reload=True)
