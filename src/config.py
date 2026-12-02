"""Configuration loading, environment path expansion, and unified RNG seeding."""

from __future__ import annotations

import ast
import os
import random
import re
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
_ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def _parse_scalar(token: str) -> Any:
    """Parse a YAML scalar or inline list literal without external dependencies."""
    s = token.strip()
    if not s:
        return ""
    if s in ("true", "True"):
        return True
    if s in ("false", "False"):
        return False
    if s in ("null", "None", "~"):
        return None
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        return s[1:-1]
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(part) for part in inner.split(",")]
    try:
        return ast.literal_eval(s)
    except (ValueError, SyntaxError):
        return s


def _fallback_yaml_load(text: str) -> dict[str, Any]:
    """Minimal indentation-based YAML loader used when PyYAML is not installed (e.g. minimal bpy envs)."""
    lines: list[tuple[int, str]] = []
    for raw in text.splitlines():
        stripped = raw.lstrip(" ")
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(stripped)
        # Strip trailing comments outside quotes.
        if " #" in stripped and '"' not in stripped and "'" not in stripped:
            stripped = stripped.split(" #", 1)[0].rstrip()
        lines.append((indent, stripped))

    def _parse_block(idx: int, min_indent: int) -> tuple[Any, int]:
        if idx >= len(lines):
            return {}, idx
        if lines[idx][1].startswith("- "):
            arr: list[Any] = []
            while idx < len(lines) and lines[idx][0] == min_indent and lines[idx][1].startswith("- "):
                arr.append(_parse_scalar(lines[idx][1][2:]))
                idx += 1
            return arr, idx
        mapping: dict[str, Any] = {}
        while idx < len(lines) and lines[idx][0] >= min_indent:
            cur_indent, content = lines[idx]
            if cur_indent > min_indent or ":" not in content:
                break
            key, rest = content.split(":", 1)
            key = key.strip()
            rest = rest.strip()
            idx += 1
            if rest:
                mapping[key] = _parse_scalar(rest)
            elif idx < len(lines) and lines[idx][0] > cur_indent:
                child, idx = _parse_block(idx, lines[idx][0])
                mapping[key] = child
            else:
                mapping[key] = None
        return mapping, idx

    parsed, _ = _parse_block(0, lines[0][0] if lines else 0)
    return parsed if isinstance(parsed, dict) else {}


def expand_env_vars(value: Any) -> Any:
    """Recursively expand ``${VAR:-default}`` placeholders inside config objects."""
    if isinstance(value, str):
        def _repl(match: re.Match[str]) -> str:
            var, default = match.group(1), match.group(2)
            return os.environ.get(var, default if default is not None else "")

        return _ENV_PATTERN.sub(_repl, value)
    if isinstance(value, list):
        return [expand_env_vars(v) for v in value]
    if isinstance(value, dict):
        return {k: expand_env_vars(v) for k, v in value.items()}
    return value


def load_config(path: str | Path) -> dict[str, Any]:
    """Load an experiment YAML configuration and expand environment variables."""
    cfg_path = Path(path)
    if not cfg_path.is_absolute():
        cfg_path = REPO_ROOT / cfg_path
    text = cfg_path.read_text(encoding="utf-8")
    try:
        import yaml

        raw = yaml.safe_load(text)
    except ImportError:
        raw = _fallback_yaml_load(text)
    return expand_env_vars(raw)


def set_seed(seed: int) -> np.random.Generator:
    """Set deterministic seeds across Python, NumPy, and PyTorch (if installed)."""
    random.seed(seed)
    np.random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
    try:
        import torch

        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except ImportError:
        pass
    return np.random.default_rng(seed)
