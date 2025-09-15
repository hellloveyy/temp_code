#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OpenRouter配置示例和使用指南
"""

import os
from double_model.double_model_workflow import (
    DoubleModelWorkflow, 
    OpenRouterConfig, 
    UserInput
)

def basic_example():
    """基础使用示例 - 使用默认配置"""
    print("🔧 基础配置示例")
    print("=" * 50)
    
    # 方式1：使用环境变量配置API密钥
    # export OPENROUTER_API_KEY="your_api_key_here"
    
    # 创建默认配置（会自动从环境变量读取API密钥）
    workflow = DoubleModelWorkflow()
    
    # 测试用户输入
    user_input = UserInput(
        question="钻石超塑和fortona 4D哪个更适合我？",
        context="我30岁，想要改善面部细纹"
    )
    
    result = workflow.process_user_input(user_input)
    print(f"处理结果: {result}")


def custom_config_example():
    """自定义配置示例"""
    print("\n🎛️ 自定义配置示例")
    print("=" * 50)
    
    # 创建自定义OpenRouter配置
    config = OpenRouterConfig(
        api_key="your_openrouter_api_key",  # 替换为实际的API密钥
        site_url="https://your-site.com",   # 可选：网站URL，用于在OpenRouter排行榜显示
        site_name="Medical Beauty AI Assistant",  # 可选：应用名称
        timeout=30,                         # API请求超时时间（秒）
        max_retries=2                       # 最大重试次数
    )
    
    # 使用自定义配置创建工作流程
    workflow = DoubleModelWorkflow(openrouter_config=config)
    
    user_input = UserInput(
        question="热玛吉的效果怎么样？",
        context="我想了解抗衰老项目"
    )
    
    result = workflow.process_user_input(user_input)
    print(f"处理结果: {result}")


def custom_models_example():
    """自定义模型配置示例"""
    print("\n🤖 自定义模型配置示例")
    print("=" * 50)
    
    config = OpenRouterConfig(
        api_key=os.getenv("OPENROUTER_API_KEY", "")
    )
    
    # 使用不同的模型组合
    workflow = DoubleModelWorkflow.create_with_custom_models(
        openrouter_config=config,
        quick_model="openai/gpt-4o-mini",                        # 快速意图分类
        professional_model="google/gemini-2.5-flash-preview-05-20",  # 专业知识生成  
        humanized_model="anthropic/claude-3.5-sonnet"          # 拟人化表达
    )
    
    user_input = UserInput(
        question="水光针和玻尿酸的区别是什么？",
        context="我是敏感肌，担心过敏"
    )
    
    result = workflow.process_user_input(user_input)
    print(f"处理结果: {result}")


def environment_config_example():
    """环境变量配置示例"""
    print("\n🌿 环境变量配置示例")
    print("=" * 50)
    
    # 演示如何通过环境变量配置模型
    print("通过设置以下环境变量来配置模型：")
    print("export QUICK_MODEL=openai/gpt-4o-mini")
    print("export PROFESSIONAL_MODEL=google/gemini-2.5-flash-preview-05-20")
    print("export HUMANIZED_MODEL=anthropic/claude-3.5-sonnet")
    print("export QUICK_MODEL_TEMPERATURE=0.1")
    print("export PROFESSIONAL_MODEL_MAX_TOKENS=3000")
    
    config = OpenRouterConfig(
        api_key=os.getenv("OPENROUTER_API_KEY", "")
    )
    
    # 使用环境变量配置（无需传入具体模型参数）
    workflow = DoubleModelWorkflow(openrouter_config=config)
    
    user_input = UserInput(
        question="钻石超塑和热玛吉的区别是什么？",
        context="我想做面部紧致项目"
    )
    
    result = workflow.process_user_input(user_input)
    print(f"环境变量配置结果: {result}")


def alternative_models_example():
    """替代模型配置示例"""
    print("\n🔄 替代模型配置示例")
    print("=" * 50)
    
    config = OpenRouterConfig(
        api_key=os.getenv("OPENROUTER_API_KEY", "")
    )
    
    # 使用不同供应商的模型
    workflow = DoubleModelWorkflow.create_with_custom_models(
        openrouter_config=config,
        quick_model="meta-llama/llama-3.1-8b-instruct",     # 使用Llama模型进行意图分类
        professional_model="google/gemini-pro-1.5",         # 使用Gemini生成专业知识
        humanized_model="anthropic/claude-3-haiku"          # 使用Claude Haiku进行拟人化
    )
    
    user_input = UserInput(
        question="超声刀安全吗？有什么副作用？",
        context="我第一次做医美项目，比较谨慎"
    )
    
    result = workflow.process_user_input(user_input)
    print(f"处理结果: {result}")


def streaming_example():
    """流式输出示例（概念演示）"""
    print("\n📡 流式输出概念示例")
    print("=" * 50)
    
    # 注意：当前实现不支持流式输出，这里仅作为扩展思路演示
    print("流式输出功能可以在以下场景中使用：")
    print("1. 长文本回复的实时显示")
    print("2. 改善用户体验，减少等待时间")
    print("3. 大模型回复的逐步呈现")
    print("\n如需实现流式输出，可以在OpenRouterLLMClient中添加stream=True参数")


def error_handling_example():
    """错误处理示例"""
    print("\n⚠️ 错误处理示例")
    print("=" * 50)
    
    # 使用无效的API密钥测试错误处理
    config = OpenRouterConfig(
        api_key=""
    )
    
    workflow = DoubleModelWorkflow(openrouter_config=config)
    
    user_input = UserInput(
        question="测试错误处理",
        context=""
    )
    
    # 系统会自动回退到模拟模式
    result = workflow.process_user_input(user_input)
    print(f"错误处理结果: {result}")


def supported_models_info():
    """支持的模型信息"""
    print("\n📋 支持的模型信息")
    print("=" * 50)
    
    models_info = {
        "OpenAI": [
            "openai/gpt-4o",
            "openai/gpt-4o-mini", 
            "openai/gpt-4-turbo",
            "openai/gpt-3.5-turbo"
        ],
        "Anthropic": [
            "anthropic/claude-3.5-sonnet",
            "anthropic/claude-3-haiku",
            "anthropic/claude-3-opus"
        ],
        "Google": [
            "google/gemini-pro-1.5",
            "google/gemini-flash-1.5"
        ],
        "Meta": [
            "meta-llama/llama-3.1-70b-instruct",
            "meta-llama/llama-3.1-8b-instruct"
        ],
        "Mistral": [
            "mistralai/mistral-large",
            "mistralai/mistral-medium"
        ]
    }
    
    for provider, models in models_info.items():
        print(f"\n{provider}:")
        for model in models:
            print(f"  - {model}")
    
    print("\n💡 模型选择建议:")
    print("- 意图分类：选择快速、成本低的模型（如gpt-4o-mini）")
    print("- 专业知识：选择质量高的模型（如gpt-4o、claude-3.5-sonnet）") 
    print("- 拟人化表达：选择语言能力强的模型（如claude系列）")


def cost_optimization_tips():
    """成本优化建议"""
    print("\n💰 成本优化建议")
    print("=" * 50)
    
    tips = [
        "1. 意图分类使用小模型：gpt-4o-mini性价比高",
        "2. 设置合适的max_tokens：避免不必要的长回复",
        "3. 调整temperature：较低温度可能减少重试次数",
        "4. 利用缓存：对常见问题缓存回复", 
        "5. 监控Token使用：定期查看日志中的使用统计",
        "6. 选择合适的模型：根据任务复杂度选择模型",
        "7. 批量处理：OpenRouter支持批量请求（如需要）"
    ]
    
    for tip in tips:
        print(tip)


def main():
    """主函数：运行所有示例"""
    print("🚀 OpenRouter双模型工作流程配置指南")
    print("=" * 60)
    
    # 检查API密钥
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("⚠️ 未检测到OPENROUTER_API_KEY环境变量")
        print("请设置您的OpenRouter API密钥：")
        print("export OPENROUTER_API_KEY='your_api_key_here'")
        print("\n将使用模拟模式运行示例...\n")
    else:
        print("✅ 检测到OpenRouter API密钥")
        print(f"API密钥前缀: {api_key[:8]}...\n")
    
    # 运行示例
    basic_example()
    custom_config_example()
    custom_models_example()
    environment_config_example()
    alternative_models_example()
    streaming_example()
    error_handling_example()
    supported_models_info()
    cost_optimization_tips()
    
    print("\n" + "=" * 60)
    print("🎉 配置指南完成！")
    print("📖 更多信息请查看OpenRouter文档：https://openrouter.ai/docs")


if __name__ == "__main__":
    main() 