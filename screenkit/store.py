"""Screen store: in-memory screens with optional JSON snapshots.

A screen is a dict:
  screen_id, candidate_name, role_id, role_title, status
  (in_progress | done | scored), question_index, followups_used,
  answers: [{question_id, transcript, followup: bool, score: {...}}],
  current_prompt: {question_id, text, followup: bool} | None,
  summary: dict | None, created_at (ISO), tool_calls: [names]
"""

import json
import os
import threading
import uuid
from datetime import datetime, timezone


def _now():
    return datetime.now(timezone.utc).isoformat()


class ScreenStore:
    def __init__(self, data_dir=None):
        self._lock = threading.Lock()
        self._screens = {}
        self._data_dir = data_dir
        if data_dir:
            os.makedirs(data_dir, exist_ok=True)
            self._load()

    def _path(self, screen_id):
        return os.path.join(self._data_dir, f"{screen_id}.json")

    def _load(self):
        for name in os.listdir(self._data_dir):
            if name.endswith(".json"):
                try:
                    with open(os.path.join(self._data_dir, name)) as f:
                        s = json.load(f)
                    self._screens[s["screen_id"]] = s
                except Exception:
                    continue

    def _save(self, screen):
        if not self._data_dir:
            return
        try:
            with open(self._path(screen["screen_id"]), "w") as f:
                json.dump(screen, f, indent=2)
        except Exception:
            pass

    def create(self, candidate_name, role):
        screen_id = "scr-" + uuid.uuid4().hex[:8]
        screen = {
            "screen_id": screen_id,
            "candidate_name": candidate_name,
            "role_id": role["id"],
            "role_title": role["title"],
            "status": "in_progress",
            "question_index": 0,
            "followups_used": {},
            "answers": [],
            "current_prompt": None,
            "summary": None,
            "created_at": _now(),
            "tool_calls": [],
        }
        with self._lock:
            self._screens[screen_id] = screen
            self._save(screen)
        return screen

    def get(self, screen_id):
        with self._lock:
            s = self._screens.get(screen_id)
            return json.loads(json.dumps(s)) if s else None

    def update(self, screen):
        with self._lock:
            self._screens[screen["screen_id"]] = screen
            self._save(screen)

    def list(self):
        with self._lock:
            return [json.loads(json.dumps(s)) for s in self._screens.values()]

    def log_tool(self, screen_id, tool_name):
        with self._lock:
            s = self._screens.get(screen_id)
            if s:
                s.setdefault("tool_calls", []).append(tool_name)
                self._save(s)
