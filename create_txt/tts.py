import sys
from pathlib import Path
from openai import OpenAI
import http.client
import json
import random
import os
import time
import mimetypes
from codecs import encode
try:
    from db_connect import PostgresDB  # 同目录文件
except ModuleNotFoundError:
    # 兼容从仓库根目录运行，加载 create_txt/db_connect.py
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from db_connect import PostgresDB
from model_config import Config_model


# 根据百科或者文字生成播客音频
