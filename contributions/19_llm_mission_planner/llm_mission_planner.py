"""
Contribution 19: LLM Mission Planner
=====================================
Translates natural-language mission instructions into structured waypoint
sequences compatible with DynNav's A* / topological planner backend.

"Go to the kitchen, then check the corridor and return to start"
→ [("kitchen", priority=1), ("corridor_A", priority=2), ("start", priority=3)]

Supports:
- Local Ollama (llama3, mistral)
- OpenAI-compatible APIs (GPT-4, Claude via API)
- Offline fallback with keyword extraction

Research Question (RQ-LLM): Can natural-language mission specifications
reduce task-completion time and error rate vs. manual waypoint programming?

Author: DynNav Project
"""

from __future__ import annotations

import json
import logging
import math
import re
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class Waypoint:
    label: str                          # semantic zone name
    priority: int                       # execution order
    action: str = "navigate"           # "navigate" | "inspect" | "wait"
    duration_s: float = 0.0            # wait duration if action=="wait"
    metric_xy: tuple[float, float] | None = None


@dataclass
class Mission:
    raw_instruction: str
    waypoints: list[Waypoint] = field(default_factory=list)
    estimated_duration_s: float = 0.0
    confidence: float = 0.0

    def to_dict(self) -> dict:
        return {
            "instruction": self.raw_instruction,
            "confidence": round(self.confidence, 3),
            "waypoints": [
                {
                    "label": w.label,
                    "priority": w.priority,
                    "action": w.action,
                    "duration_s": w.duration_s,
                }
                for w in self.waypoints
            ],
        }


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

@dataclass
class LLMPlannerConfig:
    model: str = "llama3"
    endpoint: str = "http://localhost:11434/api/chat"
    temperature: float = 0.1
    max_tokens: int = 512
    confidence_threshold: float = 0.5
    known_zones: list[str] = field(default_factory=lambda: [
        "kitchen", "corridor", "living_room", "office",
        "bedroom", "bathroom", "entrance", "start", "exit",
        "charging_station", "storage_room",
    ])
    system_prompt: str = (
        "You are a robot mission planner. "
        "Parse the user's instruction into an ordered list of waypoints. "
        "Reply ONLY with valid JSON — no other text. Format:\n"
        '{"confidence": 0.9, "waypoints": ['
        '{"label": "kitchen", "priority": 1, "action": "navigate", "duration_s": 0},'
        '{"label": "corridor", "priority": 2, "action": "inspect", "duration_s": 5}'
        "]}"
    )

    def __post_init__(self) -> None:
        if not self.model or not self.endpoint:
            raise ValueError("model and endpoint must not be empty")
        if not math.isfinite(self.temperature) or self.temperature < 0:
            raise ValueError("temperature must be finite and nonnegative")
        if self.max_tokens < 1:
            raise ValueError("max_tokens must be positive")
        if not math.isfinite(self.confidence_threshold) or not 0 <= self.confidence_threshold <= 1:
            raise ValueError("confidence_threshold must be in [0, 1]")
        if not self.known_zones or any(not zone.strip() for zone in self.known_zones):
            raise ValueError("known_zones must contain nonempty labels")


# ---------------------------------------------------------------------------
# LLM Mission Planner
# ---------------------------------------------------------------------------

