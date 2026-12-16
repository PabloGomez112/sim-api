"""Pruebas de la exportacion legible del proyecto activo."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from simapi.cli import main as cli_main
from simapi.cli import parse_args
from simapi.export import (
    EXPORT_FORMAT,
    build_document,
    document_to_json,
    document_to_markdown,
    format_for_path,
    write_document,
)


def demo_project() -> dict:
    return {
        "id": "proj-demo",
        "name": "Demo API",
        "port": 8123,
        "serverActive": True,
        "groups": ["Catalogo", "Saludos"],
        "security": {
            "bearerToken": "token-demo",
            "globalTokenEnforce": True,
            "cookieName": "rol_demo",
            "guestBehavior": "masked",
        },
        "entities": [
            {
                "id": "ent-item",
                "name": "Item",
                "fields": [
                    {"name": "id", "type": "Int"},
                    {"name": "nombre", "type": "String"},
                ],
            }
        ],
        "memory": {
            "ent-item": [
                {"id": 1, "nombre": "Uno"},
                {"id": 2, "nombre": "Dos"},
            ]
        },
        "endpoints": [
            {
                "id": "ep-items",
                "parentId": None,
                "group": "Catalogo",
                "path": "/items",
                "description": "Lista de items",
                "entityId": "ent-item",
                "requireToken": False,
                "checkCookieRole": True,
                "methods": {
                    "GET": {"enabled": True, "status": 200, "source": "memory", "body": "[]"},
                    "POST": {"enabled": True, "status": 201, "source": "hardcoded",
                             "body": '{"ok": true}'},
                    "DELETE": {"enabled": False, "status": 204, "source": "hardcoded",
                               "body": "{}"},
                },
            },
            {
                "id": "ep-hola",
                "parentId": None,
                "group": "Saludos",
                "path": "/hola",
                "description": "",
                "entityId": "",
                "requireToken": True,
                "checkCookieRole": False,
                "methods": {
                    "GET": {"enabled": True, "status": 200, "source": "hardcoded",
                            "body": "hola mundo"},
                    "PUT": {"enabled": False, "status": 200, "source": "hardcoded",
                            "body": "{}"},
                },
            },
        ],
    }


class ExportDocumentTests(unittest.TestCase):
    def test_document_contains_only_the_given_project(self) -> None:
        document = build_document(
            demo_project(),
            host="127.0.0.1",
            language="es",
            app_version="2.0.0",
            generated_at="2026-01-02T03:04:05",
        )
        self.assertEqual(document["format"], EXPORT_FORMAT)
        self.assertIn("project", document)
        self.assertNotIn("projects", document)
        project = document["project"]
        self.assertEqual(project["id"], "proj-demo")
        self.assertEqual(project["base_url"], "http://127.0.0.1:8123")
        self.assertEqual(project["summary"], {
            "groups": 2,
            "endpoints": 2,
            "methods": 3,
            "entities": 1,
            "records": 2,
        })

        group_names = [group["name"] for group in project["groups"]]
        self.assertEqual(group_names, ["Catalogo", "Saludos"])

        items = project["groups"][0]["endpoints"][0]
        self.assertEqual(items["url"], "http://127.0.0.1:8123/items")
        self.assertEqual(items["entity"], "Item")
        self.assertEqual([m["method"] for m in items["methods"]], ["GET", "POST"])
        get_method, post_method = items["methods"]
        self.assertEqual(get_method["response_source"], "memory")
        self.assertEqual(get_method["response_entity"], "Item")
        self.assertNotIn("response", get_method)
        self.assertEqual(post_method["response_source"], "fixed")
        self.assertEqual(post_method["response"], {"ok": True})
        self.assertEqual(project["security"]["bearer_token"], "token-demo")
        self.assertEqual(project["memory"][0]["count"], 2)

        hola = project["groups"][1]["endpoints"][0]
        self.assertEqual(hola["methods"][0]["response_format"], "text")
        self.assertEqual(hola["methods"][0]["response"], "hola mundo")
        self.assertTrue(hola["requires_token"])

        serialized = document_to_json(document)
        self.assertNotIn("proj-otro", serialized)
        self.assertEqual(json.loads(serialized)["project"]["name"], "Demo API")

    def test_markdown_is_human_readable_and_localized(self) -> None:
        document = build_document(
            demo_project(),
            language="es",
            generated_at="2026-01-02T03:04:05",
        )
        text = document_to_markdown(document)
        for expected in (
            "# Demo API — Documento SimAPI",
            "http://127.0.0.1:8123/items",
            "#### `/items`",
            "| GET | 200 | memoria |",
            "### Item",
            "2 registro(s)",
            '"nombre": "Dos"',
        ):
            self.assertIn(expected, text)

        document["language"] = "en"
        english = document_to_markdown(document)
        self.assertIn("# Demo API — SimAPI document", english)
        self.assertIn("## Routes and endpoints", english)

    def test_write_document_picks_format_by_extension(self) -> None:
        document = build_document(demo_project(), language="es")
        with tempfile.TemporaryDirectory() as tmp:
            json_path = Path(tmp) / "proyecto.json"
            md_path = Path(tmp) / "proyecto.md"
            write_document(document, json_path)
            write_document(document, md_path)
            self.assertEqual(json.loads(json_path.read_text(encoding="utf-8"))["format"], EXPORT_FORMAT)
            self.assertTrue(md_path.read_text(encoding="utf-8").startswith("# Demo API"))
            self.assertEqual(format_for_path("x.markdown"), "markdown")
            self.assertEqual(format_for_path("x.txt"), "json")


class CliExportTests(unittest.TestCase):
    def test_parse_args_accepts_export_path(self) -> None:
        args = parse_args(["--export", "salida.md"])
        self.assertEqual(args.export, "salida.md")

    def test_cli_export_targets_only_active_project_without_gui(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "data"
            output = Path(tmp) / "doc.json"
            code = cli_main([
                "--data-dir", str(data_dir),
                "--export", str(output),
                "--host", "127.0.0.1",
            ])
            self.assertEqual(code, 0)
            document = json.loads(output.read_text(encoding="utf-8"))
            self.assertIn("project", document)
            self.assertNotIn("projects", document)
            self.assertEqual(document["project"]["id"], "proj-empty")
            self.assertEqual(document["project"]["name"], "Proyecto vacío")
            self.assertEqual(document["project"]["summary"]["endpoints"], 0)
            raw = output.read_text(encoding="utf-8")
            self.assertNotIn("Portal Clientes", raw)
            self.assertNotIn("Proyecto E-Commerce", raw)


if __name__ == "__main__":
    unittest.main()
