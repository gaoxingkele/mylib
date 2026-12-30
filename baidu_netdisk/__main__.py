"""CLI: python -m baidu_netdisk <ls|upload|download|mkdir|who|quota|login|pack> ..."""
from __future__ import annotations

import argparse
import json
import sys

from . import pcs
from .pack import pack_and_upload_by_month


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="baidu_netdisk", description="Baidu Netdisk helpers via BaiduPCS-Go")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ls = sub.add_parser("ls", help="list a remote directory")
    p_ls.add_argument("remote")

    p_up = sub.add_parser("upload", help="upload a local file/dir to a remote directory")
    p_up.add_argument("local")
    p_up.add_argument("remote_dir")
    p_up.add_argument("--policy", default="overwrite")

    p_dl = sub.add_parser("download", help="download a remote file/dir to a local directory")
    p_dl.add_argument("remote")
    p_dl.add_argument("local_dir")
    p_dl.add_argument("--mode", default="locate", choices=["locate", "pcs", "stream"])
    p_dl.add_argument("--no-overwrite", action="store_true")

    p_mk = sub.add_parser("mkdir", help="create a remote directory")
    p_mk.add_argument("remote")

    sub.add_parser("who", help="show the logged-in account")
    sub.add_parser("quota", help="show netdisk space usage")

    p_login = sub.add_parser("login", help="login with BDUSS (read from stdin, not argv)")
    p_login.add_argument("--stoken", default="")
    p_login.add_argument("--bduss", default="", help="prefer piping BDUSS via stdin")

    p_pack = sub.add_parser("pack", help="pack files by month and upload changed months")
    p_pack.add_argument("--src", required=True)
    p_pack.add_argument("--out", required=True)
    p_pack.add_argument("--remote", required=True)
    p_pack.add_argument("--state", required=True)
    p_pack.add_argument("--pattern", default="*.zip")
    p_pack.add_argument("--log-file", default="")
    p_pack.add_argument("--lock", default="")

    a = ap.parse_args(argv)
    if a.cmd == "ls":
        rows = pcs.ls(a.remote)
        for r in rows:
            print(f"{r['index']:>3}  {r['size']:>10}  {r['mtime']}  {r['name']}")
        return 0
    if a.cmd == "upload":
        ok, out = pcs.upload(a.local, a.remote_dir, policy=a.policy)
        print(out.strip()[-1000:])
        return 0 if ok else 1
    if a.cmd == "download":
        ok, out = pcs.download(a.remote, a.local_dir, overwrite=not a.no_overwrite, mode=a.mode)
        print(out.strip()[-1000:])
        return 0 if ok else 1
    if a.cmd == "mkdir":
        return 0 if pcs.mkdir(a.remote) else 1
    if a.cmd == "who":
        print(pcs.who())
        return 0
    if a.cmd == "quota":
        print(pcs.quota())
        return 0
    if a.cmd == "login":
        bduss = a.bduss or sys.stdin.readline().strip()
        if not bduss:
            print("no BDUSS given (pipe it on stdin or pass --bduss)", file=sys.stderr)
            return 2
        ok = pcs.login_bduss(bduss, a.stoken)
        print("login ok" if ok else "login failed")
        return 0 if ok else 1
    if a.cmd == "pack":
        st = pack_and_upload_by_month(
            a.src, a.out, a.remote, a.state, pattern=a.pattern,
            log_file=a.log_file or None, lock_path=a.lock or None,
        )
        print(json.dumps(st, ensure_ascii=False, indent=1))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
