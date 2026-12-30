# baidu_netdisk — 百度网盘上传 / 下载（BaiduPCS-Go 封装）

跨项目复用的百度网盘命令行能力：**整盘**上传、下载、列目录、建目录，以及“按月打包 + 增量上传”的通用工具。
底层是 [BaiduPCS-Go v4](https://github.com/qjfoidnh/BaiduPCS-Go)（Go 编写，BDUSS 登录，可访问网盘任意目录）。

> 来源：2026-12 从 zhuanlirongqi 专利数据同步流水线抽出（原脚本 `scripts/monthly_pack_upload.py`、`run_baidu_sync.ps1` 等）。

## 为什么不用 bypy

bypy 的 OAuth 应用被限制在 `/apps/bypy` 沙盒里，访问 `/重要文档` 等目录会报 `31064 file is not authorized`；
BaiduPCS-Go 用 BDUSS 登录后可操作整个网盘，也支持秒传/分片上传和断点续传下载。

## 安装 BaiduPCS-Go

1. 从 <https://github.com/qjfoidnh/BaiduPCS-Go/releases> 下载 Windows amd64 包（本机用过 `v4.0.2`），解压到
   `C:\tools\BaiduPCS-Go\BaiduPCS-Go-v4.0.2-windows-x64\BaiduPCS-Go.exe`（`pcs.py` 会在这里找；也可设环境变量 `BAIDUPCS_GO_EXE`）。
2. GitHub 直连不通时，用带本机代理的下载方式（aria2c `--all-proxy=http://127.0.0.1:17890`，见 `../download_tools/`）。

## 登录（BDUSS）

BDUSS 是敏感凭证，**只保存在本机 `%APPDATA%\BaiduPCS-Go`，禁止写入仓库或聊天记录**。
获取：浏览器登录百度网盘 → F12 → Application/Network → Cookies → 复制 `BDUSS` 值。然后：

```powershell
# 不要把 BDUSS 写在命令行历史里，从标准输入传入
Get-Content .\bduss.txt | python -m baidu_netdisk login
# 或直接调用 exe
BaiduPCS-Go.exe login -bduss=<BDUSS>
BaiduPCS-Go.exe who          # 确认已登录账号
```

## Python API

```python
import sys
sys.path.insert(0, r"<mylib 根目录>")
from baidu_netdisk import ls, mkdir, upload, download, find_pcs, who, quota

print(find_pcs())
print(who())
rows = ls("/重要文档/专利数据库")            # [{"index","size","mtime","name"}, ...]
ok, out = upload(r"C:\data\2026-11.zip", "/重要文档/专利数据库")      # 默认 --policy overwrite
ok, out = download("/重要文档/专利数据库/2026-11.zip", r"C:\data\dl", mode="locate")
mkdir("/重要文档/新目录")
```

- `upload(local, remote_dir, policy="overwrite")` → `(ok, output)`，成功判据 rc==0 且输出含 `上传文件成功`。
- `download(remote, local_dir, overwrite=True, mode="locate")` → `(ok, output)`；`locate` 报 `user is not authorized` 时改 `mode="pcs"`。
- `ls(remote)`、`mkdir(remote)`、`who()`、`quota()`、`login_bduss(bduss, stoken="")`。

## 命令行

```powershell
python -m baidu_netdisk ls /重要文档/专利数据库
python -m baidu_netdisk upload C:/data/2026-11.zip /重要文档/专利数据库
python -m baidu_netdisk download /重要文档/专利数据库/2026-11.zip C:/data/dl
python -m baidu_netdisk mkdir /重要文档/新目录
python -m baidu_netdisk who
```

Git Bash / MSYS 下**直接调用 exe** 时务必加 `MSYS_NO_PATHCONV=1`，否则 `/重要文档/...` 会被 MSYS 改写成 `C:/Program Files/Git/...`：

```bash
MSYS_NO_PATHCONV=1 /c/tools/BaiduPCS-Go/BaiduPCS-Go-v4.0.2-windows-x64/BaiduPCS-Go.exe ls /重要文档/专利数据库
```

（经 Python `subprocess` 调用不受影响。）

## 按月打包上传（`baidu_netdisk.pack`）

场景：某个处理目录里不断产出 `<YYYYMMDD>_*.zip`，希望每月打成一个包传到网盘某个目录，且只传有变化的月份。

```python
from baidu_netdisk.pack import pack_and_upload_by_month

pack_and_upload_by_month(
    src_dir=r"C:\data\processed",
    out_dir=r"C:\data\monthly",
    remote="/重要文档/专利数据库",
    state_path=r"C:\data\monthly_upload_state.json",
    pattern="*.zip",
    is_ready=lambda mm, files: mm != "2026-12",   # 可选：仍在产出的月份跳过
    log_file=r"C:\data\monthly_upload.log",
)
```

行为：

- 月份名取文件名前 6 位 `YYYYMM` → `YYYY-MM`；打包为 `<out_dir>/<YYYY-MM>.zip`（`ZIP_STORED`，不重压缩，秒级完成）。
- 状态文件记 `{月份: {"sig": "文件数:总字节", "file_count", "bytes", "uploaded_at"}}`；签名不变且本地包存在则跳过；签名变化则重打包并 `--policy overwrite` 覆盖上传。
- 可选 `lock_path` 防重入（默认禁用，锁超过 `lock_age_min` 分钟视为过期）；`is_ready(month, files)` 返回 False 时跳过该月（等它产出完整后再传）。
- 命令行：`python -m baidu_netdisk pack --src DIR --out DIR --remote /重要文档/专利数据库 --state state.json --log-file pack.log`

## 注意事项

- 分片上传后服务器记录的 md5 可能不准（BaiduPCS-Go 官方说明：文件完整性不受影响，可用 `fixmd5` 尝试修复）。
- 大文件上传/下载耗时较长：`upload()`/`download()` 默认 timeout 10800 秒，可传 `timeout=`。
- 百度网盘单次上传并发过多可能偶发 `获取用户uk错误, 请确保登录信息包含了STOKEN`；串行重试即可。
- 本仓库不保存任何 BDUSS / STOKEN / cookie；请勿把 `%APPDATA%\BaiduPCS-Go` 或登录脚本输出提交上来。
