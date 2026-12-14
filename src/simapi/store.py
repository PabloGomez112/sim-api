"""Persistencia y normalizacion del estado de SimAPI.

El estado es un unico documento JSON con la forma:

    {
      "schema_version": "1.0.0",
      "activeProjectId": "proj-ecommerce",
      "selectedEndpointId": "ep-usuarios",
      "theme": "swiss",
      "mode": "light",
      "projects": [ ... ]
    }

La UI y el servidor de simulacion comparten la misma instancia de ``Store``.
"""

from __future__ import annotations

import copy
import json
import os
import re
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable

from sim_api.schema import FIELD_TYPES, HTTP_METHODS, STATUS_CODES, sample_object

THEMES = ("swiss", "industrial", "win95")
MODES = ("light", "dark")
LANGUAGES = ("es", "en")


# ---------------------------------------------------------------------------
# Helpers de normalizacion
# ---------------------------------------------------------------------------
def _as_dict(value: Any, fallback: dict | None = None) -> dict:
    if isinstance(value, dict):
        return value
    return dict(fallback or {})


def _as_list(value: Any) -> list:
    return value if isinstance(value, list) else []


def _state_fingerprint(raw: str) -> dict | None:
    """Devuelve el estado sin la marca de tiempo para comparar escrituras."""
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    data.pop("saved_at", None)
    return data


def _as_bool(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "si", "sí", "on")
    return default


def _clean_str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    text = str(value)
    return text if text.strip() else default


def _clean_id(value: Any, prefix: str) -> str:
    """IDs seguros para usarse en atributos HTML y en el enrutador."""
    text = str(value or "").strip()
    text = re.sub(r"[^A-Za-z0-9_.-]", "-", text)
    return text or f"{prefix}-{uuid.uuid4().hex[:10]}"


def _clean_path(value: Any, default: str = "/ruta") -> str:
    path = _clean_str(value, default).strip()
    if not path.startswith("/"):
        path = "/" + path
    # Evita espacios y rutas vacias; conserva :parametros.
    path = path.replace(" ", "-")
    return path or default


def _clean_port(value: Any, default: int = 8080) -> int:
    try:
        port = int(value)
    except (TypeError, ValueError):
        port = default
    if port < 1024 or port > 65535:
        port = default
    return port


def _default_method(enabled: bool = False, status: int = 200, source: str = "memory", body: str = "{}") -> dict:
    return {
        "enabled": bool(enabled),
        "status": int(status),
        "source": source if source in ("memory", "hardcoded") else "memory",
        "body": body if isinstance(body, str) else json.dumps(body, ensure_ascii=False, indent=2),
    }


def normalize_methods(methods: Any, default_source: str = "memory") -> dict:
    raw = _as_dict(methods)
    result: dict = {}
    for verb in HTTP_METHODS:
        cfg = raw.get(verb)
        if not isinstance(cfg, dict):
            status = 201 if verb == "POST" else (204 if verb == "DELETE" else 200)
            cfg = _default_method(False, status, default_source, "{}")
        status = cfg.get("status")
        try:
            status = int(status)
        except (TypeError, ValueError):
            status = 200
        if status not in STATUS_CODES:
            status = 200
        result[verb] = _default_method(
            _as_bool(cfg.get("enabled")),
            status,
            cfg.get("source") if cfg.get("source") in ("memory", "hardcoded") else default_source,
            cfg.get("body", "{}"),
        )
    return result


def normalize_endpoint(raw: Any, groups: list[str]) -> dict | None:
    if not isinstance(raw, dict):
        return None
    group = _clean_str(raw.get("group"), groups[0] if groups else "General")
    if groups and group not in groups:
        group = groups[0]
    entity_id = _clean_id(raw.get("entityId"), "ent") if raw.get("entityId") else ""
    default_source = "memory" if entity_id else "hardcoded"
    parent_id = _clean_id(raw.get("parentId"), "ep") if raw.get("parentId") else None
    return {
        "id": _clean_id(raw.get("id"), "ep"),
        "parentId": parent_id,
        "group": group,
        "path": _clean_path(raw.get("path"), "/ruta"),
        "description": _clean_str(raw.get("description"), ""),
        "entityId": entity_id,
        "requireToken": _as_bool(raw.get("requireToken")),
        "checkCookieRole": _as_bool(raw.get("checkCookieRole")),
        "methods": normalize_methods(raw.get("methods"), default_source),
    }


