"""Configuration resolution, validation and starter template generation for disk-hygiene."""
from __future__ import annotations

from dataclasses import dataclass, field
import fnmatch
import json
import os
from pathlib import Path
from typing import Any

CONFIG_SCHEMA = "disk-hygiene.config.v1"
PROJECT_CONFIG_SCHEMA = "disk-hygiene.project.v1"
DEFAULT_CONFIG_PATH = Path("~/.config/disk-hygiene/config.json")
DEFAULT_SNAPSHOT_DIR = Path("~/.local/state/disk-hygiene/snapshots")
DEFAULT_SALVAGE_ROOT = Path("~/.local/state/disk-hygiene/salvage")
DEFAULT_ARCHIVE_INDEX = Path("~/.local/state/disk-hygiene/archive-index.jsonl")
DEFAULT_WATCH_STATE = Path("~/.local/state/disk-hygiene/watch-state.json")
DEFAULT_LAUNCHD_LABEL = "io.agentskills.disk-hygiene.watch"
DEFAULT_WATCH_INTERVAL_SECONDS = 14400

DEFAULT_BUILD_DIR_PATTERNS = [
    "build",
    "build-*",
    "out",
    "target",
    ".gradle",
    "cmake-build-*",
]
DEFAULT_SHAREABLE_CACHE_PATTERNS = [
    "build/.cpm-cache",
    ".cpm-cache",
    ".venv",
    "node_modules",
]
DEFAULT_VERSION_SERIES_PATTERNS = [
    r"^(?P<series>.+?)-v(?P<rev>\d+)$",
    r"^(?P<series>.+?)-R(?P<rev>\d+)$",
    r"^(?P<series>.+?)-(?P<rev>\d{8})(?:-(?P<subrev>\d+))?$",
]