class LLMMissionPlanner:
    """
    Parses natural-language instructions into Mission objects.
    Falls back to keyword extraction if LLM is unavailable.
    """

    def __init__(self, config: LLMPlannerConfig | None = None):
        self.cfg = config or LLMPlannerConfig()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def parse(self, instruction: str) -> Mission:
        """
        Main entry: parse a natural-language instruction into a Mission.
        Tries LLM first, falls back to keyword extractor.
        """
        if not instruction or not instruction.strip():
            raise ValueError("instruction must not be empty")
        raw = self._query_llm(instruction)
        if raw:
            mission = self._parse_llm_response(instruction, raw)
            if mission and mission.waypoints and all(w.label in self.cfg.known_zones for w in mission.waypoints) and mission.confidence >= self.cfg.confidence_threshold:
                logger.info("LLM mission parsed: %d waypoints (conf=%.2f)",
                            len(mission.waypoints), mission.confidence)
                return mission

        logger.warning("LLM unavailable or low confidence — using keyword fallback")
        return self._keyword_fallback(instruction)

    def resolve_to_metric(self, mission: Mission,
                           zone_map: dict[str, tuple[float, float]]) -> Mission:
        """
        Resolve only exact approved zone labels; unknown labels are not navigation targets.
        """
        for wp in mission.waypoints:
            wp.metric_xy = None
        resolved = []
        for wp in mission.waypoints:
            if wp.label not in zone_map:
                raise ValueError(f"Unknown mission zone: {wp.label}")
            xy = zone_map[wp.label]
            try:
                x, y = xy
                if any(isinstance(v, bool | str | bytes) or not math.isfinite(v) for v in (x, y)):
                    raise ValueError("Invalid metric coordinate")
                resolved.append((x, y))
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError(f"Invalid coordinate for zone: {wp.label}") from exc
        for wp, xy in zip(mission.waypoints, resolved, strict=False):
            wp.metric_xy = xy
        return mission

    # ------------------------------------------------------------------
    # LLM query
    # ------------------------------------------------------------------

    def _query_llm(self, instruction: str) -> str | None:
        import urllib.error
        import urllib.request

        payload = json.dumps({
            "model": self.cfg.model,
            "messages": [
                {"role": "system", "content": self.cfg.system_prompt},
                {"role": "user",   "content": instruction},
            ],
            "stream": False,
            "options": {"temperature": self.cfg.temperature},
        }).encode()

        try:
            req = urllib.request.Request(
                self.cfg.endpoint, data=payload,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=10) as r:
                data = json.loads(r.read())
                return (data.get("message") or
                        data.get("choices", [{}])[0].get("message", {})).get("content")
        except Exception as e:
            logger.debug("LLM query failed: %s", e)
            return None

    # ------------------------------------------------------------------
    # Response parsing
    # ------------------------------------------------------------------

    def _parse_llm_response(self, instruction: str,
                             raw: str) -> Mission | None:
        try:
            text = raw.strip()
            if text.startswith("```"):
                lines = text.splitlines()
                if len(lines) < 3 or lines[-1].strip() != "```":
                    raise ValueError("incomplete fenced JSON")
                if lines[0].strip().lower() not in ("```", "```json"):
                    raise ValueError("unsupported code fence")
                text = "\n".join(lines[1:-1]).strip()
            data = json.loads(text)
            if not isinstance(data, dict):
                raise ValueError("mission must be a JSON object")
            items = data.get("waypoints", [])
            if not isinstance(items, list):
                raise ValueError("waypoints must be a JSON array")
            confidence = data.get("confidence", 0.7)
            if isinstance(confidence, bool) or not isinstance(confidence, int | float):
                raise ValueError("confidence must be a number")
            confidence = float(confidence)
            if not math.isfinite(confidence) or not 0.0 <= confidence <= 1.0:
                raise ValueError("confidence must be between 0 and 1")
            wps = []
            for i, w in enumerate(items):
                if not isinstance(w, dict):
                    raise ValueError("each waypoint must be an object")
                label = w.get("label")
                if not isinstance(label, str) or not label.strip():
                    raise ValueError("waypoint label must be a nonempty string")
                priority = w.get("priority", i + 1)
                if isinstance(priority, bool) or not isinstance(priority, int) or priority < 1:
                    raise ValueError("waypoint priority must be a positive integer")
                action = w.get("action", "navigate")
                if action not in ("navigate", "inspect", "wait"):
                    raise ValueError("unsupported waypoint action")
                duration = w.get("duration_s", 0.0)
                if isinstance(duration, bool) or not isinstance(duration, int | float):
                    raise ValueError("duration_s must be numeric")
                duration = float(duration)
                if not math.isfinite(duration) or duration < 0:
                    raise ValueError("duration_s must be finite and nonnegative")
                wps.append(Waypoint(
                    label=label.lower().strip().replace(" ", "_"),
                    priority=priority,
                    action=action,
                    duration_s=duration,
                ))
            priorities = [w.priority for w in wps]
            if len(priorities) != len(set(priorities)):
                raise ValueError("duplicate waypoint priorities")
            wps.sort(key=lambda w: w.priority)
            return Mission(raw_instruction=instruction, waypoints=wps, confidence=confidence)
        except (json.JSONDecodeError, TypeError, ValueError) as e:
            logger.error("Failed to parse LLM response: %s", e)
            return None

    # ------------------------------------------------------------------
    # Keyword fallback
    # ------------------------------------------------------------------

    def _keyword_fallback(self, instruction: str) -> Mission:
        """
        Simple keyword extractor: finds known zone names in the instruction
        and builds a mission in order of appearance. "A after B" and
        "before A, B" are put in visiting order, and zones the instruction
        excludes ("do not enter the B") are left out.
        """
        text = instruction.lower()
        found = []
        for zone in self.cfg.known_zones:
            pattern = r"(?<!\w)(?:" + re.escape(zone.replace("_", " ")) + "|" + re.escape(zone) + r")(?!\w)"
            match = next(
                (m for m in re.finditer(pattern, text)
                 if not _is_excluded(text, m) and (zone != "start" or not _is_start_verb(text, m))), None
            )
            if match:
                found.append((match.start(), match.end(), zone))

        found = _visiting_order(text, sorted(found))
        wps = [
            Waypoint(label=zone, priority=i + 1)
            for i, zone in enumerate(found)
        ]
        conf = min(0.6, 0.4 + 0.1 * len(wps)) if wps else 0.1
        logger.info("Keyword fallback: found %d zones", len(wps))
        return Mission(raw_instruction=instruction, waypoints=wps,
                       confidence=conf)


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------