def normalize_entity(raw: Any) -> dict | None:
    if not isinstance(raw, dict):
        return None
    fields = []
    for field in _as_list(raw.get("fields")):
        if not isinstance(field, dict):
            continue
        name = _clean_str(field.get("name"), "campo").replace(" ", "_")
        ftype = field.get("type") if field.get("type") in FIELD_TYPES else "String"
        fields.append({"name": name, "type": ftype})
    if not fields:
        fields = [{"name": "id", "type": "Int"}, {"name": "nombre", "type": "String"}]
    return {
        "id": _clean_id(raw.get("id"), "ent"),
        "name": _clean_str(raw.get("name"), "Entidad"),
        "fields": fields,
    }


def normalize_security(raw: Any) -> dict:
    sec = _as_dict(raw)
    behavior = sec.get("guestBehavior")
    if behavior not in ("forbidden", "masked"):
        behavior = "forbidden"
    return {
        "bearerToken": _clean_str(sec.get("bearerToken"), "simapi_token_2026"),
        "globalTokenEnforce": _as_bool(sec.get("globalTokenEnforce")),
        "cookieName": _clean_str(sec.get("cookieName"), "simapi_role").replace(" ", "_"),
        "guestBehavior": behavior,
    }


def normalize_project(raw: Any, fallback_port: int = 8080) -> dict | None:
    if not isinstance(raw, dict):
        return None
    groups = [str(g) for g in _as_list(raw.get("groups")) if str(g).strip()]
    if not groups:
        groups = ["General"]

    entities = []
    for item in _as_list(raw.get("entities")):
        normalized = normalize_entity(item)
        if normalized:
            entities.append(normalized)
    entity_ids = {e["id"] for e in entities}

    endpoints = []
    for item in _as_list(raw.get("endpoints")):
        normalized = normalize_endpoint(item, groups)
        if normalized:
            if normalized["entityId"] and normalized["entityId"] not in entity_ids:
                normalized["entityId"] = ""
            endpoints.append(normalized)
    if not endpoints:
        endpoints = [
            {
                "id": f"ep-init-{int(time.time() * 1000)}",
                "parentId": None,
                "group": groups[0],
                "path": "/estado",
                "description": "Verificacion de estado del servicio",
                "entityId": "",
                "requireToken": False,
                "checkCookieRole": False,
                "methods": normalize_methods(
                    {
                        "GET": {
                            "enabled": True,
                            "status": 200,
                            "source": "hardcoded",
                            "body": json.dumps({"estado": "activo"}, ensure_ascii=False, indent=2),
                        }
                    },
                    "hardcoded",
                ),
            }
        ]

    memory_raw = _as_dict(raw.get("memory"))
    memory: dict = {}
    for entity in entities:
        records = memory_raw.get(entity["id"])
        memory[entity["id"]] = [r for r in _as_list(records) if isinstance(r, dict)]

    collapsed = {}
    for group, value in _as_dict(raw.get("collapsedGroups")).items():
        collapsed[str(group)] = _as_bool(value)

    return {
        "id": _clean_id(raw.get("id"), "proj"),
        "name": _clean_str(raw.get("name"), "Proyecto SimAPI"),
        "port": _clean_port(raw.get("port"), fallback_port),
        "serverActive": _as_bool(raw.get("serverActive"), True),
        "groups": groups,
        "collapsedGroups": collapsed,
        "security": normalize_security(raw.get("security")),
        "entities": entities,
        "memory": memory,
        "endpoints": endpoints,
    }


def normalize_state(raw: Any, defaults: dict) -> dict:
    raw = _as_dict(raw)
    projects_raw = _as_list(raw.get("projects"))
    if not projects_raw:
        projects_raw = defaults.get("projects", [])

    projects = []
    seen_ids: set[str] = set()
    base_port = 8080
    for item in projects_raw:
        project = normalize_project(item, base_port)
        if not project:
            continue
        if project["id"] in seen_ids:
            project["id"] = f"{project['id']}-{len(seen_ids) + 1}"
        seen_ids.add(project["id"])
        projects.append(project)
        base_port += 10
    if not projects:
        projects = [normalize_project({"name": "Proyecto SimAPI"}, 8080)]

    project_ids = {p["id"] for p in projects}
    active = _clean_str(raw.get("activeProjectId"), projects[0]["id"])
    if active not in project_ids:
        active = projects[0]["id"]

    active_project = next(p for p in projects if p["id"] == active)
    endpoint_ids = {ep["id"] for ep in active_project["endpoints"]}
    selected = _clean_str(raw.get("selectedEndpointId"), "")
    if selected not in endpoint_ids:
        selected = active_project["endpoints"][0]["id"]

    theme = raw.get("theme") if raw.get("theme") in THEMES else "swiss"
    mode = raw.get("mode") if raw.get("mode") in MODES else "light"
    language = raw.get("language") if raw.get("language") in LANGUAGES else "es"

    return {
        "schema_version": "1.0.0",
        "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "activeProjectId": active,
        "selectedEndpointId": selected,
        "theme": theme,
        "mode": mode,
        "language": language,
        "projects": projects,
    }


