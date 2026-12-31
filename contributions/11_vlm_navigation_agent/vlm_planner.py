"""
Contribution 11: VLM Navigation Agent
======================================
Uses a Vision-Language Model (VLM) as a high-level semantic planner.
The VLM interprets camera frames, identifies semantic regions (room, corridor,
obstacle type) and generates natural-language goals that are translated into
metric waypoints for the downstream A* planner.

Research Question (RQ-VLM): Can a foundation VLM replace hand-crafted
semantic labelling and improve goal-specification in unknown environments?

Author: DynNav Project
"""

from __future__ import annotations

import base64
import json
import logging
import math
import os
import re
from dataclasses import dataclass

import numpy as np

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class SemanticGoal:
    """A goal produced by the VLM planner."""
    description: str               # e.g. "navigate to the exit door on the left"
    region_label: str              # e.g. "corridor", "doorway", "open_space"
    confidence: float              # VLM confidence in [0, 1]
    pixel_hint: tuple[int, int] | None = None   # (u, v) pixel of region centroid
    metric_waypoint: tuple[float, float] | None = None  # (x, y) in map frame


@dataclass
class VLMPlannerConfig:
    model_name: str = "llava-1.6"          # or "gpt-4-vision-preview"
    api_endpoint: str = "http://localhost:11434/api/chat"  # Ollama default
    confidence_threshold: float = 0.55
    max_retries: int = 3
    image_resize: tuple[int, int] = (640, 480)
    require_metric_waypoint: bool = False
    prompt_template: str = (
        "You are a robot navigation assistant. "
        "Analyse the image and identify: "
        "(1) the main navigable regions, "
        "(2) any obstacles or hazards, "
        "(3) the best next waypoint direction. "
        "Reply ONLY with JSON: "
        '{"region": "<label>", "goal": "<short instruction>", '
        '"confidence": <0-1>, "pixel_u": <int>, "pixel_v": <int>}'
    )
    system_prompt: str = "You are an expert mobile-robot navigation assistant."


# ---------------------------------------------------------------------------
# VLM interface (provider-agnostic)
# ---------------------------------------------------------------------------

