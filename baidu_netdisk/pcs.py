"""Thin wrapper around the ``BaiduPCS-Go`` CLI (qjfoidnh/BaiduPCS-Go v4).

Why BaiduPCS-Go (instead of ``bypy``): it exposes the *whole* netdisk with a
BDUSS cookie — ``bypy``'s OAuth app is sandboxed to ``/apps/bypy`` and returns
error 31064 for other folders.  BaiduPCS-Go keeps its login state in
``%APPDATA%\\BaiduPCS-Go``; no credential ever needs to live in a repo.

Commands used here::

    BaiduPCS-Go login -bduss=<BDUSS> [-stoken=<STOKEN>]
    BaiduPCS-Go ls <dir>
    BaiduPCS-Go mkdir <dir>
    BaiduPCS-Go upload [--policy overwrite] <local file/dir> <remote dir>
    BaiduPCS-Go download [--ow] [--mode locate|pcs|stream] [--saveto <dir>] <remote path>

Note for Git Bash / MSYS users: the shell rewrites ``/重要文档`` into a Windows
path before the exe sees it. Prefix the command with ``MSYS_NO_PATHCONV=1``
(e.g. ``MSYS_NO_PATHCONV=1 BaiduPCS-Go.exe ls /重要文档``). Python's
subprocess is unaffected.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

#: Known install locations on this machine; override with env BAIDUPCS_GO_EXE.
PCS_CANDIDATES = [
    Path(r"C:\tools\BaiduPCS-Go\BaiduPCS-Go-v4.0.2-windows-x64\BaiduPCS-Go.exe"),
    Path(r"C:\tools\BaiduPCS-Go\BaiduPCS-Go.exe"),
]
DOWNLOAD_URL = "https://github.com/qjfoidnh/BaiduPCS-Go/releases"
DEFAULT_TIMEOUT = 10800  # 3h — large uploads are slow
UPLOAD_OK_TEXT = "上传文件成功"


def find_pcs() -> Path | None:
    """Locate the BaiduPCS-Go executable (env override, known paths, PATH)."""
    env_exe = os.environ.get("BAIDUPCS_GO_EXE")
    candidates = ([Path(env_exe)] if env_exe else []) + PCS_CANDIDATES
    for p in candidates:
        if p.is_file():
            return p
    for name in ("BaiduPCS-Go", "BaiduPCS-Go.exe"):
        w = shutil.which(name)
        if w:
            return Path(w)
    return None


def _decode(raw: bytes) -> str:
    """BaiduPCS-Go prints tables/who in the Windows ANSI code page (GBK) when
    stdout is a pipe; some messages are UTF-8. Try UTF-8 first, then GBK."""
    if not raw:
        return ""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("gbk", errors="replace")


def run_pcs(args: list[str], *, pcs: str | Path | None = None,
            timeout: int = DEFAULT_TIMEOUT, cwd: str | Path | None = None) -> subprocess.CompletedProcess:
    """Run ``BaiduPCS-Go`` with ``args``; returns CompletedProcess with decoded stdout/stderr.

    Runs with cwd = exe's directory by default (BaiduPCS-Go resolves its
    config relative to the exe/cwd on some builds).
    """
    exe = Path(pcs) if pcs else find_pcs()
    if exe is None or not Path(exe).is_file():
        raise FileNotFoundError(
            f"BaiduPCS-Go.exe not found; download from {DOWNLOAD_URL} "
            f"or set BAIDUPCS_GO_EXE"
        )
    exe = Path(exe)
    r = subprocess.run(
        [str(exe), *args],
        capture_output=True,
        timeout=timeout, cwd=str(cwd or exe.parent),
    )
    return subprocess.CompletedProcess(
        r.args, r.returncode, _decode(r.stdout), _decode(r.stderr)
    )


def login_bduss(bduss: str, stoken: str = "", *, pcs: str | Path | None = None) -> bool:
    """Log BaiduPCS-Go in with a BDUSS cookie (and optional STOKEN)."""
    args = ["login", f"-bduss={bduss.strip()}"]
    if stoken:
        args.append(f"-stoken={stoken.strip()}")
    r = run_pcs(args, pcs=pcs, timeout=120)
    return r.returncode == 0


def who(*, pcs: str | Path | None = None) -> str:
    """Return the raw ``who`` output (current logged-in account)."""
    return (run_pcs(["who"], pcs=pcs, timeout=120).stdout or "").strip()


def quota(*, pcs: str | Path | None = None) -> str:
    """Return the raw ``quota`` output (netdisk space usage)."""
    return (run_pcs(["quota"], pcs=pcs, timeout=120).stdout or "").strip()


def ls(remote: str, *, pcs: str | Path | None = None) -> list[dict]:
    """List a remote directory.  Returns rows:
    ``{"index", "size", "mtime", "name"}`` (dirs are included with their name)."""
    r = run_pcs(["ls", remote], pcs=pcs, timeout=180)
    out = r.stdout or ""
    if r.returncode != 0 and not out.strip():
        raise RuntimeError(f"ls failed rc={r.returncode}: {(r.stderr or '')[-300:]}")
    rows: list[dict] = []
    pat = re.compile(r"^\s*(\d+)\s+(\S+)\s+(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s+(.+?)\s*$")
    for ln in out.splitlines():
        m = pat.match(ln)
        if m:
            rows.append({"index": int(m.group(1)), "size": m.group(2),
                         "mtime": m.group(3), "name": m.group(4)})
    return rows


def mkdir(remote: str, *, pcs: str | Path | None = None) -> bool:
    r = run_pcs(["mkdir", remote], pcs=pcs, timeout=120)
    return r.returncode == 0


def upload(local: str | Path, remote_dir: str, *, policy: str = "overwrite",
           pcs: str | Path | None = None, timeout: int = DEFAULT_TIMEOUT) -> tuple[bool, str]:
    """Upload a local file/dir to ``remote_dir``.  Returns ``(ok, combined_output)``.

    ``policy`` maps to BaiduPCS-Go's ``--policy`` (``overwrite`` / ``skip`` /
    ``rsync`` / ``newcopy``).  Ok requires rc==0 and the "上传文件成功" marker.
    """
    local_s = str(Path(local)).replace("\\", "/")
    args = ["upload"]
    if policy:
        args += ["--policy", policy]
    args += [local_s, remote_dir]
    r = run_pcs(args, pcs=pcs, timeout=timeout)
    out = (r.stdout or "") + (r.stderr or "")
    return (r.returncode == 0 and UPLOAD_OK_TEXT in (r.stdout or "")), out


def download(remote: str, local_dir: str | Path, *, overwrite: bool = True,
             mode: str = "locate", pcs: str | Path | None = None,
             timeout: int = DEFAULT_TIMEOUT) -> tuple[bool, str]:
    """Download a remote file/dir into ``local_dir``.  Returns ``(ok, output)``.

    ``mode`` is BaiduPCS-Go's download mode (``locate`` default; try ``pcs`` if
    you get "user is not authorized").  Files land in ``local_dir`` (``--saveto``).
    """
    local_dir = Path(local_dir)
    local_dir.mkdir(parents=True, exist_ok=True)
    args = ["download"]
    if overwrite:
        args.append("--ow")
    if mode:
        args += ["--mode", mode]
    args += ["--saveto", str(local_dir).replace("\\", "/"), remote]
    r = run_pcs(args, pcs=pcs, timeout=timeout)
    out = (r.stdout or "") + (r.stderr or "")
    return r.returncode == 0, out
