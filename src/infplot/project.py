from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

PROJECT_FILE = "infplot.project.json"
STATE_DIR = ".infplot"
STRUCTURES_DIR = "structures"
DATA_DIR = "plotdata"
HEAD_FILE = "HEAD"
LOG_FILE = "history.jsonl"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _stable_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def _commit_id(payload: Mapping[str, Any]) -> str:
    digest = hashlib.sha1(_stable_json(payload).encode("utf-8")).hexdigest()
    return digest[:12]


def init_project(path: str | Path, *, name: str = "infplot-project") -> "PlotProject":
    root = Path(path).resolve()
    root.mkdir(parents=True, exist_ok=True)

    project_file = root / PROJECT_FILE
    if project_file.exists():
        return PlotProject.open(root)

    (root / STATE_DIR / STRUCTURES_DIR).mkdir(parents=True, exist_ok=True)
    (root / STATE_DIR / DATA_DIR).mkdir(parents=True, exist_ok=True)

    metadata = {
        "name": name,
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
        "head": None,
    }
    project_file.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (root / STATE_DIR / HEAD_FILE).write_text("", encoding="utf-8")
    (root / STATE_DIR / LOG_FILE).write_text("", encoding="utf-8")
    return PlotProject.open(root)


@dataclass
class PlotProject:
    root: Path
    metadata: dict[str, Any]

    @classmethod
    def open(cls, path: str | Path) -> "PlotProject":
        root = Path(path).resolve()
        project_file = root / PROJECT_FILE
        if not project_file.exists():
            raise FileNotFoundError(
                f"No {PROJECT_FILE} found in {root}. Create one with init_project()."
            )

        metadata = json.loads(project_file.read_text(encoding="utf-8"))
        return cls(root=root, metadata=metadata)

    @property
    def project_file(self) -> Path:
        return self.root / PROJECT_FILE

    @property
    def state_dir(self) -> Path:
        return self.root / STATE_DIR

    @property
    def structures_dir(self) -> Path:
        return self.state_dir / STRUCTURES_DIR

    @property
    def data_dir(self) -> Path:
        return self.state_dir / DATA_DIR

    @property
    def head_file(self) -> Path:
        return self.state_dir / HEAD_FILE

    @property
    def history_file(self) -> Path:
        return self.state_dir / LOG_FILE

    def _save_metadata(self) -> None:
        self.metadata["updated_at"] = _now_iso()
        self.project_file.write_text(json.dumps(self.metadata, indent=2), encoding="utf-8")

    def commit_structure(self, structure: Mapping[str, Any], *, message: str = "update") -> str:
        self.structures_dir.mkdir(parents=True, exist_ok=True)
        self.state_dir.mkdir(parents=True, exist_ok=True)

        payload = {
            "parent": self.metadata.get("head"),
            "timestamp": _now_iso(),
            "message": message,
            "structure": structure,
        }
        commit = _commit_id(payload)
        payload["id"] = commit

        (self.structures_dir / f"{commit}.json").write_text(
            json.dumps(payload, indent=2), encoding="utf-8"
        )
        with self.history_file.open("a", encoding="utf-8") as f:
            f.write(_stable_json(payload) + "\n")

        self.metadata["head"] = commit
        self.head_file.write_text(commit, encoding="utf-8")
        self._save_metadata()
        return commit

    def get_structure(self, revision: str = "HEAD") -> dict[str, Any]:
        commit = self._resolve_revision(revision)
        file = self.structures_dir / f"{commit}.json"
        if not file.exists():
            raise FileNotFoundError(f"Unknown structure revision: {revision}")
        return json.loads(file.read_text(encoding="utf-8"))["structure"]

    def list_structures(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        if not self.history_file.exists():
            return out

        for line in self.history_file.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            out.append(
                {
                    "id": item["id"],
                    "timestamp": item["timestamp"],
                    "parent": item.get("parent"),
                    "message": item.get("message", ""),
                }
            )
        return out

    def write_plotdata(self, name: str, data: Mapping[str, Any]) -> Path:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        safe_name = name.replace("/", "_").replace("\\", "_")
        path = self.data_dir / f"{safe_name}.json"
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return path

    def read_plotdata(self, name: str) -> dict[str, Any]:
        path = self.data_dir / f"{name}.json"
        if not path.exists():
            raise FileNotFoundError(f"Plotdata '{name}' not found.")
        return json.loads(path.read_text(encoding="utf-8"))

    def delete_plotdata(self, name: str) -> None:
        path = self.data_dir / f"{name}.json"
        if path.exists():
            path.unlink()

    def clear_plotdata(self) -> int:
        if not self.data_dir.exists():
            return 0
        count = 0
        for item in self.data_dir.glob("*.json"):
            item.unlink()
            count += 1
        return count

    def render_line(self, *, revision: str = "HEAD", data_name: str) -> None:
        structure = self.get_structure(revision)
        data = self.read_plotdata(data_name)

        x = data.get("x")
        y = data.get("y")
        if not isinstance(x, list) or not isinstance(y, list):
            raise ValueError("Plotdata must contain 'x' and 'y' arrays.")

        figure = structure.get("figure", {}) if isinstance(structure, dict) else {}
        axes = figure.get("axes", {}) if isinstance(figure, dict) else {}

        from ._core import show_line

        show_line(
            x,
            y,
            figure.get("title", "infplot"),
            axes.get("x", {}).get("label", "x"),
            axes.get("y", {}).get("label", "y"),
        )

    def _resolve_revision(self, revision: str) -> str:
        if revision == "HEAD":
            head = self.metadata.get("head")
            if not head:
                raise ValueError("No structure committed yet.")
            return str(head)
        return revision


def default_line_structure(*, title: str = "Line Plot", x_label: str = "$x$", y_label: str = "$y$") -> dict[str, Any]:
    return {
        "figure": {
            "title": title,
            "axes": {
                "x": {"label": x_label},
                "y": {"label": y_label},
            },
            "traces": [
                {
                    "kind": "line",
                    "x": "x",
                    "y": "y",
                }
            ],
        }
    }
