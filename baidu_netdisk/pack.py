"""Pack files by month and upload them to Baidu Netdisk incrementally.

Pattern (extracted from the zhuanlirongqi CNIPA-sync pipeline, 2026-12):

  * source files are named ``<YYYYMMDD>_<...>.zip`` (or anything whose first
    6 characters are ``YYYYMM``); the month key is ``YYYY-MM``;
  * a month is rebuilt as ``<out_dir>/<YYYY-MM>.zip`` (``ZIP_STORED`` — fast,
    no recompression) only when its signature ``"{count}:{sum_of_bytes}"``
    changed since the last successful upload;
  * the zip is uploaded with BaiduPCS-Go ``upload --policy overwrite`` to
    ``remote`` and the state JSON is updated on success;
  * an optional ``is_ready(month, files)`` callback lets the caller skip
    months that are still being produced (e.g. the pipeline is mid-month).

Usage::

    from baidu_netdisk.pack import pack_and_upload_by_month

    pack_and_upload_by_month(
        src_dir=r"C:\\data\\processed",
        out_dir=r"C:\\data\\monthly",
        remote="/重要文档/专利数据库",
        state_path=r"C:\\data\\monthly_upload_state.json",
        is_ready=lambda mm, files: mm != "2026-12",
    )
"""
from __future__ import annotations

import json
import time
import zipfile
from datetime import datetime
from pathlib import Path

from .pcs import upload as pcs_upload


def _log(msg: str, log_file: Path | None) -> None:
    line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    if log_file is not None:
        try:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            with open(log_file, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except Exception:
            pass


def pack_month(files: list[Path], out_zip: Path) -> Path:
    """Build ``out_zip`` (ZIP_STORED) from ``files`` atomically (tmp + replace)."""
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_zip.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED) as zf:
        for f in files:
            zf.write(f, arcname=f.name)
    tmp.replace(out_zip)
    return out_zip


def _month_of(p: Path) -> str:
    n = p.name
    return f"{n[:4]}-{n[4:6]}" if len(n) >= 6 and n[:6].isdigit() else "unknown"


def pack_and_upload_by_month(
    src_dir: str | Path,
    out_dir: str | Path,
    remote: str,
    state_path: str | Path,
    *,
    pattern: str = "*.zip",
    month_of=None,
    is_ready=None,
    policy: str = "overwrite",
    lock_path: str | Path | None = None,
    lock_age_min: int = 180,
    log_file: str | Path | None = None,
    pcs=None,
) -> dict:
    """Pack source files by month and upload changed months to ``remote``.

    Returns the updated state dict ``{month: {"sig", "file_count", "bytes",
    "uploaded_at", ...}}``.  ``is_ready(month, files) -> bool`` may return
    False to skip a month that is still changing.
    """
    src_dir = Path(src_dir)
    out_dir = Path(out_dir)
    state_path = Path(state_path)
    log_file = Path(log_file) if log_file else None
    lock = Path(lock_path) if lock_path else None

    if lock is not None and lock.is_file():
        age = (time.time() - lock.stat().st_mtime) / 60
        if age < lock_age_min:
            _log(f"skip: lock {lock.name} age {age:.0f} min < {lock_age_min}", log_file)
            return {}
    if lock is not None:
        lock.parent.mkdir(parents=True, exist_ok=True)
        lock.write_text(datetime.now().isoformat(), encoding="utf-8")
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        state: dict = {}
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
        except Exception:
            state = {}

        month_of = month_of or _month_of
        by: dict[str, list[Path]] = {}
        for p in sorted(src_dir.glob(pattern)):
            if p.is_file():
                by.setdefault(month_of(p), []).append(p)

        for mm, files in sorted(by.items()):
            if is_ready is not None and not is_ready(mm, files):
                _log(f"skip {mm}: not ready (still in progress)", log_file)
                continue
            n = len(files)
            total = sum(f.stat().st_size for f in files)
            sig = f"{n}:{total}"
            out_zip = out_dir / f"{mm}.zip"
            if state.get(mm, {}).get("sig") == sig and out_zip.is_file():
                continue
            _log(f"building {out_zip.name}: {n} files, {total/1e6:.1f} MB", log_file)
            pack_month(files, out_zip)
            _log(f"uploading {out_zip.name} ({out_zip.stat().st_size/1e6:.1f} MB) -> {remote}/", log_file)
            ok, out = pcs_upload(out_zip, remote, policy=policy, pcs=pcs)
            if ok:
                state[mm] = {"sig": sig, "file_count": n, "bytes": total,
                             "uploaded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
                state_path.parent.mkdir(parents=True, exist_ok=True)
                state_path.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
                _log(f"upload {out_zip.name} OK", log_file)
            else:
                _log(f"upload {out_zip.name} FAILED: {out[-300:]!r}", log_file)
        _log("pack/upload check done", log_file)
        return state
    finally:
        if lock is not None:
            try:
                lock.unlink()
            except Exception:
                pass
