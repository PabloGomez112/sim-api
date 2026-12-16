"""Persistencia y normalizacion del estado de SimAPI.

El estado es un unico documento JSON con la forma:

    {
      "schema_version": "1.2.0",
      "activeProjectId": "proj-empty",
      "selectedEndpointId": "",
      "theme": "swiss",
      "mode": "light",
      "projects": [ ... ],          # unico proyecto cargado en la sesion
      "recentProjects": [ ... ]     # proyectos guardados para "Abrir recientes"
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
STATE_SCHEMA_VERSION = "1.2.0"
DEFAULT_EMPTY_PROJECT_NAME = "Proyecto vacío"
LEGACY_EXAMPLE_IDS = ("proj-ecommerce", "proj-portal")
LEGACY_EXAMPLE_NAMES = ("Proyecto E-Commerce", "Portal Clientes")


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


def empty_project_payload(
    port: int = 8080,
    project_id: str = "proj-empty",
    name: str = DEFAULT_EMPTY_PROJECT_NAME,
    is_draft: bool = True,
) -> dict:
    """Proyecto vacio: sin rutas ni entidades, listo para empezar de cero."""
    return {
        "id": project_id,
        "name": name,
        "port": port,
        # Por defecto los proyectos arrancan con el servidor inactivo.
        "serverActive": False,
        "groups": ["General"],
        "collapsedGroups": {},
        "security": normalize_security({}),
        "entities": [],
        "memory": {},
        "endpoints": [],
        "isDraft": bool(is_draft),
    }


def is_pristine_draft(project: Any) -> bool:
    """Indica si es el proyecto vacio inicial sin ningun cambio del usuario."""
    if not isinstance(project, dict) or not _as_bool(project.get("isDraft")):
        return False
    if project.get("endpoints") or project.get("entities"):
        return False
    if any(_as_list(records) for records in _as_dict(project.get("memory")).values()):
        return False
    groups = [str(g) for g in _as_list(project.get("groups"))]
    if groups not in ([], ["General"]):
        return False
    sec = normalize_security(project.get("security"))
    default_sec = normalize_security({})
    return sec == default_sec


def normalize_project(raw: Any, fallback_port: int = 8080) -> dict | None:
    if not isinstance(raw, dict):
        return None
    is_draft = _as_bool(raw.get("isDraft"))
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
        "name": _clean_str(
            raw.get("name"),
            DEFAULT_EMPTY_PROJECT_NAME if is_draft else "Proyecto SimAPI",
        ),
        "port": _clean_port(raw.get("port"), fallback_port),
        "serverActive": _as_bool(raw.get("serverActive"), False),
        "isDraft": is_draft,
        "groups": groups,
        "collapsedGroups": collapsed,
        "security": normalize_security(raw.get("security")),
        "entities": entities,
        "memory": memory,
        "endpoints": endpoints,
    }


def normalize_state(raw: Any, defaults: dict) -> dict:
    """Normaliza el estado manteniendo un unico proyecto cargado por sesion.

    Si el documento antiguo traia varios proyectos en ``projects``, el activo
    permanece cargado y el resto pasa a ``recentProjects`` para el desplegable
    "Abrir recientes".
    """
    raw = _as_dict(raw)
    projects_raw = _as_list(raw.get("projects"))
    if not projects_raw:
        projects_raw = _as_list(defaults.get("projects"))
    recent_raw = _as_list(raw.get("recentProjects"))

    normalized_projects: list[dict] = []
    seen_ids: set[str] = set()
    seen_names: set[str] = set()
    base_port = 8080
    for item in projects_raw:
        project = normalize_project(item, base_port)
        if not project:
            continue
        name_key = project["name"].strip().casefold()
        # No se duplican proyectos ni por identificador ni por nombre.
        if project["id"] in seen_ids or name_key in seen_names:
            continue
        seen_ids.add(project["id"])
        seen_names.add(name_key)
        normalized_projects.append(project)
        base_port += 10

    if not normalized_projects:
        loaded = normalize_project(empty_project_payload(), 8080)
    else:
        requested_active = _clean_str(raw.get("activeProjectId"), "")
        loaded = next(
            (p for p in normalized_projects if p["id"] == requested_active),
            normalized_projects[0],
        )

    recent: list[dict] = []
    seen_ids = {loaded["id"]}
    seen_names = {loaded["name"].strip().casefold()}
    recent_fallback = max(
        [int(p["port"]) for p in normalized_projects] + [8080]
    ) + 10

    def accept_recent(project: dict | None) -> None:
        nonlocal recent_fallback
        if not project:
            return
        name_key = project["name"].strip().casefold()
        if project["id"] in seen_ids or name_key in seen_names:
            return
        seen_ids.add(project["id"])
        seen_names.add(name_key)
        recent.append(project)
        recent_fallback += 10

    for project in normalized_projects:
        if project["id"] != loaded["id"]:
            accept_recent(copy.deepcopy(project))
    for item in recent_raw:
        accept_recent(normalize_project(item, recent_fallback))

    endpoint_ids = {ep["id"] for ep in loaded["endpoints"]}
    selected = _clean_str(raw.get("selectedEndpointId"), "")
    if selected not in endpoint_ids:
        selected = loaded["endpoints"][0]["id"] if loaded["endpoints"] else ""

    theme = raw.get("theme") if raw.get("theme") in THEMES else "swiss"
    mode = raw.get("mode") if raw.get("mode") in MODES else "light"
    language = raw.get("language") if raw.get("language") in LANGUAGES else "es"

    return {
        "schema_version": STATE_SCHEMA_VERSION,
        "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "activeProjectId": loaded["id"],
        "selectedEndpointId": selected,
        "theme": theme,
        "mode": mode,
        "language": language,
        "projects": [loaded],
        "recentProjects": recent,
    }


def _migrate_state(raw: Any) -> Any:
    """Migra estados antiguos al modelo de un proyecto cargado por sesion.

    - En 1.0.0 retira los ejemplos integrados y duplicados.
    - Los proyectos migrados arrancan con el servidor inactivo por defecto.
    """
    if not isinstance(raw, dict) or raw.get("schema_version") == STATE_SCHEMA_VERSION:
        return raw
    migrated = copy.deepcopy(raw)

    def is_legacy_example(item: Any) -> bool:
        if not isinstance(item, dict):
            return False
        project_id = str(item.get("id") or "")
        name = str(item.get("name") or "")
        if project_id in LEGACY_EXAMPLE_IDS:
            return True
        if any(project_id.startswith(f"{prefix}-") for prefix in LEGACY_EXAMPLE_IDS):
            return True
        return name in LEGACY_EXAMPLE_NAMES

    legacy = raw.get("schema_version") == "1.0.0"
    for key in ("projects", "recentProjects"):
        items = migrated.get(key)
        if not isinstance(items, list):
            continue
        cleaned = []
        for item in items:
            if not isinstance(item, dict):
                continue
            if legacy and is_legacy_example(item):
                continue
            item["serverActive"] = False
            cleaned.append(item)
        migrated[key] = cleaned
    return migrated


def default_examples_dir() -> Path:
    """Carpeta ``/examples`` del repositorio (o ``SIMAPI_EXAMPLES_DIR``)."""
    override = os.environ.get("SIMAPI_EXAMPLES_DIR")
    if override:
        return Path(override).expanduser()
    package_dir = Path(__file__).resolve().parent
    root_examples = package_dir.parents[1] / "examples"
    if root_examples.is_dir():
        return root_examples
    packaged_examples = package_dir / "examples"
    if packaged_examples.is_dir():
        return packaged_examples
    cwd_examples = Path.cwd() / "examples"
    if cwd_examples.is_dir():
        return cwd_examples
    return root_examples


def load_example_projects(directory: Path | None = None) -> list[dict]:
    """Lee los proyectos de ejemplo de todos los ``.simap``/``.json``."""
    base = Path(directory) if directory else default_examples_dir()
    if not base.is_dir():
        return []
    incoming: list[dict] = []
    paths = sorted(
        path for path in base.iterdir()
        if path.is_file() and path.suffix.lower() in (".simap", ".json")
    )
    for path in paths:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(payload, dict):
            if isinstance(payload.get("projects"), list):
                incoming.extend(item for item in payload["projects"] if isinstance(item, dict))
            elif isinstance(payload.get("project"), dict):
                incoming.append(payload["project"])
            else:
                incoming.append(payload)
        elif isinstance(payload, list):
            incoming.extend(item for item in payload if isinstance(item, dict))
    return incoming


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
        self.examples_dir = default_examples_dir()
        self.last_error: str | None = None
        self._defaults_state = self._load_defaults()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._state, persist_on_load = self._load_state()
        if persist_on_load:
            # Guarda ya el estado inicial (primer arranque con proyecto vacio)
            # y las migraciones para no recrearlo en el siguiente inicio.
            self._persist_locked()

    # -- carga -------------------------------------------------------------
    def _load_defaults(self) -> dict:
        try:
            raw = json.loads(self.defaults_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raw = []
        if isinstance(raw, list):
            raw = {"projects": raw}
        raw.setdefault("theme", "swiss")
        raw.setdefault("mode", "light")
        return normalize_state(raw, {"projects": []})

    def _load_state(self) -> tuple[dict, bool]:
        if self.data_file.exists():
            try:
                raw = json.loads(self.data_file.read_text(encoding="utf-8"))
                migrated = _migrate_state(raw)
                state = normalize_state(migrated, self._defaults_state)
                persist_needed = migrated != raw
                if isinstance(raw, dict) and raw.get("schema_version") != STATE_SCHEMA_VERSION:
                    persist_needed = True
                return state, persist_needed
            except (OSError, json.JSONDecodeError):
                # Conserva el archivo dañado para diagnostico y arranca limpio.
                try:
                    backup = self.data_file.with_suffix(f".corrupt-{int(time.time())}.json")
                    self.data_file.replace(backup)
                except OSError:
                    pass
        return copy.deepcopy(self._defaults_state), True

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

    def import_projects(
        self, incoming: list[dict], activate: bool = True
    ) -> tuple[dict, list[dict], list[dict]]:
        """Importa proyectos evitando duplicados por id o nombre.

        Devuelve ``(estado, agregados, omitidos)``. Solo hay un proyecto
        cargado por sesion: el proyecto actual se guarda en ``recentProjects``
        y el primer proyecto nuevo pasa a ser el cargado. El resto de proyectos
        importados quedan disponibles en "Abrir recientes". Los puertos en
        conflicto se reasignan automaticamente.
        """
        with self._lock:
            current = copy.deepcopy(self._state)
            loaded = current["projects"][0] if current.get("projects") else None
            loaded_real = loaded if loaded and not is_pristine_draft(loaded) else None
            recents = [p for p in current.get("recentProjects") or [] if isinstance(p, dict)]
            existing_pool = ([loaded_real] if loaded_real else []) + recents
            seen_ids: set[str] = set()
            seen_names: set[str] = set()
            used_ports: set[int] = set()
            for project in existing_pool:
                seen_ids.add(project["id"])
                seen_names.add(project["name"].strip().casefold())
                used_ports.add(int(project["port"]))
            fallback_port = max(used_ports) + 10 if used_ports else 8080

            added: list[dict] = []
            skipped: list[dict] = []
            for raw in _as_list(incoming):
                project = normalize_project(raw, fallback_port)
                if not project:
                    continue
                name_key = project["name"].strip().casefold()
                if project["id"] in seen_ids or name_key in seen_names:
                    skipped.append(project)
                    continue
                if project["port"] in used_ports:
                    candidate = max(used_ports) + 10
                    while candidate in used_ports and candidate < 65535:
                        candidate += 1
                    if candidate <= 65535:
                        project["port"] = candidate
                used_ports.add(project["port"])
                seen_ids.add(project["id"])
                seen_names.add(name_key)
                added.append(project)

            if not added:
                return copy.deepcopy(self._state), [], copy.deepcopy(skipped)

            if activate:
                target = added[0]
                candidates: list[dict] = []
                if loaded_real:
                    candidates.append(loaded_real)
                candidates.extend(added[1:])
                candidates.extend(recents)
                target_key = target["name"].strip().casefold()
                kept_ids = {target["id"]}
                kept_names = {target_key}
                new_recent: list[dict] = []
                for project in candidates:
                    key = project["name"].strip().casefold()
                    if project["id"] in kept_ids or key in kept_names:
                        continue
                    kept_ids.add(project["id"])
                    kept_names.add(key)
                    new_recent.append(project)
                current["projects"] = [target]
                current["activeProjectId"] = target["id"]
                first_endpoints = target.get("endpoints") or []
                current["selectedEndpointId"] = (
                    first_endpoints[0]["id"] if first_endpoints else ""
                )
                current["recentProjects"] = new_recent
            else:
                current_recent = list(added) + recents
                kept_ids = {loaded["id"]} if loaded else set()
                kept_names = {loaded["name"].strip().casefold()} if loaded else set()
                new_recent = []
                for project in current_recent:
                    key = project["name"].strip().casefold()
                    if project["id"] in kept_ids or key in kept_names:
                        continue
                    kept_ids.add(project["id"])
                    kept_names.add(key)
                    new_recent.append(project)
                current["recentProjects"] = new_recent

            self._state = normalize_state(current, self._defaults_state)
            self._persist_locked()
            return copy.deepcopy(self._state), copy.deepcopy(added), copy.deepcopy(skipped)

    def load_examples(
        self, directory: Path | None = None, activate: bool = True
    ) -> tuple[dict, list[dict], list[dict]]:
        incoming = load_example_projects(directory or self.examples_dir)
        return self.import_projects(incoming, activate=activate)

    def recent_projects(self) -> list[dict]:
        with self._lock:
            return copy.deepcopy(self._state.get("recentProjects") or [])

    def open_recent(self, project_id: str) -> dict:
        """Carga un proyecto de la lista de recientes y guarda el actual."""
        with self._lock:
            recents = list(self._state.get("recentProjects") or [])
            index = next(
                (i for i, project in enumerate(recents) if project["id"] == project_id),
                None,
            )
            if index is None:
                return copy.deepcopy(self._state)
            target = copy.deepcopy(recents[index])
            target["serverActive"] = False
            remaining = [
                copy.deepcopy(project)
                for i, project in enumerate(recents)
                if i != index
            ]
            loaded = self._state["projects"][0] if self._state.get("projects") else None
            candidates: list[dict] = []
            if loaded and not is_pristine_draft(loaded):
                shelved = copy.deepcopy(loaded)
                shelved["serverActive"] = False
                candidates.append(shelved)
            candidates.extend(remaining)
            kept_ids = {target["id"]}
            kept_names = {target["name"].strip().casefold()}
            new_recent: list[dict] = []
            for project in candidates:
                key = project["name"].strip().casefold()
                if project["id"] in kept_ids or key in kept_names:
                    continue
                kept_ids.add(project["id"])
                kept_names.add(key)
                new_recent.append(project)
            self._state["projects"] = [target]
            self._state["activeProjectId"] = target["id"]
            self._state["recentProjects"] = new_recent
            first_endpoints = target.get("endpoints") or []
            self._state["selectedEndpointId"] = (
                first_endpoints[0]["id"] if first_endpoints else ""
            )
            self._state = normalize_state(self._state, self._defaults_state)
            self._persist_locked()
            return copy.deepcopy(self._state)

    # Alias descriptivo para consumidores externos.
    open_project = open_recent

    def delete_project(self, project_id: str) -> dict:
        """Elimina el proyecto cargado y abre el siguiente reciente si existe."""
        with self._lock:
            loaded = self._state["projects"][0] if self._state.get("projects") else None
            recents = list(self._state.get("recentProjects") or [])
            if loaded is None or loaded["id"] != project_id:
                self._state["recentProjects"] = [
                    p for p in recents if p["id"] != project_id
                ]
                self._state = normalize_state(self._state, self._defaults_state)
                self._persist_locked()
                return copy.deepcopy(self._state)
            if recents:
                next_project = recents.pop(0)
                self._state["projects"] = [next_project]
                self._state["activeProjectId"] = next_project["id"]
                self._state["recentProjects"] = recents
                first_endpoints = next_project.get("endpoints") or []
                self._state["selectedEndpointId"] = (
                    first_endpoints[0]["id"] if first_endpoints else ""
                )
            else:
                draft = normalize_project(
                    empty_project_payload(port=int(loaded.get("port") or 8080)), 8080
                )
                self._state["projects"] = [draft]
                self._state["activeProjectId"] = draft["id"]
                self._state["recentProjects"] = []
                self._state["selectedEndpointId"] = ""
            self._state = normalize_state(self._state, self._defaults_state)
            self._persist_locked()
            return copy.deepcopy(self._state)

    def set_active(self, project_id: str, endpoint_id: str | None = None) -> dict:
        with self._lock:
            loaded = self._state["projects"][0] if self._state.get("projects") else None
            if loaded is not None and loaded["id"] == project_id:
                self._state["activeProjectId"] = project_id
                if endpoint_id:
                    self._state["selectedEndpointId"] = endpoint_id
                else:
                    self._state["selectedEndpointId"] = (
                        loaded["endpoints"][0]["id"] if loaded["endpoints"] else ""
                    )
                self._persist_locked()
                return copy.deepcopy(self._state)
            if any(p["id"] == project_id for p in self._state.get("recentProjects") or []):
                self.open_recent(project_id)
                if endpoint_id:
                    loaded = self._state["projects"][0]
                    if any(ep["id"] == endpoint_id for ep in loaded["endpoints"]):
                        self._state["selectedEndpointId"] = endpoint_id
                        self._persist_locked()
                return copy.deepcopy(self._state)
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
