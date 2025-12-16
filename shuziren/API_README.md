# 面部分析报告系统 - API版本

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements_api.txt
```

### 2. 配置数据库

创建 `.env` 文件：

```env
# PostgreSQL 数据库配置
CONTENT_DB_HOST=your_host
CONTENT_DB_USER=your_user
CONTENT_DB_PASSWORD=your_password
CONTENT_DB_NAME=your_database
CONTENT_DB_PORT=5432
```

### 3. 启动API服务器

```bash
python3 api_server.py
```

服务器将在 `http://localhost:5001` 启动

### 4. 启动前端服务器

```bash
cd shuziren
python3 -m http.server 8000
```

## 使用方式

### 从JSON文件加载（默认）

```
http://localhost:8000/report_renderer.html?id=22
```

### 从API加载

```
http://localhost:8000/report_renderer.html?source=api&id=22
```

## API端点

| 端点 | 方法 | 说明 | 参数 |
|------|------|------|------|
| `/api/reports` | GET | 获取所有报告列表 | `limit`, `offset`, `status` |
| `/api/report/<id>` | GET | 获取指定报告 | - |
| `/api/user/<user_id>/reports` | GET | 获取用户的所有报告 | - |
| `/health` | GET | 健康检查 | - |

### API使用示例

```bash
# 获取所有完成状态的报告
curl http://localhost:5001/api/reports?status=3&limit=10

# 获取指定报告
curl http://localhost:5001/api/report/22

# 获取指定用户的所有报告
curl http://localhost:5001/api/user/66/reports

# 健康检查
curl http://localhost:5001/health
```

## 前端页面参数

| 参数 | 值 | 说明 |
|------|-----|------|
| `id` | 数字 | 报告ID |
| `source` | `api` 或 `json` | 数据源（默认json） |

### 示例

```
# 使用JSON文件，查看报告ID=1
http://localhost:8000/report_renderer.html?id=1

# 使用API，查看报告ID=22
http://localhost:8000/report_renderer.html?source=api&id=22

# 使用JSON文件，默认第一个报告
http://localhost:8000/report_renderer.html
```

## 数据库表结构

```sql
CREATE TABLE tb_facial_report (
    id SERIAL PRIMARY KEY,
    user_id INT NOT NULL,
    organization_id INT NOT NULL,
    status INT NOT NULL,  -- 3=完成, 4=失败
    error_msg TEXT,
    title VARCHAR(255),
    front_photo_url TEXT,
    side_photo_url TEXT,
    report_content JSONB,  -- JSON格式的报告内容
    is_viewed BOOLEAN DEFAULT FALSE,
    is_deleted BOOLEAN DEFAULT FALSE,
    is_sample BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## 目录结构

```
shuziren/
├── api_server.py           # Flask API服务器
├── db_connect.py           # 数据库连接类
├── report_renderer.html    # 前端渲染页面
├── user_data.json          # JSON数据文件（备用）
├── requirements_api.txt    # Python依赖
├── .env                    # 环境变量配置
└── API_README.md          # 本文档
```

## 开发说明

### 添加新的API端点

在 `api_server.py` 中添加新的路由：

```python
@app.route('/api/your-endpoint', methods=['GET'])
def your_function():
    # 你的逻辑
    return jsonify({'data': 'result'})
```

### 修改前端数据加载

在 `report_renderer.html` 的 `loadAndRender` 函数中修改逻辑。

## 故障排查

### 1. 数据库连接失败

检查 `.env` 文件配置是否正确：
```bash
cat .env
```

### 2. API返回404

确认API服务器正在运行：
```bash
curl http://localhost:5001/health
```

### 3. CORS错误

确保 `flask-cors` 已安装并在 `api_server.py` 中启用。

## 性能优化建议

1. **数据库索引**：为常用查询字段添加索引
   ```sql
   CREATE INDEX idx_user_id ON tb_facial_report(user_id);
   CREATE INDEX idx_created_at ON tb_facial_report(created_at DESC);
   ```

2. **API缓存**：使用Redis缓存热门报告

3. **分页**：使用 `limit` 和 `offset` 参数分页加载

4. **CDN**：将静态资源和图片放到CDN

## 安全建议

1. 添加API认证（JWT Token）
2. 限制请求频率（Rate Limiting）
3. 输入验证和SQL注入防护
4. HTTPS加密传输

