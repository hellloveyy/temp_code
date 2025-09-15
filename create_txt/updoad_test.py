from pathlib import Path
import os
import sys

# 允许作为脚本直接运行：确保包导入可用
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from create_txt.upload_feishu import upload, extract_file_key  # type: ignore


def main():
    # 目标文件在项目根目录
    file_path = ROOT / "activity_id_19_北京崇塑医疗美容诊所.xlsx"
    if not file_path.exists():
        print(f"文件不存在: {file_path}")
        return

    try:
        resp = upload(str(file_path))
        print("原始响应:", resp)
        fk = extract_file_key(resp)
        print("file_key:", fk)
    except Exception as e:
        print("上传失败:", e)


if __name__ == "__main__":
    # 可选：也可以在此设置环境变量，以避免在外部设置
    # os.environ["FEISHU_APP_ID"] = "your_app_id"
    # os.environ["FEISHU_APP_SECRET"] = "your_app_secret"
    main()
