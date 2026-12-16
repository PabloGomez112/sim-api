"""Pruebas del estado inicial, ejemplos, recientes e importacion sin duplicados."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from simapi.store import Store, default_examples_dir, load_example_projects


class StoreProjectsTest(unittest.TestCase):
    def test_first_run_creates_single_empty_draft_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "data"
            store = Store(data_dir)
            state = store.snapshot()
            self.assertEqual(state["schema_version"], "1.2.0")
            self.assertEqual(len(state["projects"]), 1)
            self.assertEqual(state["recentProjects"], [])
            project = state["projects"][0]
            self.assertEqual(project["name"], "Proyecto vacío")
            self.assertTrue(project["isDraft"])
            self.assertFalse(project["serverActive"])
            self.assertEqual(project["endpoints"], [])
            self.assertEqual(project["entities"], [])
            self.assertEqual(project["memory"], {})
            self.assertEqual(state["selectedEndpointId"], "")
            self.assertTrue((data_dir / "state.json").exists())
            self.assertNotIn("proj-ecommerce", (data_dir / "state.json").read_text(encoding="utf-8"))

    def test_active_project_is_preserved_on_reopen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "data"
            store = Store(data_dir)
            state = store.snapshot()
            draft = state["projects"][0]
            draft["isDraft"] = False
            draft["name"] = "Mi API"
            custom = {
                "id": "proj-miapi",
                "name": "Mi API",
                "port": 8090,
                "serverActive": False,
                "groups": ["General"],
                "entities": [],
                "memory": {},
                "endpoints": [],
            }
            state["projects"] = [custom]
            state["activeProjectId"] = "proj-miapi"
            store.replace(state)

            reopened = Store(data_dir)
            snapshot = reopened.snapshot()
            self.assertEqual(snapshot["activeProjectId"], "proj-miapi")
            self.assertEqual([p["name"] for p in snapshot["projects"]], ["Mi API"])
            self.assertFalse(snapshot["projects"][0]["serverActive"])

    def test_only_one_loaded_project_and_open_recent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "data")
            state = store.snapshot()
            state["projects"] = [
                {"id": "p-a", "name": "Proyecto A", "port": 8080,
                 "groups": ["General"], "endpoints": [], "entities": [], "memory": {}},
                {"id": "p-b", "name": "Proyecto B", "port": 8090,
                 "groups": ["General"], "endpoints": [], "entities": [], "memory": {}},
            ]
            state["activeProjectId"] = "p-b"
            state["selectedEndpointId"] = ""
            state = store.replace(state)
            self.assertEqual([p["id"] for p in state["projects"]], ["p-b"])
            self.assertEqual([p["id"] for p in state["recentProjects"]], ["p-a"])

            state = store.open_recent("p-a")
            self.assertEqual([p["id"] for p in state["projects"]], ["p-a"])
            self.assertEqual(state["activeProjectId"], "p-a")
            self.assertEqual([p["id"] for p in state["recentProjects"]], ["p-b"])

            state = store.open_recent("p-b")
            self.assertEqual([p["id"] for p in state["projects"]], ["p-b"])
            self.assertEqual([p["id"] for p in state["recentProjects"]], ["p-a"])

    def test_import_projects_skips_duplicates_by_id_or_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "data")
            incoming = [
                {
                    "id": "proj-a",
                    "name": "Proyecto A",
                    "port": 8080,
                    "groups": ["General"],
                    "endpoints": [],
                    "entities": [],
                    "memory": {},
                },
                {
                    "id": "proj-a-2",
                    "name": "Proyecto A",
                    "port": 8081,
                    "groups": ["General"],
                    "endpoints": [],
                    "entities": [],
                    "memory": {},
                },
                {
                    "id": "proj-b",
                    "name": "Proyecto B",
                    "port": 8090,
                    "groups": ["General"],
                    "endpoints": [],
                    "entities": [],
                    "memory": {},
                },
            ]
            state, added, skipped = store.import_projects(incoming)
            self.assertEqual([p["name"] for p in added], ["Proyecto A", "Proyecto B"])
            self.assertEqual(len(skipped), 1)
            # Solo se carga un proyecto; el resto queda en recientes.
            self.assertEqual([p["name"] for p in state["projects"]], ["Proyecto A"])
            self.assertEqual([p["name"] for p in state["recentProjects"]], ["Proyecto B"])
            self.assertEqual(state["activeProjectId"], "proj-a")
            self.assertFalse(any(p["serverActive"] for p in added))

            state2, added2, skipped2 = store.import_projects(incoming)
            self.assertEqual(added2, [])
            self.assertEqual(len(skipped2), 3)
            self.assertEqual(len(state2["projects"]), 1)
            self.assertEqual(len(state2["recentProjects"]), 1)

    def test_import_projects_reassigns_conflicting_ports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "data")
            first = {"id": "p1", "name": "Uno", "port": 8080, "groups": ["General"],
                     "endpoints": [], "entities": [], "memory": {}}
            second = {"id": "p2", "name": "Dos", "port": 8080, "groups": ["General"],
                      "endpoints": [], "entities": [], "memory": {}}
            store.import_projects([first])
            state, added, _skipped = store.import_projects([second])
            self.assertEqual(len(added), 1)
            all_projects = state["projects"] + state["recentProjects"]
            ports = [p["port"] for p in all_projects]
            self.assertEqual(len(ports), len(set(ports)))
            self.assertNotEqual(state["projects"][0]["port"], 8080)

    def test_examples_folder_loads_without_duplicates(self) -> None:
        examples_dir = default_examples_dir()
        self.assertTrue(examples_dir.is_dir(), examples_dir)
        self.assertGreaterEqual(len(load_example_projects(examples_dir)), 2)
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "data")
            state, added, skipped = store.load_examples()
            self.assertGreaterEqual(len(added), 2)
            all_projects = state["projects"] + state["recentProjects"]
            names = [p["name"] for p in all_projects]
            self.assertIn("Proyecto E-Commerce", names)
            self.assertIn("Portal Clientes", names)
            self.assertNotIn("Proyecto vacío", names)
            self.assertEqual(len(state["projects"]), 1)
            self.assertEqual(len(names), len(set(names)))
            self.assertFalse(any(p["isDraft"] for p in all_projects))
            self.assertFalse(any(p["serverActive"] for p in all_projects))

            state2, added2, skipped2 = store.load_examples()
            self.assertEqual(added2, [])
            self.assertGreaterEqual(len(skipped2), len(added))
            total = state2["projects"] + state2["recentProjects"]
            self.assertEqual(len(total), len(names))

    def test_v110_state_migrates_to_one_loaded_inactive_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "data"
            data_dir.mkdir()
            old = {
                "schema_version": "1.1.0",
                "activeProjectId": "p-b",
                "projects": [
                    {"id": "p-a", "name": "Proyecto A", "port": 8080,
                     "serverActive": True, "groups": ["General"],
                     "endpoints": [], "entities": [], "memory": {}},
                    {"id": "p-b", "name": "Proyecto B", "port": 8090,
                     "serverActive": True, "groups": ["General"],
                     "endpoints": [], "entities": [], "memory": {}},
                ],
            }
            (data_dir / "state.json").write_text(json.dumps(old), encoding="utf-8")
            store = Store(data_dir)
            state = store.snapshot()
            self.assertEqual(state["schema_version"], "1.2.0")
            self.assertEqual([p["id"] for p in state["projects"]], ["p-b"])
            self.assertEqual([p["id"] for p in state["recentProjects"]], ["p-a"])
            self.assertFalse(state["projects"][0]["serverActive"])
            self.assertFalse(state["recentProjects"][0]["serverActive"])
            saved = json.loads((data_dir / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["schema_version"], "1.2.0")

    def test_legacy_state_drops_sample_projects_and_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "data"
            data_dir.mkdir()
            legacy = {
                "schema_version": "1.0.0",
                "activeProjectId": "proj-mine",
                "projects": [
                    {"id": "proj-ecommerce", "name": "Proyecto E-Commerce", "port": 8080,
                     "groups": ["General"], "endpoints": [], "entities": [], "memory": {}},
                    {"id": "proj-portal-4", "name": "Portal Clientes", "port": 8090,
                     "groups": ["General"], "endpoints": [], "entities": [], "memory": {}},
                    {"id": "proj-mine", "name": "Mi Proyecto", "port": 8100,
                     "groups": ["General"], "endpoints": [], "entities": [], "memory": {}},
                    {"id": "proj-mine-2", "name": "Mi Proyecto", "port": 8100,
                     "groups": ["General"], "endpoints": [], "entities": [], "memory": {}},
                ],
            }
            (data_dir / "state.json").write_text(json.dumps(legacy), encoding="utf-8")
            store = Store(data_dir)
            state = store.snapshot()
            self.assertEqual([p["name"] for p in state["projects"]], ["Mi Proyecto"])
            self.assertEqual(state["recentProjects"], [])
            self.assertEqual(state["activeProjectId"], "proj-mine")


if __name__ == "__main__":
    unittest.main()
