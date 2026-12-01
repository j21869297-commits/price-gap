"""呼叫本機 `claude` CLI（非互動 `-p`），不接付費 API key。

- 用參數清單呼叫 subprocess（不用 shell=True），有逾時。
- 參數依 `claude --help`（2.1.316）確認過：
  -p / --output-format json / --model / --tools "" / --no-session-persistence /
  --system-prompt / --json-schema / --safe-mode
  `--safe-mode` 關掉使用者的 hooks、CLAUDE.md、外掛、MCP（登入方式照常），
  避免每次比對都跑 SessionStart hook，也避免把個人設定帶進 prompt。
  `--tools ""` 關掉所有工具：模型只讀我們給的標題，不能上網、不能讀檔。
- prompt 從 stdin 送（避免 Windows 命令列長度限制）。
- 回覆用 JSON Schema 驗證；格式錯會重試一次，再錯就記錯誤、回傳 None，不丟例外讓整批停下。
- 每次呼叫（含快取命中）記進 llm_calls 表；同樣的輸入＋模型＋prompt 版本有成功紀錄就直接用快取。
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from . import DATA_DIR
from .dates import utc_now


class ClaudeError(RuntimeError):
    pass


# ---------- 小型 JSON Schema 驗證（只支援這個專案用到的部分） ----------

def validate_schema(data: Any, schema: dict, path: str = "$") -> list[str]:
    errors: list[str] = []
    t = schema.get("type")
    type_ok = {
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
        "string": lambda v: isinstance(v, str),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "boolean": lambda v: isinstance(v, bool),
    }
    if t and not type_ok[t](data):
        return [f"{path}: 應為 {t}，收到 {type(data).__name__}"]
    if "enum" in schema and data not in schema["enum"]:
        errors.append(f"{path}: 值 {data!r} 不在 {schema['enum']}")
    if t == "string":
        if len(data) < schema.get("minLength", 0):
            errors.append(f"{path}: 字串太短")
        if "maxLength" in schema and len(data) > schema["maxLength"]:
            errors.append(f"{path}: 字串超過 {schema['maxLength']} 字")
    if t == "array":
        if len(data) < schema.get("minItems", 0):
            errors.append(f"{path}: 至少要 {schema['minItems']} 個")
        if "maxItems" in schema and len(data) > schema["maxItems"]:
            errors.append(f"{path}: 最多 {schema['maxItems']} 個")
        if "items" in schema:
            for i, v in enumerate(data):
                errors.extend(validate_schema(v, schema["items"], f"{path}[{i}]"))
    if t == "object":
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in data:
                errors.append(f"{path}: 缺少 {key}")
        if schema.get("additionalProperties") is False:
            for key in data:
                if key not in props:
                    errors.append(f"{path}: 多出欄位 {key}")
        for key, sub in props.items():
            if key in data:
                errors.extend(validate_schema(data[key], sub, f"{path}.{key}"))
    return errors


# ---------- 呼叫 ----------

Runner = Callable[..., subprocess.CompletedProcess]


@dataclass
class ClaudeSettings:
    model: str = "sonnet"
    timeout: float = 300.0
    exe: str | None = None
    cwd: Path | None = None  # 在一個空資料夾裡跑，不讓 claude 看到專案檔案

    def resolve_exe(self) -> str:
        exe = self.exe or shutil.which("claude")
        if not exe:
            raise ClaudeError("找不到 claude CLI（請確認已安裝並登入 Claude Code）")
        if exe.lower().endswith((".cmd", ".bat")):
            raise ClaudeError(f"claude 是批次檔（{exe}），需要 shell 才能執行；本程式不用 shell=True，請改用 claude.exe")
        return exe


def build_args(settings: ClaudeSettings, system_prompt: str, schema: dict) -> list[str]:
    return [
        settings.resolve_exe(),
        "-p",
        "--safe-mode",
        "--output-format", "json",
        "--model", settings.model,
        "--tools", "",
        "--no-session-persistence",
        "--system-prompt", system_prompt,
        "--json-schema", json.dumps(schema, ensure_ascii=False, separators=(",", ":")),
    ]


def _strip_fences(text: str) -> str:
    s = text.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1] if "\n" in s else ""
        if s.rstrip().endswith("```"):
            s = s.rstrip()[:-3]
    return s.strip()


def parse_cli_output(stdout: str) -> Any:
    """`--output-format json` 的外層 → 模型回的 JSON。"""
    try:
        outer = json.loads(stdout)
    except json.JSONDecodeError as e:
        raise ClaudeError(f"claude 輸出不是 JSON：{e}") from e
    if not isinstance(outer, dict):
        raise ClaudeError("claude 輸出格式不對（外層不是物件）")
    if outer.get("is_error"):
        raise ClaudeError(f"claude 回報錯誤：{str(outer.get('result') or outer.get('subtype'))[:300]}")
    if outer.get("structured_output") is not None:
        return outer["structured_output"]
    result = outer.get("result")
    if not isinstance(result, str):
        raise ClaudeError("claude 輸出沒有 result")
    try:
        return json.loads(_strip_fences(result))
    except json.JSONDecodeError as e:
        raise ClaudeError(f"模型回覆不是 JSON：{e}") from e


LLM_SCHEMA = """
CREATE TABLE IF NOT EXISTS llm_calls (
    id             INTEGER PRIMARY KEY,
    run_id         TEXT,
    kind           TEXT NOT NULL,          -- pair / compare
    input_hash     TEXT NOT NULL,
    model          TEXT NOT NULL,
    prompt_version TEXT NOT NULL,
    status         TEXT NOT NULL CHECK (status IN ('ok', 'error', 'cached')),
    attempts       INTEGER NOT NULL DEFAULT 0,
    error          TEXT,
    response_json  TEXT,
    started_at     TEXT NOT NULL,
    duration_ms    INTEGER
);
CREATE INDEX IF NOT EXISTS idx_llm_calls_hash ON llm_calls (input_hash, model, prompt_version, status);
"""


@dataclass
class CallResult:
    data: Any | None
    attempts: int
    errors: list[str] = field(default_factory=list)
    cached: bool = False

    @property
    def ok(self) -> bool:
        return self.data is not None


class ClaudeClient:
    def __init__(self, settings: ClaudeSettings | None = None, runner: Runner | None = None,
                 conn: sqlite3.Connection | None = None, run_id: str | None = None, use_cache: bool = True):
        self.settings = settings or ClaudeSettings()
        self.runner = runner
        self.conn = conn
        self.run_id = run_id
        self.use_cache = use_cache
        self.invocations = 0  # 真的啟動 claude 的次數（含重試）
        self.cache_hits = 0
        if conn is not None:
            conn.executescript(LLM_SCHEMA)

    def _cwd(self) -> Path:
        cwd = self.settings.cwd or (DATA_DIR / "claude-cwd")
        cwd.mkdir(parents=True, exist_ok=True)
        return cwd

    def _invoke(self, prompt: str, system_prompt: str, schema: dict) -> Any:
        args = build_args(self.settings, system_prompt, schema)
        self.invocations += 1
        try:
            run = self.runner or subprocess.run  # 執行時才取，測試 monkeypatch 才擋得到
            proc = run(args, input=prompt.encode("utf-8"), capture_output=True,
                               timeout=self.settings.timeout, cwd=str(self._cwd()), shell=False)
        except subprocess.TimeoutExpired as e:
            raise ClaudeError(f"claude 逾時（{self.settings.timeout:.0f} 秒）") from e
        except OSError as e:
            raise ClaudeError(f"無法啟動 claude：{e}") from e
        stdout = proc.stdout.decode("utf-8", "replace") if isinstance(proc.stdout, bytes) else (proc.stdout or "")
        if proc.returncode != 0 and not stdout.strip():
            stderr = proc.stderr.decode("utf-8", "replace") if isinstance(proc.stderr, bytes) else (proc.stderr or "")
            raise ClaudeError(f"claude 結束碼 {proc.returncode}：{stderr.strip()[:300]}")
        return parse_cli_output(stdout)

    def _cache_get(self, key: str, kind: str, prompt_version: str) -> Any | None:
        if self.conn is None or not self.use_cache:
            return None
        row = self.conn.execute(
            """SELECT response_json FROM llm_calls WHERE input_hash=? AND model=? AND prompt_version=?
               AND kind=? AND status='ok' ORDER BY id DESC LIMIT 1""",
            (key, self.settings.model, prompt_version, kind),
        ).fetchone()
        return json.loads(row[0]) if row else None

    def _log(self, kind: str, key: str, prompt_version: str, status: str, attempts: int,
             errors: list[str], data: Any, started: str, duration_ms: int) -> None:
        if self.conn is None:
            return
        self.conn.execute(
            """INSERT INTO llm_calls (run_id, kind, input_hash, model, prompt_version, status, attempts,
                   error, response_json, started_at, duration_ms) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (self.run_id, kind, key, self.settings.model, prompt_version, status, attempts,
             " | ".join(errors) or None, json.dumps(data, ensure_ascii=False) if data is not None else None,
             started, duration_ms),
        )
        self.conn.commit()

    def ask(self, *, kind: str, prompt: str, system_prompt: str, schema: dict, prompt_version: str,
            extra_validate: Callable[[Any], list[str]] | None = None, max_attempts: int = 2) -> CallResult:
        """送一次（格式錯重試到 max_attempts 次）。不丟例外，失敗時 data=None、errors 有原因。

        不可送 claude 的來源由組 prompt 的地方（pair.build_pair_prompt、compare.compare_payload）用
        policy.assert_items_allowed 檢查；這裡只負責送出與驗證。
        """
        key = hashlib.sha256(f"{kind}\n{system_prompt}\n{prompt}".encode("utf-8")).hexdigest()
        started = utc_now()
        t0 = time.monotonic()

        cached = self._cache_get(key, kind, prompt_version)
        if cached is not None:
            self.cache_hits += 1
            self._log(kind, key, prompt_version, "cached", 0, [], cached, started, 0)
            return CallResult(data=cached, attempts=0, cached=True)

        errors: list[str] = []
        current = prompt
        for attempt in range(1, max_attempts + 1):
            try:
                data = self._invoke(current, system_prompt, schema)
                problems = validate_schema(data, schema)
                if not problems and extra_validate is not None:
                    problems = extra_validate(data)
                if not problems:
                    self._log(kind, key, prompt_version, "ok", attempt, errors, data, started,
                              int((time.monotonic() - t0) * 1000))
                    return CallResult(data=data, attempts=attempt, errors=errors)
                msg = "；".join(problems[:5])
            except ClaudeError as e:
                msg = str(e)
            errors.append(f"第 {attempt} 次：{msg}")
            current = (prompt + "\n\n（上一次的回覆有問題：" + msg[:400]
                       + "。請修正，只回傳符合 JSON Schema 的 JSON，不要加說明文字。）")
        self._log(kind, key, prompt_version, "error", max_attempts, errors, None, started,
                  int((time.monotonic() - t0) * 1000))
        return CallResult(data=None, attempts=max_attempts, errors=errors)
