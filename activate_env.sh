#!/bin/bash
# 激活虚拟环境并执行命令
source venv/bin/activate
exec "$@"
