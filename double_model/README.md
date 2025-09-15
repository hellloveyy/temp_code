# 双模型工作流程 (Double Model Workflow)

这是一个基于LLM的智能客服工作流程系统，专门为医美咨询场景设计。系统能够自动识别用户意图，并根据不同意图调用相应的处理流程。现已集成OpenRouter API，支持多种AI模型的统一调用。

## 🎯 主要功能

### 1. 意图分类识别
系统能够自动识别以下五种用户意图：
- **无需回复**：简单确认、问候等无需详细回复的内容；或者对于用户问题的意图不明确
- **咨询效果或者案例**：用户咨询产品案例或者咨询治疗完之后的对比效果；示例问题："这个效果怎么样"，"有没有案例看看"，"治疗完之后自然么"等
- **活动规则**：用户咨询相关活动规则
- **百科知识**：用户咨询产品相关的专业知识，包括产品类别、注册证号、生产企业、产品规格、产品成分、产品原理、产品功效/适应症、同类产品、产品差异、疼痛管理、正品验真、产品合规性、产品操作时长、适用人群、操作前后注意事项、正常反应说明、使用频率、间隔周期等
- **照片咨询**：用户发送照片并询问相关问题

### 2. 产品识别
能够从用户问题中提取咨询的具体产品信息。

### 3. 双模型回复生成
对于百科知识类咨询，系统采用双模型架构：
1. **专业知识LLM**：生成准确、专业的医美知识回复
2. **拟人化LLM**：将专业回复转换为亲切、易懂的表达

### 4. OpenRouter多模型支持 🆕
- 支持OpenAI、Anthropic、Google、Meta等多家供应商的模型
- 自动回退机制，确保服务稳定性
- 结构化输出，提高意图分类准确性
- 成本优化配置，根据任务复杂度选择合适模型

## 🏗️ 系统架构

```
用户输入 → 意图分类 → 产品识别 → 处理流程选择
                ↓
        OpenRouter API调用
                ↓
    快速回复LLM (意图分类) → 专业知识LLM → 拟人化LLM → 最终回复
```

## 📋 百科知识覆盖范围

系统的百科知识模块涵盖以下医美产品信息：
- 产品类别（仪器/药品/材料）
- 注册证号
- 生产企业
- 产品规格
- 产品成分（针剂）
- 产品原理（设备）
- 产品功效/适应症
- 同类产品对比
- 产品差异分析
- 疼痛管理
- 正品验真
- 产品合规性
- 操作时长
- 适用人群
- 操作前后注意事项
- 正常反应说明
- 使用频率
- 间隔周期

## 🚀 快速开始

### 环境准备

1. **安装依赖**
```bash
pip install -r requirements.txt
```

2. **配置OpenRouter API密钥**
```bash
# 方式1：设置环境变量
export OPENROUTER_API_KEY="your_openrouter_api_key"

# 方式2：在代码中直接配置（不推荐用于生产环境）
```