class VLMNavigationPlanner:
    """
    Sends camera frames to a VLM and converts semantic goals into metric
    waypoints compatible with DynNav's existing A* backend.

    Supports:
        - Local Ollama (LLaVA, BakLLaVA)
        - OpenAI GPT-4V (set api_endpoint accordingly)
        - Any OpenAI-compatible server
    """

    def __init__(self, config: VLMPlannerConfig | None = None,
                 depth_scale: float = 1.0, region_at=None):
        self.cfg = config or VLMPlannerConfig()
        self.region_at = region_at   # optional map lookup: (x, y) -> region name or None
        self.depth_scale = depth_scale   # metres per depth unit
        self._session_goals: list[SemanticGoal] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def plan(self, rgb_frame: np.ndarray,
             depth_frame: np.ndarray | None = None,
             current_pose: tuple[float, float, float] = (0.0, 0.0, 0.0)
             ) -> SemanticGoal | None:
        """
        Main entry point. Feed an RGB (H×W×3 uint8) frame, get a SemanticGoal.
        """
        if not isinstance(rgb_frame, np.ndarray) or rgb_frame.ndim != 3 or rgb_frame.shape[2] != 3 or rgb_frame.dtype != np.uint8:
            raise ValueError("C11 requires an RGB HxWx3 uint8 image")
        if not np.isfinite(rgb_frame).all():
            raise ValueError("C11 RGB frame must be finite")
        if depth_frame is not None and (depth_frame.ndim != 2 or depth_frame.shape != rgb_frame.shape[:2]):
            raise ValueError("Depth shape must match RGB height and width")
        if not rgb_frame.shape[0] or not rgb_frame.shape[1]:
            raise ValueError("RGB dimensions must be positive")
        if len(current_pose) != 3 or not all(math.isfinite(x) for x in current_pose):
            raise ValueError("Pose must contain three finite values")
        if not math.isfinite(self.depth_scale) or self.depth_scale <= 0:
            raise ValueError("Depth scale must be finite and positive")
        encoded = self._encode_frame(rgb_frame)
        raw = self._query_vlm(encoded)
        if raw is None:
            return None

        goal = self._parse_response(raw)
        if goal is None or goal.confidence < self.cfg.confidence_threshold:
            logger.warning("VLM goal below confidence threshold: %s", goal)
            return None

        if goal.pixel_hint is not None:
            u, v = goal.pixel_hint
            sent_w, sent_h = self.cfg.image_resize
            if not (0 <= u < sent_w and 0 <= v < sent_h):
                logger.warning("C11 rejected pixel outside transmitted image")
                return None
            # Pixel centers in the transmitted image map to the native RGB/depth grid.
            h, w = rgb_frame.shape[:2]
            goal.pixel_hint = (
                min(w - 1, (2*u + 1)*w // (2*sent_w)),
                min(h - 1, (2*v + 1)*h // (2*sent_h)),
            )
        if depth_frame is not None and goal.pixel_hint is not None:
            goal.metric_waypoint = self._pixel_to_metric(
                goal.pixel_hint, depth_frame, current_pose
            )
            if goal.metric_waypoint is None:
                return None
        from dynnav.researcher.vlm_goal_validator import GoalDecision, validate_vlm_goal
        report = validate_vlm_goal(
            description=goal.description, region_label=goal.region_label,
            confidence=goal.confidence, pixel_hint=goal.pixel_hint,
            image_shape=rgb_frame.shape[:2], metric_waypoint=goal.metric_waypoint,
            robot_xy=current_pose[:2], region_at=self.region_at,
        )
        if report.decision != GoalDecision.ACCEPT:
            logger.warning("C11 goal blocked by validation: %s", report.reason)
            return None
        if self.cfg.require_metric_waypoint and goal.metric_waypoint is None:
            logger.warning("C11 rejected VLM goal without a verified metric waypoint")
            return None
        self._session_goals.append(goal)
        logger.info("VLM goal accepted: %s (conf=%.2f)", goal.description, goal.confidence)
        return goal

    def session_summary(self) -> dict:
        """Return stats on goals produced this session."""
        if not self._session_goals:
            return {"total": 0}
        confs = [g.confidence for g in self._session_goals]
        labels = [g.region_label for g in self._session_goals]
        return {
            "total": len(self._session_goals),
            "mean_confidence": float(np.mean(confs)),
            "region_distribution": {
                lbl: labels.count(lbl) for lbl in set(labels)
            },
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _encode_frame(self, frame: np.ndarray) -> str:
        """Base64-encode an RGB frame for transmission to the VLM API."""
        try:
            import io

            from PIL import Image
            if (len(self.cfg.image_resize) != 2 or
                    any(type(x) is not int or x <= 0 for x in self.cfg.image_resize)):
                raise ValueError("Transmitted image dimensions must be positive integers")
            img = Image.fromarray(frame).resize(self.cfg.image_resize)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=85)
            return base64.b64encode(buf.getvalue()).decode("utf-8")
        except ImportError as exc:
            raise RuntimeError("Pillow is required to encode real JPEG image input for VLM APIs") from exc

    def _query_vlm(self, encoded_image: str) -> str | None:
        """Send request to VLM endpoint; returns raw text response or None."""
        import urllib.error
        import urllib.request

        # Ollama /api/chat accepts separate image list; OpenAI-compatible
        # /chat/completions requires multimodal image_url content parts.
        is_openai_style = "/chat/completions" in self.cfg.api_endpoint
        sent_w, sent_h = self.cfg.image_resize
        prompt = (
            self.cfg.prompt_template +
            f" Pixel coordinates must be integer indices in the transmitted "
            f"{sent_w} by {sent_h} image, origin top-left, "
            f"0 <= pixel_u < {sent_w}, 0 <= pixel_v < {sent_h}."
        )
        messages = [{"role": "system", "content": self.cfg.system_prompt}]
        if is_openai_style:
            messages.append({
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,"+encoded_image}},
                ],
            })
        else:
            messages.append({
                "role": "user", "content": prompt,
                "images": [encoded_image],
            })
        data = json.dumps({
            "model": self.cfg.model_name, "messages": messages,"stream": False
        }).encode("utf-8")
        headers={"Content-Type":"application/json"}
        if is_openai_style:
            token=os.getenv("C11_VLM_API_KEY")
            if token:
                headers["Authorization"]="Bearer "+token
            elif self.cfg.api_endpoint.startswith("https://api.openai.com/"):
                raise RuntimeError("C11_VLM_API_KEY required for OpenAI-hosted VLM; no anonymous calls")

        for attempt in range(self.cfg.max_retries):
            try:
                req = urllib.request.Request(
                    self.cfg.api_endpoint,
                    data=data,
                    headers=headers,
                )
                with urllib.request.urlopen(req, timeout=15) as resp:
                    result = json.loads(resp.read().decode("utf-8"))
                    # Support both Ollama and OpenAI response shapes
                    if "message" in result:
                        return result["message"]["content"]
                    if "choices" in result:
                        return result["choices"][0]["message"]["content"]
            except (urllib.error.URLError, TimeoutError, ValueError, KeyError,
                    TypeError, IndexError, AttributeError) as e:
                logger.warning("VLM attempt %d failed: %s", attempt + 1, e)

        return None

    def _parse_response(self, raw: str) -> SemanticGoal | None:
        """Parse JSON from the VLM response."""
        if not isinstance(raw, str):
            logger.warning("C11 rejected non-text VLM response")
            return None
        try:
            # Strip markdown fences if present
            text = raw.strip()
            match = re.fullmatch(r"```(?:json)?\s*([\s\S]*?)\s*```", text, flags=re.IGNORECASE)
            if match:
                text = match.group(1)
            def unique_object(pairs):
                result = {}
                for key, value in pairs:
                    if key in result:
                        raise ValueError("Duplicate JSON field")
                    result[key] = value
                return result
            data = json.loads(text, object_pairs_hook=unique_object)
            if not isinstance(data, dict):
                raise ValueError("VLM response must be JSON object")
            if not isinstance(data.get("goal"), str) or not data["goal"].strip():
                raise ValueError("Nonempty string goal required")
            if not isinstance(data.get("region"), str) or not data["region"].strip():
                raise ValueError("Nonempty semantic region required")
            value = data.get("confidence")
            if isinstance(value, bool) or not isinstance(value, float | int) or not math.isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValueError("Confidence must be a finite number in [0,1]")
            if ("pixel_u" in data) != ("pixel_v" in data):
                raise ValueError("Pixel coordinates must be supplied together")
            pixel = None
            if "pixel_u" in data:
                u, v = data["pixel_u"], data["pixel_v"]
                if type(u) is not int or type(v) is not int:
                    raise ValueError("Pixel coordinates must be exact integers")
                pixel = (u, v)
            return SemanticGoal(
                description=data["goal"].strip(),region_label=data["region"].strip(),
                confidence=float(value),pixel_hint=pixel,
            )
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.error("Failed to parse VLM response: %s | raw=%s", e, raw[:200])
            return None

    def _pixel_to_metric(self, pixel: tuple[int, int],
                         depth: np.ndarray,
                         pose: tuple[float, float, float]) -> tuple[float, float] | None:
        """
        Back-project a pixel (u, v) using the depth map to a (x, y) world point.
        Uses a simple pinhole model; replace with full camera intrinsics for accuracy.
        """
        u, v = pixel
        h, w = depth.shape[:2]
        fx = max(w, h)   # rough focal length
        cx, _cy = w / 2, h / 2
        d = float(depth[min(v, h - 1), min(u, w - 1)]) * self.depth_scale

        if not math.isfinite(d) or d < 0.05:
            logger.warning("Depth at pixel %s too small (%.3f m), skipping", pixel, d)
            return None

        # Camera-frame 3-D point
        x_cam = (u - cx) / fx * d
        z_cam = d

        # Rotate into world frame using yaw from pose
        yaw = pose[2]
        cos_y, sin_y = np.cos(yaw), np.sin(yaw)
        x_world = pose[0] + cos_y * z_cam - sin_y * x_cam
        y_world = pose[1] + sin_y * z_cam + cos_y * x_cam

        return (float(x_world), float(y_world))