# ---------------------------------------------------------------------------
# Store
# ---------------------------------------------------------------------------
class Store:
    """Estado compartido con escritura atomica a disco.

    Todas las lecturas devuelven copias profundas para que la UI y los hilos
    del servidor HTTP nunca compartan estructuras mutables.
    """

    def __init__(self, data_dir: Path, defaults_path: Path | None = None) -> None:
        self._lock = threading.RLock()
        self.data_dir = Path(data_dir)
        self.data_file = self.data_dir / "state.json"
        self.backup_file = self.data_dir / "state.anterior.json"
        self.history_dir = self.data_dir / "historial"
        self.defaults_path = Path(defaults_path) if defaults_path else Path(__file__).with_name("defaults.json")
        self.last_error: str | None = None
        self._defaults_state = self._load_defaults()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._state = self._load_state()

    # -- carga -------------------------------------------------------------
    def _load_defaults(self) -> dict:
        try:
            raw = json.loads(self.defaults_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raw = []
        if isinstance(raw, list):
            raw = {"projects": raw}
        raw.setdefault("activeProjectId", "proj-ecommerce")
        raw.setdefault("selectedEndpointId", "ep-usuarios")
        raw.setdefault("theme", "swiss")
        raw.setdefault("mode", "light")
        return normalize_state(raw, {"projects": raw.get("projects", [])})

    def _load_state(self) -> dict:
        if self.data_file.exists():
            try:
                raw = json.loads(self.data_file.read_text(encoding="utf-8"))
                return normalize_state(raw, self._defaults_state)
            except (OSError, json.JSONDecodeError):
                # Conserva el archivo dañado para diagnostico y arranca limpio.
                try:
                    backup = self.data_file.with_suffix(f".corrupt-{int(time.time())}.json")
                    self.data_file.replace(backup)
                except OSError:
                    pass
        return copy.deepcopy(self._defaults_state)

    # -- lectura -----------------------------------------------------------
    def snapshot(self) -> dict:
        with self._lock:
            return copy.deepcopy(self._state)

    def defaults_snapshot(self) -> dict:
        return copy.deepcopy(self._defaults_state)

    def get_project(self, project_id: str) -> dict | None:
        with self._lock:
            for project in self._state["projects"]:
                if project["id"] == project_id:
                    return copy.deepcopy(project)
        return None

    # -- escritura ---------------------------------------------------------
    def replace(self, payload: dict) -> dict:
        with self._lock:
            normalized = normalize_state(payload, self._defaults_state)
            self._state = normalized
            self._persist_locked()
            return copy.deepcopy(self._state)

    def set_active(self, project_id: str, endpoint_id: str | None = None) -> dict:
        with self._lock:
            projects = self._state["projects"]
            if not any(p["id"] == project_id for p in projects):
                return copy.deepcopy(self._state)
            self._state["activeProjectId"] = project_id
            if endpoint_id:
                self._state["selectedEndpointId"] = endpoint_id
            else:
                project = next(p for p in projects if p["id"] == project_id)
                self._state["selectedEndpointId"] = project["endpoints"][0]["id"]
            self._persist_locked()
            return copy.deepcopy(self._state)

    def set_server_active(self, project_id: str, active: bool) -> dict:
        with self._lock:
            for project in self._state["projects"]:
                if project["id"] == project_id:
                    project["serverActive"] = bool(active)
                    break
            self._persist_locked()
            return copy.deepcopy(self._state)

    def set_port(self, project_id: str, port: int) -> tuple[dict, str | None]:
        with self._lock:
            if port < 1024 or port > 65535:
                return copy.deepcopy(self._state), "El puerto debe estar entre 1024 y 65535."
            for project in self._state["projects"]:
                if project["id"] == project_id:
                    project["port"] = int(port)
                    break
            self._persist_locked()
            return copy.deepcopy(self._state), None

    def reset_memory(self, project_id: str) -> dict:
        with self._lock:
            project = next((p for p in self._state["projects"] if p["id"] == project_id), None)
            if not project:
                return copy.deepcopy(self._state)
            default_project = next(
                (p for p in self._defaults_state["projects"] if p["id"] == project_id), None
            )
            if default_project:
                project["memory"] = {
                    entity["id"]: copy.deepcopy(default_project["memory"].get(entity["id"], []))
                    for entity in project["entities"]
                }
            else:
                project["memory"] = {
                    entity["id"]: [sample_object(entity, 0)] for entity in project["entities"]
                }
            self._persist_locked()
            return copy.deepcopy(self._state)

    def mutate_project(self, project_id: str, callback: Callable[[dict], Any]) -> Any:
        """Aplica una mutacion (por ejemplo memoria) y persiste el resultado."""
        with self._lock:
            project = next((p for p in self._state["projects"] if p["id"] == project_id), None)
            if project is None:
                raise KeyError(project_id)
            result = callback(project)
            self._persist_locked()
            return copy.deepcopy(result)

    def persist(self) -> None:
        with self._lock:
            self._persist_locked()

    def _persist_locked(self) -> None:
        self._state["saved_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        payload = json.dumps(self._state, ensure_ascii=False, indent=2)
        # Conserva la version anterior antes de sobrescribir, pero solo si el
        # contenido cambio de verdad: las escrituras repetidas de la UI (misma
        # configuracion, distinta marca de tiempo) no deben pisar el respaldo.
        try:
            if self.data_file.exists():
                current = self.data_file.read_text(encoding="utf-8")
                current_fp = _state_fingerprint(current)
                new_fp = _state_fingerprint(payload)
                if current_fp is not None and current_fp == new_fp:
                    self.last_error = None
                    return
                self.backup_file.write_text(current, encoding="utf-8")
        except OSError:
            pass
        tmp = self.data_file.with_suffix(".tmp")
        try:
            tmp.write_text(payload, encoding="utf-8")
            os.replace(tmp, self.data_file)
            self.last_error = None
        except OSError as exc:
            # La app sigue operando en memoria, pero el error se expone a la UI.
            self.last_error = f"{type(exc).__name__}: {exc}"
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

    def save_checkpoint(self, label: str = "") -> Path | None:
        """Guarda una copia con marca de tiempo en data/historial/."""
        with self._lock:
            try:
                self.history_dir.mkdir(parents=True, exist_ok=True)
                stamp = time.strftime("%Y%m%d-%H%M%S")
                clean = re.sub(r"[^A-Za-z0-9_.-]", "-", label.strip())[:40]
                name = f"state-{stamp}{('-'+clean) if clean else ''}.json"
                target = self.history_dir / name
                target.write_text(json.dumps(self._state, ensure_ascii=False, indent=2), encoding="utf-8")
                return target
            except OSError as exc:
                self.last_error = f"{type(exc).__name__}: {exc}"
                return None

    def restore_previous(self) -> tuple[dict | None, str | None]:
        """Restaura state.anterior.json conservando el estado actual en historial."""
        with self._lock:
            if not self.backup_file.exists():
                return None, "No hay una version anterior guardada."
            try:
                raw = json.loads(self.backup_file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                return None, f"{type(exc).__name__}: {exc}"
            # Respalda el estado actual antes de volver atras.
            try:
                self.history_dir.mkdir(parents=True, exist_ok=True)
                stamp = time.strftime("%Y%m%d-%H%M%S")
                (self.history_dir / f"state-antes-de-restaurar-{stamp}.json").write_text(
                    json.dumps(self._state, ensure_ascii=False, indent=2), encoding="utf-8"
                )
            except OSError:
                pass
            normalized = normalize_state(raw, self._defaults_state)
            self._state = normalized
            # Escribe el estado restaurado sin volver a copiar el backup encima.
            self._state["saved_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            try:
                self.data_file.write_text(
                    json.dumps(self._state, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                self.last_error = None
            except OSError as exc:
                self.last_error = f"{type(exc).__name__}: {exc}"
                return None, self.last_error
            return copy.deepcopy(self._state), None