3. **获取OpenRouter API密钥**
- 访问 [OpenRouter](https://openrouter.ai/)
- 注册账户并创建API密钥
- 充值额度（支持多种付费方式）

### 基本使用

```python
from double_model_workflow import DoubleModelWorkflow, UserInput

# 创建工作流程实例（自动使用环境变量中的API密钥）
workflow = DoubleModelWorkflow()

# 创建用户输入
user_input = UserInput(
    question="钻石超塑和fortona 4D哪个好？",
    context="我最近面部有轻微的皱纹。"
)

# 处理用户输入
result = workflow.process_user_input(user_input)

if result:
    print(f"意图分类: {result['intent']}")
    print(f"相关产品: {result['products']}")
    print(f"专业回复: {result['professional_response']}")
    print(f"拟人化回复: {result['humanized_response']}")
else:
    print("无需回复")
```

### 自定义配置

```python
from double_model_workflow import DoubleModelWorkflow, OpenRouterConfig, UserInput

# 创建自定义OpenRouter配置
config = OpenRouterConfig(
    api_key="your_api_key",
    site_url="https://your-site.com",  # 可选：用于OpenRouter排行榜
    site_name="医美智能客服",           # 可选：应用名称
    timeout=60,                       # API请求超时时间
    max_retries=3                     # 最大重试次数
)

# 使用自定义配置
workflow = DoubleModelWorkflow(openrouter_config=config)
```

### 自定义模型配置

```python
# 使用不同的模型组合
workflow = DoubleModelWorkflow.create_with_custom_models(
    openrouter_config=config,
    quick_model="openai/gpt-4o-mini",           # 意图分类模型
    professional_model="openai/gpt-4o",         # 专业知识模型  
    humanized_model="anthropic/claude-3.5-sonnet"  # 拟人化模型
)
```

### 运行测试
```bash
# 基础测试
python double_model_workflow.py

# 配置示例和指南
python openrouter_config_example.py
```


## 🔧 配置说明

### OpenRouter配置类
```python
@dataclass
class OpenRouterConfig:
    api_key: str = ""                    # API密钥
    base_url: str = "https://openrouter.ai/api/v1"  # API基础URL
    site_url: str = ""                   # 网站URL（可选）
    site_name: str = ""                  # 应用名称（可选）
    timeout: int = 60                    # 请求超时时间
    max_retries: int = 3                 # 最大重试次数
```

### 模型配置类
```python
@dataclass
class ModelConfig:
    model_id: str                        # 模型ID
    temperature: float = 0.7             # 创造性温度
    max_tokens: int = 2048               # 最大输出Token数
    top_p: float = 1.0                   # 核采样参数
    frequency_penalty: float = 0.0       # 频率惩罚
    presence_penalty: float = 0.0        # 存在惩罚
    response_format: Optional[Dict] = None  # 响应格式（支持JSON Schema）
```

## 📊 特色功能

### 1. 结构化输出
- 意图分类使用JSON Schema确保输出格式一致
- 自动解析和验证API响应
- 错误回退机制，提高系统稳定性

### 2. 智能回退
- API调用失败时自动使用模拟模式
- 保证系统在任何情况下都能提供响应
- 详细的错误日志记录

### 3. 成本优化
- 根据任务复杂度选择合适的模型
- Token使用统计和监控
- 支持设置最大Token限制

### 4. 扩展性设计
- 易于添加新的意图分类
- 支持自定义模型配置
- 模块化架构，便于功能扩展

## 🔍 示例场景

### 场景1：产品对比咨询
```
用户问题：钻石超塑和fortona 4D哪个好？
用户上下文：我最近面部有轻微的皱纹。

系统处理：
1. 意图分类：百科知识
2. 产品识别：[钻石超塑, fortona 4D]
3. 专业回复：详细的产品对比分析
4. 拟人化回复：亲切易懂的建议
```

### 场景2：效果咨询
```
用户问题：这个效果怎么样？有没有案例看看？
用户上下文：我想做面部紧致项目。

系统处理：
1. 意图分类：咨询效果或者案例
2. 产品识别：[相关产品]
3. 返回：null（暂不处理）
```

### 场景3：简单确认
```
用户问题：好的，知道了
系统处理：识别为"无需回复"，返回null
```

## 🛠️ 扩展开发

### 添加新的意图分类
1. 在`IntentClassification`枚举中添加新的意图
2. 在`ModelConfig.with_json_response()`中更新JSON Schema
3. 在`classify_intent`方法中添加处理逻辑
4. 在`process_user_input`方法中添加处理分支

### 添加流式输出支持
```python
# 在OpenRouterLLMClient中添加流式输出支持
def call_stream(self, prompt: str, context: str = ""):
    # 设置stream=True
    # 处理Server-Sent Events响应
    pass
```

### 添加新的模型供应商
```python
# 在ModelConfig中添加新的模型ID
custom_workflow = DoubleModelWorkflow.create_with_custom_models(
    openrouter_config=config,
    quick_model="your-provider/your-model",
    # ...
)
```

## 📖 相关文档

- [OpenRouter官方文档](https://openrouter.ai/docs)
- [OpenRouter模型列表](https://openrouter.ai/models)
- [OpenRouter API参考](https://openrouter.ai/docs/api-reference)