def _is_start_verb(text: str, match: re.Match) -> bool:
    """True for "start at/from/in ..." used as an instruction, not as the place "start"."""
    names_place = re.search(r"\b(?:to|the|at|from|via)\s+$", text[:match.start()])
    return not names_place and re.match(r"\s+(?:at|from|in|by|with|near)\b", text[match.end():]) is not None


_MOVE = (r"(?:enter|visit|approach|cross|check|inspect|use|access|reach|"
         r"(?:go|drive|move|head|travel|navigate|return|get|pass|come|stop|turn|proceed)"
         r"(?:\s+(?:in|into|to|near|through|by|at|inside|towards?|past|back|close))*)")
_MOVING = (r"(?:entering|visiting|approaching|crossing|checking|inspecting|using|"
           r"(?:going|driving|moving|heading|travelling|traveling|passing|stopping)"
           r"(?:\s+(?:in|into|to|near|through|by|at|inside|towards?|past))*)")
# Only phrases that forbid going somewhere. "Not only the A" and "do not forget the A" ask for A.
_NEGATION = re.compile(
    r"\b(?:do not|don't|dont|never|must not|should not|shouldn't)\s+(?:ever\s+)?" + _MOVE + r"\b"
    r"|(?<!not )(?<!don't )(?<!dont )(?<!never )\b(?:avoid|avoiding|skip|skipping)\b"
    r"|\bwithout\s+" + _MOVING + r"\b"
    r"|\bexcept\b"
    r"|\bnot\s+(?:in(?:to)?\s+|to\s+)?(?=the\s)")
_CLAUSE_END = re.compile(r"[.;:,!?]|\b(?:but|then|instead)\b|\band\s+(?:go|head|visit|check|inspect|drive|move|return|end)\b")
_ARTICLE = r"(?:\s+(?:visiting|checking|inspecting|going\s+to))?(?:\s+(?:the|to\s+the))?\s*"


def _is_excluded(text: str, match: re.Match) -> bool:
    """True when a negation governs this zone, up to the end of its clause."""
    negations = list(_NEGATION.finditer(text, 0, match.start()))
    if not negations or _CLAUSE_END.search(text, negations[-1].end(), match.start()):
        return False
    # "Do not leave without checking the A" asks for A.
    clause = re.split(r"[.;:,!?]", text[:negations[-1].start()])[-1]
    return not (negations[-1].group().startswith("without") and re.search(r"\b(?:not|don't|dont|never)\b", clause))


def _visiting_order(text: str, found: list[tuple[int, int, str]]) -> list[str]:
    """Zones in the order they are visited, given their positions in the text."""
    order: list[str] = []
    waiting = None  # zone named by a leading "before X", visited after the next one
    for i, (begin, _end, zone) in enumerate(found):
        previous_end = found[i - 1][1] if i else 0
        link = text[previous_end:begin]
        if i and re.fullmatch(r"\s+after" + _ARTICLE, link):
            order.insert(len(order) - 1, zone)
        elif waiting is None and i + 1 < len(found) and re.search(r"(?:^|[.;!?]\s*|\bbut\s+)before" + _ARTICLE + "$", link):
            waiting = zone
            continue
        else:
            order.append(zone)
        if waiting is not None:
            order.append(waiting)
            waiting = None
    return order


def _edit_distance(a: str, b: str) -> int:
    """Simple Levenshtein distance for fuzzy zone matching."""
    if len(a) < len(b):
        return _edit_distance(b, a)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a):
        curr = [i + 1]
        for j, cb in enumerate(b):
            curr.append(min(prev[j + 1] + 1, curr[j] + 1,
                            prev[j] + (ca != cb)))
        prev = curr
    return prev[-1]
