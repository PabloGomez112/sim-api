"""Exportacion legible del proyecto activo de SimAPI.

El documento generado contiene **solo el proyecto indicado**: sus rutas,
metodos, codigos de estado, seguridad, entidades y memoria. Esta pensado para
leerse a simple vista y para intercambiarse con otras herramientas.

Se puede serializar como JSON (estructura estable) o como Markdown (lectura
humana). El formato se elige por la extension del archivo: ``.md``/``.markdown``
genera Markdown y cualquier otra extension genera JSON.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

EXPORT_FORMAT = "simapi.project.document"
EXPORT_VERSION = "1.0"
DEFAULT_APP_VERSION = "2.0.0"
HTTP_METHODS = ("GET", "POST", "PUT", "DELETE")
MARKDOWN_SUFFIXES = (".md", ".markdown")


# ---------------------------------------------------------------------------
# Construccion del documento
# ---------------------------------------------------------------------------
def _parse_body(body: Any) -> tuple[Any, str]:
    """Convierte el cuerpo configurado en JSON legible cuando sea posible."""
    if not isinstance(body, str):
        return body, "json"
    text = body.strip()
    if not text:
        return None, "empty"
    try:
        return json.loads(text), "json"
    except (TypeError, ValueError):
        return text, "text"


def _entity_index(project: dict) -> dict[str, dict]:
    return {str(entity.get("id", "")): entity for entity in project.get("entities", [])}


def _build_method(method: str, config: dict, entity: dict | None) -> dict:
    source = config.get("source") or "hardcoded"
    entity_id = str((entity or {}).get("id", ""))
    use_memory = source == "memory" and bool(entity_id)
    item: dict[str, Any] = {
        "method": method,
        "status": int(config.get("status") or 200),
        "response_source": "memory" if use_memory else "fixed",
    }
    if use_memory:
        item["response_entity"] = (entity or {}).get("name") or entity_id
    else:
        value, body_format = _parse_body(config.get("body", "{}"))
        item["response_format"] = body_format
        item["response"] = value
    return item


def _build_endpoint(endpoint: dict, entities: dict[str, dict], base_url: str) -> dict:
    entity = entities.get(str(endpoint.get("entityId", "")))
    methods = []
    for verb in HTTP_METHODS:
        config = (endpoint.get("methods") or {}).get(verb)
        if not isinstance(config, dict) or not config.get("enabled"):
            continue
        methods.append(_build_method(verb, config, entity))
    path = str(endpoint.get("path", "/"))
    return {
        "id": endpoint.get("id", ""),
        "path": path,
        "url": f"{base_url}{path}",
        "description": endpoint.get("description", ""),
        "group": endpoint.get("group", ""),
        "parent_id": endpoint.get("parentId"),
        "entity": (entity or {}).get("name"),
        "entity_id": (entity or {}).get("id", ""),
        "requires_token": bool(endpoint.get("requireToken")),
        "cookie_role_required": bool(endpoint.get("checkCookieRole")),
        "methods": methods,
    }


def _build_groups(project: dict, endpoints: list[dict]) -> list[dict]:
    by_group: dict[str, list[dict]] = {}
    for endpoint in endpoints:
        by_group.setdefault(endpoint.get("group", ""), []).append(endpoint)

    groups = []
    seen: set[str] = set()
    for name in project.get("groups", []):
        name = str(name)
        seen.add(name)
        groups.append({"name": name, "endpoints": by_group.get(name, [])})
    # Incluye agrupadores que existan solo en las rutas, sin perder informacion.
    for name, items in by_group.items():
        if name not in seen:
            groups.append({"name": name, "endpoints": items})
    return groups


def _build_memory(project: dict) -> list[dict]:
    memory = project.get("memory") or {}
    result = []
    for entity in project.get("entities", []):
        entity_id = str(entity.get("id", ""))
        records = memory.get(entity_id) or []
        result.append({
            "entity": entity.get("name", entity_id),
            "entity_id": entity_id,
            "count": len(records),
            "records": records,
        })
    return result


def build_project_document(project: dict, *, host: str = "127.0.0.1") -> dict:
    """Documento legible de un unico proyecto (nunca del resto del espacio)."""
    port = int(project.get("port") or 8080)
    base_url = f"http://{host}:{port}"
    entities = _entity_index(project)
    endpoints = [
        _build_endpoint(endpoint, entities, base_url)
        for endpoint in project.get("endpoints", [])
    ]
    groups = _build_groups(project, endpoints)
    memory = _build_memory(project)
    method_count = sum(len(endpoint["methods"]) for endpoint in endpoints)
    record_count = sum(item["count"] for item in memory)

    return {
        "id": project.get("id", ""),
        "name": project.get("name", ""),
        "port": port,
        "base_url": base_url,
        "server_active": bool(project.get("serverActive")),
        "summary": {
            "groups": len(groups),
            "endpoints": len(endpoints),
            "methods": method_count,
            "entities": len(entities),
            "records": record_count,
        },
        "security": {
            "bearer_token": (project.get("security") or {}).get("bearerToken", ""),
            "token_required_globally": bool(
                (project.get("security") or {}).get("globalTokenEnforce")
            ),
            "cookie_name": (project.get("security") or {}).get("cookieName", ""),
            "guest_behavior": (project.get("security") or {}).get("guestBehavior", ""),
        },
        "groups": groups,
        "entities": [
            {
                "id": entity.get("id", ""),
                "name": entity.get("name", ""),
                "fields": entity.get("fields", []),
            }
            for entity in project.get("entities", [])
        ],
        "memory": memory,
    }


def build_document(
    project: dict,
    *,
    host: str = "127.0.0.1",
    language: str = "es",
    app_version: str = DEFAULT_APP_VERSION,
    generated_at: str | None = None,
) -> dict:
    """Envoltorio con metadatos del formato y el proyecto activo."""
    return {
        "format": EXPORT_FORMAT,
        "format_version": EXPORT_VERSION,
        "generated_at": generated_at or time.strftime("%Y-%m-%dT%H:%M:%S"),
        "generator": {"name": "SimAPI", "version": app_version},
        "language": language if language in ("es", "en") else "es",
        "project": build_project_document(project, host=host),
    }


# ---------------------------------------------------------------------------
# Serializacion
# ---------------------------------------------------------------------------
def document_to_json(document: dict) -> str:
    return json.dumps(document, ensure_ascii=False, indent=2) + "\n"


def format_for_path(path: str | Path) -> str:
    return "markdown" if Path(path).suffix.lower() in MARKDOWN_SUFFIXES else "json"


def write_document(document: dict, path: str | Path, fmt: str | None = None) -> Path:
    target = Path(path).expanduser()
    fmt = fmt or format_for_path(target)
    text = document_to_markdown(document) if fmt == "markdown" else document_to_json(document)
    target.write_text(text, encoding="utf-8")
    return target


# ---------------------------------------------------------------------------
# Markdown
# ---------------------------------------------------------------------------
_LABELS: dict[str, dict[str, str]] = {
    "es": {
        "title_suffix": "Documento SimAPI",
        "metadata": "Ficha del proyecto",
        "field": "Campo",
        "value": "Valor",
        "name": "Nombre",
        "id": "Identificador",
        "port": "Puerto",
        "base_url": "URL base",
        "server": "Servidor",
        "running": "activo",
        "stopped": "detenido",
        "summary": "Resumen",
        "groups": "Agrupadores",
        "endpoints": "Rutas",
        "methods": "Metodos habilitados",
        "entities": "Entidades",
        "records": "Registros en memoria",
        "security": "Seguridad",
        "bearer_token": "Token Bearer",
        "global_token": "Exigir token globalmente",
        "cookie_name": "Cookie de rol",
        "guest_behavior": "Comportamiento del rol invitado",
        "yes": "si",
        "no": "no",
        "routes": "Rutas y endpoints",
        "method": "Metodo",
        "route": "Ruta",
        "status": "Estado",
        "source": "Origen",
        "token": "Token",
        "cookie": "Rol por cookie",
        "memory_source": "memoria",
        "fixed_source": "fija",
        "response": "Respuesta",
        "memory_response": "registros de la entidad {entity} (memoria en vivo).",
        "description": "Descripcion",
        "entity": "Entidad",
        "url": "URL",
        "no_description": "(sin descripcion)",
        "no_methods": "(sin metodos habilitados)",
        "fields": "Campos",
        "type": "Tipo",
        "memory_section": "Memoria en vivo",
        "record_count": "{n} registro(s)",
        "empty": "(vacio)",
    },
    "en": {
        "title_suffix": "SimAPI document",
        "metadata": "Project details",
        "field": "Field",
        "value": "Value",
        "name": "Name",
        "id": "Identifier",
        "port": "Port",
        "base_url": "Base URL",
        "server": "Server",
        "running": "running",
        "stopped": "stopped",
        "summary": "Summary",
        "groups": "Groups",
        "endpoints": "Routes",
        "methods": "Enabled methods",
        "entities": "Entities",
        "records": "Records in memory",
        "security": "Security",
        "bearer_token": "Bearer token",
        "global_token": "Require token globally",
        "cookie_name": "Role cookie",
        "guest_behavior": "Guest role behavior",
        "yes": "yes",
        "no": "no",
        "routes": "Routes and endpoints",
        "method": "Method",
        "route": "Route",
        "status": "Status",
        "source": "Source",
        "token": "Token",
        "cookie": "Role cookie",
        "memory_source": "memory",
        "fixed_source": "fixed",
        "response": "Response",
        "memory_response": "records from entity {entity} (live memory).",
        "description": "Description",
        "entity": "Entity",
        "url": "URL",
        "no_description": "(no description)",
        "no_methods": "(no enabled methods)",
        "fields": "Fields",
        "type": "Type",
        "memory_section": "Live memory",
        "record_count": "{n} record(s)",
        "empty": "(empty)",
    },
}


def _cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _table(headers: list[str], rows: list[list[Any]]) -> list[str]:
    lines = [
        "| " + " | ".join(headers) + " |",
        "|" + "|".join("---" for _ in headers) + "|",
    ]
    for row in rows:
        lines.append("| " + " | ".join(_cell(value) for value in row) + " |")
    return lines


def _fence(value: Any, body_format: str, empty_label: str) -> list[str]:
    if body_format == "empty":
        return [f"_{empty_label}_"]
    if body_format == "json":
        text = json.dumps(value, ensure_ascii=False, indent=2)
        return ["```json", text, "```"]
    return ["```text", str(value), "```"]


def document_to_markdown(document: dict, language: str | None = None) -> str:
    lang = language or document.get("language") or "es"
    labels = _LABELS.get(lang, _LABELS["es"])
    project = document.get("project") or {}
    summary = project.get("summary") or {}
    security = project.get("security") or {}
    generator = document.get("generator") or {}

    lines: list[str] = []
    lines.append(f"# {project.get('name', '')} — {labels['title_suffix']}")
    lines.append("")
    lines.append(f"> {generator.get('name', 'SimAPI')} {generator.get('version', '')} · "
                 f"{document.get('generated_at', '')}")
    lines.append("")

    lines.append(f"## {labels['metadata']}")
    lines.append("")
    lines.extend(_table(
        [labels["field"], labels["value"]],
        [
            [labels["name"], project.get("name", "")],
            [labels["id"], project.get("id", "")],
            [labels["port"], project.get("port", "")],
            [labels["base_url"], project.get("base_url", "")],
            [labels["server"], labels["running"] if project.get("server_active") else labels["stopped"]],
        ],
    ))
    lines.append("")

    lines.append(f"## {labels['summary']}")
    lines.append("")
    lines.extend(_table(
        [labels["field"], labels["value"]],
        [
            [labels["groups"], summary.get("groups", 0)],
            [labels["endpoints"], summary.get("endpoints", 0)],
            [labels["methods"], summary.get("methods", 0)],
            [labels["entities"], summary.get("entities", 0)],
            [labels["records"], summary.get("records", 0)],
        ],
    ))
    lines.append("")

    lines.append(f"## {labels['security']}")
    lines.append("")
    lines.extend(_table(
        [labels["field"], labels["value"]],
        [
            [labels["bearer_token"], security.get("bearer_token", "")],
            [labels["global_token"], labels["yes"] if security.get("token_required_globally") else labels["no"]],
            [labels["cookie_name"], security.get("cookie_name", "")],
            [labels["guest_behavior"], security.get("guest_behavior", "")],
        ],
    ))
    lines.append("")

    lines.append(f"## {labels['routes']}")
    lines.append("")
    for group in project.get("groups", []):
        lines.append(f"### {group.get('name', '')}")
        lines.append("")
        endpoints = group.get("endpoints") or []
        if not endpoints:
            lines.append(f"_{labels['empty']}_")
            lines.append("")
            continue
        for endpoint in endpoints:
            lines.append(f"#### `{endpoint.get('path', '')}`")
            lines.append("")
            description = endpoint.get("description") or labels["no_description"]
            lines.append(description)
            lines.append("")
            details = [f"- {labels['url']}: `{endpoint.get('url', '')}`"]
            if endpoint.get("entity"):
                details.append(f"- {labels['entity']}: {endpoint['entity']}")
            details.append(
                f"- {labels['token']}: {labels['yes'] if endpoint.get('requires_token') else labels['no']}"
            )
            details.append(
                f"- {labels['cookie']}: "
                f"{labels['yes'] if endpoint.get('cookie_role_required') else labels['no']}"
            )
            lines.extend(details)
            lines.append("")
            methods = endpoint.get("methods") or []
            if methods:
                lines.extend(_table(
                    [labels["method"], labels["status"], labels["source"], labels["token"], labels["cookie"]],
                    [
                        [
                            method.get("method", ""),
                            method.get("status", ""),
                            labels["memory_source"] if method.get("response_source") == "memory"
                            else labels["fixed_source"],
                            labels["yes"] if endpoint.get("requires_token") else labels["no"],
                            labels["yes"] if endpoint.get("cookie_role_required") else labels["no"],
                        ]
                        for method in methods
                    ],
                ))
                lines.append("")
                for method in methods:
                    if method.get("response_source") == "memory":
                        lines.append(
                            f"**{labels['response']} {method.get('method', '')} "
                            f"`{endpoint.get('path', '')}` ({method.get('status', '')}, "
                            f"{labels['memory_source']}):** "
                            + labels["memory_response"].format(entity=method.get("response_entity", ""))
                        )
                    else:
                        lines.append(
                            f"**{labels['response']} {method.get('method', '')} "
                            f"`{endpoint.get('path', '')}` ({method.get('status', '')}, "
                            f"{labels['fixed_source']}):**"
                        )
                        lines.extend(_fence(
                            method.get("response"),
                            method.get("response_format", "json"),
                            labels["empty"],
                        ))
                    lines.append("")
            else:
                lines.append(f"_{labels['no_methods']}_")
                lines.append("")

    lines.append(f"## {labels['entities']}")
    lines.append("")
    entities = project.get("entities") or []
    if not entities:
        lines.append(f"_{labels['empty']}_")
        lines.append("")
    for entity in entities:
        lines.append(f"### {entity.get('name', '')}")
        lines.append("")
        fields = entity.get("fields") or []
        if fields:
            lines.extend(_table(
                [labels["field"], labels["type"]],
                [[field.get("name", ""), field.get("type", "")] for field in fields],
            ))
        else:
            lines.append(f"_{labels['empty']}_")
        lines.append("")

    lines.append(f"## {labels['memory_section']}")
    lines.append("")
    memory = project.get("memory") or []
    if not memory:
        lines.append(f"_{labels['empty']}_")
        lines.append("")
    for item in memory:
        lines.append(f"### {item.get('entity', '')} — "
                     f"{labels['record_count'].format(n=item.get('count', 0))}")
        lines.append("")
        records = item.get("records") or []
        if records:
            lines.extend(["```json", json.dumps(records, ensure_ascii=False, indent=2), "```"])
        else:
            lines.append(f"_{labels['empty']}_")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"
