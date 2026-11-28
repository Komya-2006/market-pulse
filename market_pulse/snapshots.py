"""Archivage horodate append-only."""
import json, datetime as dt
from pathlib import Path

def save_snapshot(payload, path="data/snapshots.jsonl"):
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    rec = {"captured_at": dt.datetime.now(dt.timezone.utc).isoformat(), **payload}
    with p.open("a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
    return rec

def load_snapshots(path="data/snapshots.jsonl"):
    p = Path(path)
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []
