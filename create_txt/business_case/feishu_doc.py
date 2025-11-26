import os
import time
import json
import mimetypes
import requests

# 飞书文档链接  https://tcnhjlh22d4e.feishu.cn/wiki/JR96wATKJirZmTkM24mcdTDCnlT?table=tblTHGadUYqJE97D&view=vewbn5dNIb

# ========== 基本配置 ==========
APP_ID = "cli_a8493207192b100c"        # 飞书开放平台应用 App ID
APP_SECRET = ""       # 飞书开放平台应用 Secret
APP_TOKEN = "JOffbEBGVaTV6Rsr2NWcQH7Vnwe"          # 多维表格 app_token
TABLE_ID = "tblTHGadUYqJE97D"             # 表格 table_id
VIEW_ID = "vewbn5dNIb"                    # 视图 view_id

TOKEN_FILE = "tenant_token_cache.json"

# ========== 获取/刷新 tenant_access_token ==========
def get_tenant_access_token():
    """获取 tenant_access_token（带缓存与过期检测）"""
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, "r", encoding="utf-8") as f:
            cache = json.load(f)
            if time.time() < cache.get("expire_time", 0):
                return cache["tenant_access_token"]

    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal/"
    payload = {"app_id": APP_ID, "app_secret": APP_SECRET}
    resp = requests.post(url, json=payload).json()
    if "tenant_access_token" not in resp:
        raise Exception(f"获取token失败: {resp}")

    token = resp["tenant_access_token"]
    expire_time = time.time() + resp["expire"] - 60  # 提前1分钟刷新
    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        json.dump({"tenant_access_token": token, "expire_time": expire_time}, f)

    return token

# ========== 上传图片文件 ==========
def upload_image(file_path: str) -> str:
    """
    上传图片到飞书服务器，返回 file_token
    支持 JPG/PNG 格式
    """
    token = get_tenant_access_token()
    url = "https://open.feishu.cn/open-apis/drive/v1/files/upload_all"
    headers = {"Authorization": f"Bearer {token}"}
    file_name = os.path.basename(file_path)
    file_size = os.path.getsize(file_path)
    mime_type, _ = mimetypes.guess_type(file_name)
    form_data = {
        "file_name": file_name,
        "parent_type": "bitable_image",  # 固定类型
        "parent_token": TABLE_ID,        # 对应表格 table_id
        "parent_node": APP_TOKEN,        # 固定节点
        "size": str(file_size),
    }

    with open(file_path, "rb") as f:
        files = {
            "file": (file_name, f, mime_type or "application/octet-stream"),
        }
        resp = requests.post(url, headers=headers, data=form_data, files=files).json()

    if resp.get("code", 0) != 0:
        raise Exception(f"上传失败: {resp}")
    file_token = resp["data"]["file_token"]
    print(f"✅ 图片上传成功: {file_path} → token={file_token}")
    return file_token

# ========== 写入表格 ==========
def write_bitable_record(fields: dict):
    """
    向飞书多维表格写入一行数据
    参数:
        fields: dict, 键为列名，值为内容或 file_token 列表
    """
    token = get_tenant_access_token()
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/{TABLE_ID}/records"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    payload = {"fields": fields}

    resp = requests.post(url, json=payload, headers=headers).json()
    if resp.get("code", 0) != 0:
        raise Exception(f"写入失败: {resp}")
    print("✅ 写入成功:", resp["data"]["record"]["fields"])


def update_bitable_record(record_id: str, fields: dict):
    """
    编辑指定 record_id 的记录  
    参数:
        record_id: str, 多维表格记录 ID
        fields: dict, 需要更新的列  https://open.feishu.cn/document/server-docs/docs/bitable-v1/app-table-field/list
        {
            "code": 0,
            "data": {
                "has_more": false,
                "items": [
                {
                    "field_id": "fldaOh1t8E",
                    "field_name": "编号",
                    "is_primary": true,
                    "property": null,
                    "type": 1,
                    "ui_type": "Text"
                },
                {
                    "field_id": "fldxkRNRqd",
                    "field_name": "模型",
                    "is_primary": false,
                    "property": null,
                    "type": 1,
                    "ui_type": "Text"
                },
                {
                    "field_id": "fldhUvmQCb",
                    "field_name": "年龄",
                    "is_primary": false,
                    "property": null,
                    "type": 1,
                    "ui_type": "Text"
                },
                {
                    "field_id": "fldCEir8ZD",
                    "field_name": "症状",
                    "is_primary": false,
                    "property": {
                    "options": []
                    },
                    "type": 4,
                    "ui_type": "MultiSelect"
                },
                {
                    "field_id": "fldVCz6yh8",
                    "field_name": "术前多角度",
                    "is_primary": false,
                    "property": null,
                    "type": 17,
                    "ui_type": "Attachment"
                },
                {
                    "field_id": "fldI17e4Zc",
                    "field_name": "术前正面",
                    "is_primary": false,
                    "property": null,
                    "type": 17,
                    "ui_type": "Attachment"
                },
                {
                    "field_id": "fld5KYmeUf",
                    "field_name": "术前侧面",
                    "is_primary": false,
                    "property": null,
                    "type": 17,
                    "ui_type": "Attachment"
                },
                {
                    "field_id": "fldW9XnTaH",
                    "field_name": "术前看脸",
                    "is_primary": false,
                    "property": null,
                    "type": 1,
                    "ui_type": "Text"
                },
                {
                    "field_id": "fldewJbCUp",
                    "field_name": "术后",
                    "is_primary": false,
                    "property": null,
                    "type": 1,
                    "ui_type": "Text"
                }
                ],
                "page_token": "fldewJbCUp",
                "total": 9
            },
            "msg": "success"
            }
    """
    if not record_id:
        raise ValueError("record_id 不能为空")
    token = get_tenant_access_token()
    url = (
        f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/"
        f"tables/{TABLE_ID}/records/{record_id}"
    )
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    payload = {"fields": fields}

    resp = requests.patch(url, json=payload, headers=headers).json()
    if resp.get("code", 0) != 0:
        raise Exception(f"更新失败: {resp}")
    print("✅ 更新成功:", resp["data"]["record"]["fields"])

if __name__ == "__main__":
    # 1. 上传图片
    image_token = upload_image("create_txt/business_case/huanzhe/20251111163528.png")

    # 2. 写入记录
    record_data = {
        "编号": "张三",
        "术前多角度": [{"file_token": image_token}],  # 图片字段需传 file_token 列表
        "术前正面": [{"file_token": image_token}],  # 图片字段需传 file_token 列表
        "术前侧面": [{"file_token": image_token}],  # 图片字段需传 file_token 列表
        "症状":['蜡黄', '颈部皱纹'],  # 多维表格多选字段
        "模型":"gpt",
    }
    write_bitable_record(record_data)
