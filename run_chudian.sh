#!/bin/bash

# 激活虚拟环境
source .venv/bin/activate

# 安装所有必要的包
pip install openai pandas python-dotenv psycopg2-binary openpyxl

# 运行脚本
python create_txt/chudian.py