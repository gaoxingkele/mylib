"""Baidu Netdisk (百度网盘) upload/download helpers built on BaiduPCS-Go.

Public API:
    from baidu_netdisk import find_pcs, run_pcs, login_bduss, ls, mkdir, upload, download

    # or the generic "pack files by month then upload" helper:
    from baidu_netdisk.pack import pack_and_upload_by_month

Credentials (BDUSS/STOKEN) are stored only by BaiduPCS-Go under
``%APPDATA%\\BaiduPCS-Go`` — never put them in this repository.
"""
from __future__ import annotations

from .pcs import (
    PCS_CANDIDATES,
    download,
    find_pcs,
    login_bduss,
    ls,
    mkdir,
    quota,
    run_pcs,
    upload,
    who,
)
from .pack import pack_and_upload_by_month, pack_month

__all__ = [
    "PCS_CANDIDATES",
    "download",
    "find_pcs",
    "login_bduss",
    "ls",
    "mkdir",
    "pack_and_upload_by_month",
    "pack_month",
    "quota",
    "run_pcs",
    "upload",
    "who",
]