class ConfigError(Exception):
    """Structured fail-closed configuration error."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        config_path: Path | None = None,
        hint: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.config_path = str(config_path) if config_path is not None else None
        self.hint = hint
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "ok": False,
            "error": {
                "code": self.code,
                "message": self.message,
            },
        }
        if self.config_path is not None:
            payload["error"]["config_path"] = self.config_path
        if self.hint is not None:
            payload["error"]["hint"] = self.hint
        if self.details:
            payload["error"]["details"] = self.details
        return payload


@dataclass(frozen=True)
class BoundedCacheRule:
    name: str
    path: Path
    tool: str | None = None
    budget_bytes: int | None = None


@dataclass(frozen=True)
class ColdArchiveConfig:
    backend: str  # "rsync-ssh" or "mounted-path"
    target: str
    require_mountpoint: bool = True
    strip_builds_default: bool = True
    min_free_bytes: int = 10 * 1024 * 1024 * 1024
    ssh_options: tuple[str, ...] = ()


@dataclass(frozen=True)
class Thresholds:
    recent_activity_minutes: int = 60
    idle_build_days: int = 7
    salvage_ttl_days: int = 14
    duplicate_cache_threshold_bytes: int = 256 * 1024 * 1024
    oversized_build_threshold_bytes: int = 10 * 1024 * 1024 * 1024
    min_free_gib: float = 100.0
    min_free_percent: float = 15.0
    max_daily_growth_gib: float = 25.0
    max_stale_worktrees: int = 5
    alert_quiet_hours: float = 6.0


@dataclass(frozen=True)
class WatchConfig:
    min_free_gib: float = 100.0
    min_free_percent: float = 15.0
    max_daily_growth_gib: float = 25.0
    max_stale_worktrees: int = 5
    quiet_window_hours: float = 6.0
    interval_seconds: int = DEFAULT_WATCH_INTERVAL_SECONDS
    state_path: Path = field(default_factory=lambda: _expand_path(DEFAULT_WATCH_STATE))
    alerts_log_path: Path = field(
        default_factory=lambda: _expand_path(DEFAULT_WATCH_STATE).parent / "watch-alerts.jsonl"
    )
    launchd_label: str = DEFAULT_LAUNCHD_LABEL


@dataclass(frozen=True)
class ProjectConfig:
    repo_root: Path
    source_path: Path
    build_dirs: tuple[str, ...] = ()
    shareable_cache_patterns: tuple[str, ...] = ()
    version_series_patterns: tuple[str, ...] = ()
    duplicate_cache_threshold_bytes: int | None = None
    oversized_build_threshold_bytes: int | None = None


@dataclass(frozen=True)
class DiskHygieneConfig:
    config_path: Path
    repo_roots: tuple[Path, ...] = ()
    worktree_roots: tuple[Path, ...] = ()
    staging_globs: tuple[str, ...] = ()
    historical_globs: tuple[str, ...] = ()
    agent_log_roots: tuple[Path, ...] = ()
    bounded_caches: tuple[BoundedCacheRule, ...] = ()
    protected_globs: tuple[str, ...] = ()
    salvage_root: Path = field(default_factory=lambda: _expand_path(DEFAULT_SALVAGE_ROOT))
    snapshot_dir: Path = field(default_factory=lambda: _expand_path(DEFAULT_SNAPSHOT_DIR))
    archive_index_path: Path = field(default_factory=lambda: _expand_path(DEFAULT_ARCHIVE_INDEX))
    cold_archive: ColdArchiveConfig | None = None
    build_dir_patterns: tuple[str, ...] = tuple(DEFAULT_BUILD_DIR_PATTERNS)
    shareable_cache_patterns: tuple[str, ...] = tuple(DEFAULT_SHAREABLE_CACHE_PATTERNS)
    version_series_patterns: tuple[str, ...] = tuple(DEFAULT_VERSION_SERIES_PATTERNS)
    thresholds: Thresholds = field(default_factory=Thresholds)
    watch: WatchConfig = field(default_factory=WatchConfig)
    _watched_roots_cache: tuple[Path, ...] | None = field(default=None, init=False, repr=False, compare=False)

    def watched_roots(self) -> list[Path]:
        cached = self._watched_roots_cache
        if cached is None:
            roots: list[Path] = []
            seen: set[Path] = set()
            for path in (*self.repo_roots, *self.worktree_roots, *self.agent_log_roots, self.salvage_root):
                resolved = _safe_resolve(path)
                if resolved not in seen:
                    seen.add(resolved)
                    roots.append(resolved)
            cached = tuple(roots)
            object.__setattr__(self, "_watched_roots_cache", cached)
        return list(cached)


def _expand_path(raw: str | Path, base_dir: Path | None = None) -> Path:
    expanded = os.path.expanduser(os.path.expandvars(str(raw)))
    p = Path(expanded)
    if not p.is_absolute() and base_dir is not None:
        p = base_dir / p
    return p


def _safe_resolve(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:
        return path


def resolve_config_path(cli_config: str | Path | None = None) -> Path:
    if cli_config is not None:
        return _expand_path(cli_config)
    env_val = os.environ.get("DISK_HYGIENE_CONFIG", "").strip()
    if env_val:
        return _expand_path(env_val)
    return _expand_path(DEFAULT_CONFIG_PATH)


def starter_config_template() -> dict[str, Any]:
    """Return a portable starter personal config with no host-specific assumptions."""
    return {
        "schema": CONFIG_SCHEMA,
        "repo_roots": ["~/code"],
        "worktree_roots": ["~/.codex/worktrees"],
        "staging_globs": ["~/Downloads/*-build-*"],
        "historical_globs": [],
        "agent_log_roots": [],
        "bounded_caches": [
            {
                "name": "ccache",
                "path": "~/.cache/ccache",
                "tool": "ccache",
                "budget_bytes": 20 * 1024 * 1024 * 1024,
            }
        ],
        "protected_globs": [],
        "salvage_root": str(DEFAULT_SALVAGE_ROOT),
        "snapshot_dir": str(DEFAULT_SNAPSHOT_DIR),
        "archive_index_path": str(DEFAULT_ARCHIVE_INDEX),
        "cold_archive": None,
        "build_dir_patterns": list(DEFAULT_BUILD_DIR_PATTERNS),
        "shareable_cache_patterns": list(DEFAULT_SHAREABLE_CACHE_PATTERNS),
        "version_series_patterns": list(DEFAULT_VERSION_SERIES_PATTERNS),
        "thresholds": {
            "recent_activity_minutes": 60,
            "idle_build_days": 7,
            "salvage_ttl_days": 14,
            "duplicate_cache_threshold_bytes": 256 * 1024 * 1024,
            "oversized_build_threshold_bytes": 10 * 1024 * 1024 * 1024,
            "min_free_gib": 100,
            "min_free_percent": 15,
            "max_daily_growth_gib": 25,
            "max_stale_worktrees": 5,
            "alert_quiet_hours": 6,
        },
        "watch": {
            "min_free_gib": 100,
            "min_free_percent": 15,
            "max_daily_growth_gib": 25,
            "max_stale_worktrees": 5,
            "quiet_window_hours": 6,
            "interval_seconds": DEFAULT_WATCH_INTERVAL_SECONDS,
            "state_path": str(DEFAULT_WATCH_STATE),
        },
    }


def _expect_str_list(data: dict[str, Any], key: str, config_path: Path, default: list[str] | None = None) -> list[str]:
    if key not in data:
        return list(default) if default is not None else []
    val = data[key]
    if not isinstance(val, list) or not all(isinstance(item, str) and item.strip() for item in val):
        raise ConfigError(
            "invalid_config",
            f"Field '{key}' must be a list of non-empty strings.",
            config_path=config_path,
        )
    return list(val)


def _expect_nonneg_int(
    data: dict[str, Any],
    key: str,
    default: int,
    config_path: Path,
) -> int:
    if key not in data or data[key] is None:
        return default
    val = data[key]
    if isinstance(val, bool) or not isinstance(val, int) or val < 0:
        raise ConfigError(
            "invalid_config",
            f"Field '{key}' must be a non-negative integer.",
            config_path=config_path,
        )
    return val


def _expect_nonneg_float(
    data: dict[str, Any],
    key: str,
    default: float,
    config_path: Path,
) -> float:
    if key not in data or data[key] is None:
        return default
    val = data[key]
    if isinstance(val, bool) or not isinstance(val, (int, float)) or val < 0:
        raise ConfigError(
            "invalid_config",
            f"Field '{key}' must be a non-negative number.",
            config_path=config_path,
        )
    return float(val)


def _parse_bounded_caches(raw_list: Any, base_dir: Path, config_path: Path) -> tuple[BoundedCacheRule, ...]:
    if raw_list is None:
        return ()
    if not isinstance(raw_list, list):
        raise ConfigError(
            "invalid_config",
            "Field 'bounded_caches' must be a list of cache rule objects.",
            config_path=config_path,
        )
    rules: list[BoundedCacheRule] = []
    for idx, entry in enumerate(raw_list):
        if not isinstance(entry, dict):
            raise ConfigError(
                "invalid_config",
                f"bounded_caches[{idx}] must be an object.",
                config_path=config_path,
            )
        name = entry.get("name")
        raw_path = entry.get("path")
        if not isinstance(name, str) or not name.strip() or not isinstance(raw_path, str) or not raw_path.strip():
            raise ConfigError(
                "invalid_config",
                f"bounded_caches[{idx}] requires non-empty string 'name' and 'path'.",
                config_path=config_path,
            )
        tool = entry.get("tool")
        if tool is not None and (not isinstance(tool, str) or not tool.strip()):
            raise ConfigError(
                "invalid_config",
                f"bounded_caches[{idx}].tool must be a non-empty string or null.",
                config_path=config_path,
            )
        budget = entry.get("budget_bytes")
        if budget is not None and (isinstance(budget, bool) or not isinstance(budget, int) or budget < 0):
            raise ConfigError(
                "invalid_config",
                f"bounded_caches[{idx}].budget_bytes must be a non-negative integer or null.",
                config_path=config_path,
            )
        rules.append(
            BoundedCacheRule(
                name=name.strip(),
                path=_safe_resolve(_expand_path(raw_path, base_dir)),
                tool=tool.strip() if isinstance(tool, str) else None,
                budget_bytes=budget,
            )
        )
    return tuple(rules)


def _parse_cold_archive(raw: Any, config_path: Path) -> ColdArchiveConfig | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise ConfigError(
            "invalid_config",
            "Field 'cold_archive' must be an object or null.",
            config_path=config_path,
        )
    if "password" in raw or "token" in raw or "secret" in raw:
        raise ConfigError(
            "invalid_config",
            "cold_archive must not store credentials; reuse existing OS or SSH authentication.",
            config_path=config_path,
        )
    raw_backend = raw.get("backend") if "backend" in raw else raw.get("type")
    backend_map = {
        "rsync-ssh": "rsync-ssh",
        "rsync_ssh": "rsync-ssh",
        "ssh-tar": "ssh-tar",
        "ssh_tar": "ssh-tar",
        "mounted-path": "mounted-path",
        "mounted_path": "mounted-path",
    }
    backend = backend_map.get(raw_backend) if isinstance(raw_backend, str) else None
    if backend is None:
        raise ConfigError(
            "invalid_config",
            "cold_archive.backend must be 'rsync-ssh', 'ssh-tar', or 'mounted-path'.",
            config_path=config_path,
        )
    target = raw.get("target")
    if target is None:
        if backend in ("rsync-ssh", "ssh-tar") and isinstance(raw.get("host"), str) and isinstance(raw.get("remote_root"), str):
            host = raw["host"].strip()
            rroot = raw["remote_root"].strip()
            if host and rroot:
                target = f"{host}:{rroot}"
        elif backend == "mounted-path" and isinstance(raw.get("path"), str):
            target = raw["path"].strip()
    if not isinstance(target, str) or not target.strip():
        raise ConfigError(
            "invalid_config",
            "cold_archive.target must be a non-empty string.",
            config_path=config_path,
        )
    req_mount = raw.get("require_mountpoint", True)
    strip_default = raw.get("strip_builds_default", True)
    if not isinstance(req_mount, bool) or not isinstance(strip_default, bool):
        raise ConfigError(
            "invalid_config",
            "cold_archive boolean flags must be true or false.",
            config_path=config_path,
        )
    min_free = _expect_nonneg_int(raw, "min_free_bytes", 10 * 1024 * 1024 * 1024, config_path)
    ssh_opts = tuple(_expect_str_list(raw, "ssh_options", config_path, []))
    return ColdArchiveConfig(
        backend=backend,
        target=target.strip(),
        require_mountpoint=req_mount,
        strip_builds_default=strip_default,
        min_free_bytes=min_free,
        ssh_options=ssh_opts,
    )


def _parse_watch_config(
    raw: Any,
    *,
    thresholds: Thresholds,
    snapshot_dir: Path,
    base_dir: Path,
    config_path: Path,
) -> WatchConfig:
    default_state = _safe_resolve(snapshot_dir.parent / "watch-state.json")
    if raw is None:
        return WatchConfig(
            min_free_gib=thresholds.min_free_gib,
            min_free_percent=thresholds.min_free_percent,
            max_daily_growth_gib=thresholds.max_daily_growth_gib,
            max_stale_worktrees=thresholds.max_stale_worktrees,
            quiet_window_hours=thresholds.alert_quiet_hours,
            interval_seconds=DEFAULT_WATCH_INTERVAL_SECONDS,
            state_path=default_state,
            alerts_log_path=default_state.parent / "watch-alerts.jsonl",
            launchd_label=DEFAULT_LAUNCHD_LABEL,
        )
    if not isinstance(raw, dict):
        raise ConfigError("invalid_config", "Field 'watch' must be an object.", config_path=config_path)

    min_free_gib = _expect_nonneg_float(raw, "min_free_gib", thresholds.min_free_gib, config_path)
    min_free_percent = _expect_nonneg_float(raw, "min_free_percent", thresholds.min_free_percent, config_path)
    max_daily_growth_gib = _expect_nonneg_float(
        raw, "max_daily_growth_gib", thresholds.max_daily_growth_gib, config_path
    )
    max_stale_worktrees = _expect_nonneg_int(
        raw, "max_stale_worktrees", thresholds.max_stale_worktrees, config_path
    )
    if "quiet_window_hours" in raw and raw["quiet_window_hours"] is not None:
        quiet_window_hours = _expect_nonneg_float(
            raw, "quiet_window_hours", thresholds.alert_quiet_hours, config_path
        )
    else:
        quiet_window_hours = _expect_nonneg_float(
            raw, "alert_quiet_hours", thresholds.alert_quiet_hours, config_path
        )

    interval_seconds = _expect_nonneg_int(
        raw, "interval_seconds", DEFAULT_WATCH_INTERVAL_SECONDS, config_path
    )
    if interval_seconds < 1:
        raise ConfigError(
            "invalid_config",
            "Field 'watch.interval_seconds' must be a positive integer.",
            config_path=config_path,
        )

    raw_state = raw.get("state_path")
    if raw_state is None:
        state_path = default_state
    elif isinstance(raw_state, str) and raw_state.strip():
        state_path = _safe_resolve(_expand_path(raw_state, base_dir))
    else:
        raise ConfigError(
            "invalid_config",
            "Field 'watch.state_path' must be a non-empty string.",
            config_path=config_path,
        )

    raw_alerts = raw.get("alerts_log_path")
    if raw_alerts is None:
        alerts_log_path = state_path.parent / "watch-alerts.jsonl"
    elif isinstance(raw_alerts, str) and raw_alerts.strip():
        alerts_log_path = _safe_resolve(_expand_path(raw_alerts, base_dir))
    else:
        raise ConfigError(
            "invalid_config",
            "Field 'watch.alerts_log_path' must be a non-empty string.",
            config_path=config_path,
        )

    raw_label = raw.get("launchd_label", DEFAULT_LAUNCHD_LABEL)
    if not isinstance(raw_label, str) or not raw_label.strip():
        raise ConfigError(
            "invalid_config",
            "Field 'watch.launchd_label' must be a non-empty string.",
            config_path=config_path,
        )

    return WatchConfig(
        min_free_gib=min_free_gib,
        min_free_percent=min_free_percent,
        max_daily_growth_gib=max_daily_growth_gib,
        max_stale_worktrees=max_stale_worktrees,
        quiet_window_hours=quiet_window_hours,
        interval_seconds=interval_seconds,
        state_path=state_path,
        alerts_log_path=alerts_log_path,
        launchd_label=raw_label.strip(),
    )


def load_config(cli_config: str | Path | None = None) -> DiskHygieneConfig:
    config_path = resolve_config_path(cli_config)
    if not config_path.exists():
        raise ConfigError(
            "config_missing",
            f"Disk-hygiene config not found at {config_path}.",
            config_path=config_path,
            hint="Generate a starter config with: disk_hygiene.py init-config --dry-run (or --write PATH).",
        )
    if not config_path.is_file():
        raise ConfigError(
            "invalid_config",
            f"Disk-hygiene config path is not a regular file: {config_path}.",
            config_path=config_path,
        )
    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(
            "invalid_config",
            f"Failed to parse config JSON at {config_path}: {exc}",
            config_path=config_path,
        ) from exc

    if not isinstance(raw, dict):
        raise ConfigError(
            "invalid_config",
            "Config root must be a JSON object.",
            config_path=config_path,
        )
    schema = raw.get("schema")
    if schema != CONFIG_SCHEMA:
        raise ConfigError(
            "invalid_config",
            f"Unsupported or missing config schema {schema!r}; expected {CONFIG_SCHEMA!r}.",
            config_path=config_path,
        )

    base_dir = config_path.parent
    repo_roots = tuple(_safe_resolve(_expand_path(p, base_dir)) for p in _expect_str_list(raw, "repo_roots", config_path))
    worktree_roots = tuple(
        _safe_resolve(_expand_path(p, base_dir)) for p in _expect_str_list(raw, "worktree_roots", config_path)
    )
    agent_log_roots = tuple(
        _safe_resolve(_expand_path(p, base_dir)) for p in _expect_str_list(raw, "agent_log_roots", config_path)
    )
    staging_globs = tuple(os.path.expanduser(g) for g in _expect_str_list(raw, "staging_globs", config_path))
    historical_globs = tuple(os.path.expanduser(g) for g in _expect_str_list(raw, "historical_globs", config_path))
    protected_globs = tuple(os.path.expanduser(g) for g in _expect_str_list(raw, "protected_globs", config_path))
    bounded_caches = _parse_bounded_caches(raw.get("bounded_caches"), base_dir, config_path)
    cold_archive = _parse_cold_archive(raw.get("cold_archive"), config_path)

    salvage_raw = raw.get("salvage_root", str(DEFAULT_SALVAGE_ROOT))
    snapshot_raw = raw.get("snapshot_dir", str(DEFAULT_SNAPSHOT_DIR))
    archive_idx_raw = raw.get("archive_index_path", str(DEFAULT_ARCHIVE_INDEX))
    for field_name, val in (
        ("salvage_root", salvage_raw),
        ("snapshot_dir", snapshot_raw),
        ("archive_index_path", archive_idx_raw),
    ):
        if not isinstance(val, str) or not val.strip():
            raise ConfigError(
                "invalid_config",
                f"Field '{field_name}' must be a non-empty string.",
                config_path=config_path,
            )

    build_dir_patterns = tuple(_expect_str_list(raw, "build_dir_patterns", config_path, DEFAULT_BUILD_DIR_PATTERNS))
    shareable_cache_patterns = tuple(
        _expect_str_list(raw, "shareable_cache_patterns", config_path, DEFAULT_SHAREABLE_CACHE_PATTERNS)
    )
    version_series_patterns = tuple(
        _expect_str_list(raw, "version_series_patterns", config_path, DEFAULT_VERSION_SERIES_PATTERNS)
    )

    th_raw = raw.get("thresholds", {})
    if not isinstance(th_raw, dict):
        raise ConfigError("invalid_config", "Field 'thresholds' must be an object.", config_path=config_path)

    thresholds = Thresholds(
        recent_activity_minutes=_expect_nonneg_int(th_raw, "recent_activity_minutes", 60, config_path),
        idle_build_days=_expect_nonneg_int(th_raw, "idle_build_days", 7, config_path),
        salvage_ttl_days=_expect_nonneg_int(th_raw, "salvage_ttl_days", 14, config_path),
        duplicate_cache_threshold_bytes=_expect_nonneg_int(
            th_raw, "duplicate_cache_threshold_bytes", 256 * 1024 * 1024, config_path
        ),
        oversized_build_threshold_bytes=_expect_nonneg_int(
            th_raw, "oversized_build_threshold_bytes", 10 * 1024 * 1024 * 1024, config_path
        ),
        min_free_gib=_expect_nonneg_float(th_raw, "min_free_gib", 100.0, config_path),
        min_free_percent=_expect_nonneg_float(th_raw, "min_free_percent", 15.0, config_path),
        max_daily_growth_gib=_expect_nonneg_float(th_raw, "max_daily_growth_gib", 25.0, config_path),
        max_stale_worktrees=_expect_nonneg_int(th_raw, "max_stale_worktrees", 5, config_path),
        alert_quiet_hours=_expect_nonneg_float(th_raw, "alert_quiet_hours", 6.0, config_path),
    )

    resolved_snapshot_dir = _safe_resolve(_expand_path(snapshot_raw, base_dir))
    watch_cfg = _parse_watch_config(
        raw.get("watch"),
        thresholds=thresholds,
        snapshot_dir=resolved_snapshot_dir,
        base_dir=base_dir,
        config_path=config_path,
    )

    return DiskHygieneConfig(
        config_path=_safe_resolve(config_path),
        repo_roots=repo_roots,
        worktree_roots=worktree_roots,
        staging_globs=staging_globs,
        historical_globs=historical_globs,
        agent_log_roots=agent_log_roots,
        bounded_caches=bounded_caches,
        protected_globs=protected_globs,
        salvage_root=_safe_resolve(_expand_path(salvage_raw, base_dir)),
        snapshot_dir=resolved_snapshot_dir,
        archive_index_path=_safe_resolve(_expand_path(archive_idx_raw, base_dir)),
        cold_archive=cold_archive,
        build_dir_patterns=build_dir_patterns,
        shareable_cache_patterns=shareable_cache_patterns,
        version_series_patterns=version_series_patterns,
        thresholds=thresholds,
        watch=watch_cfg,
    )


def load_project_config(repo_root: Path) -> ProjectConfig | None:
    """Load optional <repo>/.mask/skill-config/disk-hygiene/project.json; fail closed if malformed."""
    cfg_path = repo_root / ".mask" / "skill-config" / "disk-hygiene" / "project.json"
    if not cfg_path.exists():
        return None
    if not cfg_path.is_file():
        raise ConfigError(
            "invalid_project_config",
            f"Project config path is not a regular file: {cfg_path}",
            config_path=cfg_path,
        )
    try:
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(
            "invalid_project_config",
            f"Malformed per-project config JSON at {cfg_path}: {exc}",
            config_path=cfg_path,
        ) from exc
    if not isinstance(raw, dict):
        raise ConfigError(
            "invalid_project_config",
            f"Per-project config root must be a JSON object: {cfg_path}",
            config_path=cfg_path,
        )
    schema = raw.get("schema")
    if schema != PROJECT_CONFIG_SCHEMA:
        raise ConfigError(
            "invalid_project_config",
            f"Unsupported or missing project config schema {schema!r}; expected {PROJECT_CONFIG_SCHEMA!r}.",
            config_path=cfg_path,
        )
    build_dirs = tuple(_expect_str_list(raw, "build_dirs", cfg_path))
    shareable = tuple(_expect_str_list(raw, "shareable_cache_patterns", cfg_path))
    series = tuple(_expect_str_list(raw, "version_series_patterns", cfg_path))
    dup_thresh = raw.get("duplicate_cache_threshold_bytes")
    if dup_thresh is not None and (isinstance(dup_thresh, bool) or not isinstance(dup_thresh, int) or dup_thresh < 0):
        raise ConfigError(
            "invalid_project_config",
            "duplicate_cache_threshold_bytes must be a non-negative integer.",
            config_path=cfg_path,
        )
    over_thresh = raw.get("oversized_build_threshold_bytes")
    if over_thresh is not None and (isinstance(over_thresh, bool) or not isinstance(over_thresh, int) or over_thresh < 0):
        raise ConfigError(
            "invalid_project_config",
            "oversized_build_threshold_bytes must be a non-negative integer.",
            config_path=cfg_path,
        )
    return ProjectConfig(
        repo_root=_safe_resolve(repo_root),
        source_path=_safe_resolve(cfg_path),
        build_dirs=build_dirs,
        shareable_cache_patterns=shareable,
        version_series_patterns=series,
        duplicate_cache_threshold_bytes=dup_thresh,
        oversized_build_threshold_bytes=over_thresh,
    )


def matches_any_glob(path: Path, globs: tuple[str, ...]) -> str | None:
    """Return the first matching glob pattern if path matches any pattern."""
    candidates = {str(path)}
    try:
        candidates.add(str(path.resolve()))
    except OSError:
        pass
    for pattern in globs:
        expanded = os.path.expanduser(pattern)
        for text in candidates:
            if fnmatch.fnmatch(text, expanded):
                return pattern
    return None
