import os
import time
import json
from pathlib import Path

import requests
from requests_toolbelt import MultipartEncoder
from glob import glob


def get_tenant_access_token(app_id: str | None = None,
                            app_secret: str | None = None,
                            cache_file: str | None = None) -> str:
    """获取 Feishu tenant_access_token（带本地缓存）。

    优先从环境变量读取 `FEISHU_APP_ID` 与 `FEISHU_APP_SECRET`，
    也可通过参数传入。会将 token 缓存在本地，避免频繁请求。

    Returns: tenant_access_token 字符串
    Raises: RuntimeError 当请求失败或参数缺失
    """
    # 先读已有环境变量或入参
    app_id = app_id or os.getenv("FEISHU_APP_ID")
    app_secret = app_secret or os.getenv("FEISHU_APP_SECRET")

    # 若缺失，尝试加载 .env（项目根、当前目录、用户主目录）
    if not app_id or not app_secret:
        env_candidates = [
            Path.cwd() / ".env",
            Path(__file__).resolve().parents[1] / ".env",
            Path.home() / ".env",
        ]
        loaded = False
        try:
            from dotenv import load_dotenv  # type: ignore

            for p in env_candidates:
                if p.exists():
                    load_dotenv(p, override=False)
                    loaded = True
                    break
        except Exception:
            # 兜底：简单解析 .env
            for p in env_candidates:
                if not p.exists():
                    continue
                try:
                    for line in p.read_text(encoding="utf-8").splitlines():
                        line = line.strip()
                        if not line or line.startswith("#"):
                            continue
                        if "=" not in line:
                            continue
                        k, v = line.split("=", 1)
                        k = k.strip()
                        v = v.strip().strip('"').strip("'")
                        if k and k not in os.environ:
                            os.environ[k] = v
                    loaded = True
                    break
                except Exception:
                    continue

        # 再次读取
        if not app_id:
            app_id = os.getenv("FEISHU_APP_ID")
        if not app_secret:
            app_secret = os.getenv("FEISHU_APP_SECRET")

    if not app_id or not app_secret:
        raise RuntimeError("缺少 app_id 或 app_secret（请在函数入参、环境变量 FEISHU_APP_ID/FEISHU_APP_SECRET，或 .env 文件中配置）")

    # 选择缓存文件位置
    if cache_file is None:
        cache_dir = Path.home() / ".cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        cache_path = cache_dir / "feishu_tenant_token.json"
    else:
        cache_path = Path(cache_file)
        cache_path.parent.mkdir(parents=True, exist_ok=True)

    # 尝试读取缓存（预留 5 分钟更新窗口）
    now = int(time.time())
    try:
        if cache_path.exists():
            data = json.loads(cache_path.read_text(encoding="utf-8"))
            token = data.get("tenant_access_token")
            expire = int(data.get("expire", 0))
            obtained_at = int(data.get("obtained_at", 0))
            if token and expire > 0 and (now < obtained_at + expire - 300):
                return token
    except Exception:
        # 忽略缓存读取异常，走网络请求刷新
        pass

    # 请求新的 token
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    headers = {"Content-Type": "application/json; charset=utf-8"}
    body = {"app_id": app_id, "app_secret": app_secret}

    resp = requests.post(url, headers=headers, json=body, timeout=10)
    try:
        payload = resp.json()
    except Exception:
        raise RuntimeError(f"获取 tenant_access_token 失败，HTTP {resp.status_code}: {resp.text}")

    if payload.get("code") != 0:
        raise RuntimeError(f"获取 tenant_access_token 失败：code={payload.get('code')} msg={payload.get('msg')}")

    token = payload.get("tenant_access_token")
    expire = int(payload.get("expire", 0))
    if not token:
        raise RuntimeError("返回数据缺少 tenant_access_token")

    # 写入缓存
    try:
        cache_path.write_text(
            json.dumps({
                "tenant_access_token": token,
                "expire": expire,
                "obtained_at": now
            }, ensure_ascii=False),
            encoding="utf-8",
        )
    except Exception:
        # 缓存失败不影响主流程
        pass

    return token


# 请注意使用时替换文件 path
def _guess_mime(file_path: str) -> str:
    ext = Path(file_path).suffix.lower()
    if ext == ".xlsx":
        return "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    if ext == ".xls":
        return "application/vnd.ms-excel"
    if ext == ".csv":
        return "text/csv"
    return "application/octet-stream"


