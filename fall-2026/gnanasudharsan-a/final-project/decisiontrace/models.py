"""Models the loop can be given (Contract 2), besides the live Claude adapter.

- ReplayModel: responses read from a file, returned in order. The first line is
  a header whose 'label' says what the responses are, so a replay is never
  presented as a live model.
- RecordingModel: wraps a live model and appends every reply to a new file
  (never overwrites). A recording is itself a valid replay file.
- parse_model_reply: turns a model's text into one loop response, or
  {"type": "invalid", "raw": text}. It never raises. A response may be the
  whole text, or exactly ONE response object embedded in prose or in a fence
  (Contract 4, R4); two or more are ambiguous and count as invalid.
"""
import json
from pathlib import Path

LABELS = ("RECORDED MODEL OUTPUT", "TRIGGERED ON PURPOSE", "SCRIPTED FIXTURE")
RESPONSE_TYPES = ("tool_call", "answer", "done")
_DECODER = json.JSONDecoder()


class ReplayExhausted(Exception):
    """The replay file has no more responses."""


def check_header(header):
    """Raise ValueError unless header has a known label, a model and recorded_at."""
    if not isinstance(header, dict):
        raise ValueError("replay header must be a JSON object")
    if header.get("label") not in LABELS:
        raise ValueError(f"replay header label must be one of {LABELS}, not {header.get('label')!r}")
    for key in ("model", "recorded_at"):
        if not isinstance(header.get(key), str) or not header[key]:
            raise ValueError(f"replay header needs {key!r}")
    return header


class ReplayModel:
    def __init__(self, path):
        lines = [ln for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.strip()]
        if not lines:
            raise ValueError(f"empty replay file: {path}")
        try:
            header = json.loads(lines[0])
        except ValueError as e:
            raise ValueError(f"replay header is not JSON: {e}") from None
        self.header = check_header(header)
        self.label = header["label"]
        self.model = header["model"]
        self.recorded_at = header["recorded_at"]
        self._responses = [json.loads(ln) for ln in lines[1:]]
        self._next = 0

    def __call__(self, messages):
        if self._next >= len(self._responses):
            raise ReplayExhausted(f"all {len(self._responses)} responses used")
        reply = self._responses[self._next]
        self._next += 1
        return reply


class RecordingModel:
    def __init__(self, inner, path, header):
        self.inner = inner
        self.header = check_header(header)
        self.label = header["label"]
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "x", encoding="utf-8") as f:  # raises FileExistsError
            f.write(json.dumps(header, sort_keys=True) + "\n")

    def __call__(self, messages):
        reply = self.inner(messages)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(reply, sort_keys=True) + "\n")
        return reply


def _response_or_none(obj):
    if isinstance(obj, dict) and obj.get("type") in RESPONSE_TYPES:
        return obj
    return None


def _as_response(candidate):
    try:
        return _response_or_none(json.loads(candidate))
    except (TypeError, ValueError):
        return None


def _embedded_responses(text):
    """Every top-level JSON object in text that is a valid response. After an
    object is decoded the scan resumes past its end, so nested objects are
    never counted on their own."""
    found = []
    i = text.find("{")
    while i != -1:
        try:
            obj, end = _DECODER.raw_decode(text, i)
        except ValueError:
            i = text.find("{", i + 1)
            continue
        if _response_or_none(obj) is not None:
            found.append(obj)
        i = text.find("{", end)
    return found


def parse_model_reply(text):
    """The whole text as JSON, else exactly one response object found in it."""
    if isinstance(text, str):
        found = _as_response(text.strip())
        if found is not None:
            return found
        embedded = _embedded_responses(text)
        if len(embedded) == 1:
            return embedded[0]
    return {"type": "invalid", "raw": text}
