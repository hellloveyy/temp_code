# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

这是一个医美智能客服系统，主要包含意图识别、案例生成和数据处理等功能模块。系统基于多种 AI 模型提供商实现医美咨询的自动化处理。

## 核心架构

### 意图识别系统
- **主要组件**: `openai_spec.py`, `intent_batch_test.py`, `comparison_test.py`
- **提示词模板**: `意图识别_new.md`
- **测试数据**: `意图识别测试数据.json`, `意图识别效果和案例.json`
- **意图分类**: 包括咨询售卖清单、咨询案例效果、机构医院相关、医生相关、活动相关、风险控制、无需回复、其他意图等8大类

### 案例生成系统
- **业务案例生成**: `business_case/` 目录下的脚本
  - `baijin_business_case.py` - 完整案例生成流程
  - `baijin_business_case_effect.py` - 效果对比图生成
  - `baijin_business_case_effect_batch.py` - 批量效果图生成
- **日常案例**: `daily_case/baijin_daily_case.py`
- **图像处理**: 支持Before/After对比图生成，包含文字标注和体验说明

### 模型配置系统
- **配置文件**: `model_config.py`
- **支持的提供商**: OpenRouter, ZoopCool, 302AI, VolcEngine, Aliyun, Cerebras, Groq, Kimi, Seeda, Qiniu
- **模型类型**: 文本生成、图像生成、思考模型等

## 常用命令

### 意图识别测试
```bash
# 运行单次意图识别测试
python openai_spec.py

# 运行批量意图识别测试
python intent_batch_test.py

# 运行对比测试（新旧版本提示词对比）
python comparison_test.py
```

### 案例生成
```bash
# 安装依赖
pip install -r business_case/requirements.txt

# 生成完整业务案例（包含图片和文字）
python business_case/baijin_business_case.py

# 生成效果对比图
python business_case/baijin_business_case_effect.py

# 批量生成效果图
python business_case/baijin_business_case_effect_batch.py

# 生成日常案例
python daily_case/baijin_daily_case.py
```

## 关键文件结构

### 配置和核心
- `model_config.py` - 所有AI模型提供商的配置
- `意图识别_new.md` - 最新版意图识别提示词模板
- `意图识别测试数据.json` - 标准测试数据集

### 测试工具
- `intent_batch_test.py` - 批量测试工具，支持快速测试(10题)、中等测试(50题)、全量测试
- `comparison_test.py` - 新旧版本提示词效果对比
- `openai_spec.py` - 单次测试工具

### 案例生成
- `business_case/` - 业务案例生成，包含图片生成、文字添加、Excel记录
- `daily_case/` - 日常案例生成
- 支持的医美项目类型：热玛吉、超声刀、珍珠童颜针、范思柏、超皮秒等

## 开发注意事项

### 字体文件依赖
系统依赖思源黑体字体文件：
- `SourceHanSansSC-Bold-2.otf`
- `SourceHanSansSC-Medium-2.otf` 
- `SourceHanSansSC-Normal-2.otf`

### 图像生成配置
- 支持URL和Base64两种返回格式
- 默认图片尺寸：1536x1024
- 支持高质量图片生成
- 自动处理图片下载和保存

### 测试数据格式
测试数据JSON格式：
```json
[
  {
    "问题": "用户问题文本",
    "意图分类": "标准意图分类"
  }
]
```

### API配置
所有API密钥和端点配置在 `model_config.py` 中，按提供商和模型类型组织。使用前确保相应的API密钥有效。

## 输出文件

### 测试结果
- Excel格式测试报告（包含准确率、响应时间、Token使用等统计）
- 文件命名规则：`意图识别测试结果_YYYYMMDD_HHMMSS[_sample_N].xlsx`

### 案例文件
- PNG格式图片（原图、标注版、完整版）
- Excel格式案例记录表
- 文件命名包含时间戳、产品、部位、功效信息

## 环境要求

### Python依赖
- pandas>=1.5.0
- openpyxl>=3.0.0  
- openai
- Pillow（用于图像处理）
- http.client, json, base64（标准库）

### API服务
确保配置的AI服务提供商API可访问，网络连接稳定。