def upload(file_path: str,
           file_name: str | None = None,
           app_id: str | None = None,
           app_secret: str | None = None) -> dict:
    """上传文件到飞书会话文件库。

    - file_path: 本地文件路径
    - file_name: 在飞书上展示的文件名，默认取本地文件名
    - app_id/app_secret: 可显式传入，也可通过环境变量提供

    Returns: 响应 JSON（dict）
    """
    url = "https://open.feishu.cn/open-apis/im/v1/files"

    if not file_name:
        file_name = os.path.basename(file_path)

    token = get_tenant_access_token(app_id=app_id, app_secret=app_secret)

    with open(file_path, 'rb') as f:
        form = {
            'file_type': 'stream',
            'file_name': file_name,
            'file': (file_name, f, _guess_mime(file_path))
        }
        multi_form = MultipartEncoder(form)
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': multi_form.content_type,
        }

        resp = requests.post(url, headers=headers, data=multi_form, timeout=30)
    # 打印日志 ID 便于排查
    if 'X-Tt-Logid' in resp.headers:
        print(resp.headers['X-Tt-Logid'])

    try:
        return resp.json()
    except Exception:
        return {"status_code": resp.status_code, "text": resp.text}


def upload_by_pattern(pattern: str = "activity_id_5*",
                      search_dir: str | None = None,
                      app_id: str | None = None,
                      app_secret: str | None = None) -> list[tuple[str, dict]]:
    """按通配符批量上传文件，返回 [(path, resp_json), ...]。

    - pattern: 如 "activity_id_5*"，会匹配 .xlsx/.xls/.csv 等
    - search_dir: 搜索目录，默认当前工作目录
    - app_id/app_secret: 可覆盖环境变量
    """
    base = Path(search_dir) if search_dir else Path.cwd()
    paths = []
    # 优先匹配常见表格后缀
    for suf in (".xlsx", ".xls", ".csv"):
        paths.extend(glob(str(base / f"{pattern}{suf}")))
    # 若一个都没找到，再尝试不限定后缀
    if not paths:
        paths = glob(str(base / pattern))

    results: list[tuple[str, dict]] = []
    for p in sorted(set(paths)):
        try:
            resp = upload(p, file_name=os.path.basename(p), app_id=app_id, app_secret=app_secret)
            results.append((p, resp))
        except Exception as e:
            results.append((p, {"error": str(e)}))
    return results


def upload_files(files: list[str],
                 app_id: str | None = None,
                 app_secret: str | None = None) -> list[tuple[str, dict]]:
    """按给定文件列表逐个上传，返回 [(path, resp_json), ...]。"""
    results: list[tuple[str, dict]] = []
    for p in files:
        if not os.path.isabs(p):
            p = os.path.abspath(p)
        if not os.path.exists(p):
            results.append((p, {"error": "file not found"}))
            continue
        try:
            resp = upload(p, file_name=os.path.basename(p), app_id=app_id, app_secret=app_secret)
            results.append((p, resp))
        except Exception as e:
            results.append((p, {"error": str(e)}))
    return results


def extract_file_key(resp: dict) -> str | None:
    """从飞书上传响应中尽可能提取 file_key。"""
    if not isinstance(resp, dict):
        return None
    data = resp.get("data")
    if isinstance(data, dict):
        if "file_key" in data:
            return data.get("file_key")
        file = data.get("file")
        if isinstance(file, dict):
            return file.get("file_key")
    return None


# 对外导出的方法名
__all__ = [
    "get_tenant_access_token",
    "upload",
    "upload_files",
    "upload_by_pattern",
    "extract_file_key",
]


def send_file_message(
    file_key: str,
    receive_id: str,
    *,
    receive_id_type: str = "chat_id",
    app_id: str | None = None,
    app_secret: str | None = None,
) -> dict:
    """将已上传文件（通过 file_key 标识）发送到指定会话。

    - receive_id_type: 可为 "chat_id" | "open_id" | "user_id" | "email"
    - receive_id: 对应类型的接收方标识
    返回：接口响应 JSON
    """
    token = get_tenant_access_token(app_id=app_id, app_secret=app_secret)
    url = f"https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type={receive_id_type}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=utf-8",
    }
    content_obj = {"file_key": file_key}
    body = {
        "receive_id": receive_id,
        "msg_type": "file",
        # 按文档要求，content 需要是 JSON 字符串
        "content": json.dumps(content_obj, ensure_ascii=False),
    }
    resp = requests.post(url, headers=headers, json=body, timeout=15)
    try:
        return resp.json()
    except Exception:
        return {"status_code": resp.status_code, "text": resp.text}


def upload_and_send(
    file_path: str,
    receive_id: str,
    *,
    receive_id_type: str = "chat_id",
    file_name: str | None = None,
    app_id: str | None = None,
    app_secret: str | None = None,
) -> dict:
    """上传本地文件并立即发送到指定会话。

    返回：{"file_key": str, "upload": <upload_resp>, "message": <send_resp>}。
    """
    up = upload(file_path, file_name=file_name, app_id=app_id, app_secret=app_secret)
    fk = extract_file_key(up)
    if not fk:
        return {"error": "upload_success_but_no_file_key", "upload": up}
    msg = send_file_message(fk, receive_id, receive_id_type=receive_id_type, app_id=app_id, app_secret=app_secret)
    return {"file_key": fk, "upload": up, "message": msg}


# 更新导出列表
__all__.extend(["send_file_message", "upload_and_send"])
