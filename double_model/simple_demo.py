#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
医美智能客服系统 - 简化演示版
"""

import os
from double_model.double_model_workflow import DoubleModelWorkflow, UserInput

# 尝试加载 .env 文件
try:
    from dotenv import load_dotenv
    load_dotenv()  # 加载 .env 文件中的环境变量
    print("✅ 已加载 .env 配置文件")
except ImportError:
    print("💡 建议安装 python-dotenv: pip install python-dotenv")

def main():
    """主演示程序"""
    print("🌟 医美智能客服系统")
    print("=" * 50)
    
    # 检查API密钥是否已设置（从.env文件或环境变量）
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("❌ 未找到API密钥！")
        print("💡 请确保已设置 OPENROUTER_API_KEY 环境变量")
        print("💡 或在项目根目录创建 .env 文件")
        return
    
    # 创建工作流程
    workflow = DoubleModelWorkflow()
    
    print("\n💡 输入 'quit' 或 'exit' 退出系统")
    print("💡 输入 'demo' 查看演示案例")
    print("-" * 50)
    
    while True:
        try:
            # 获取用户输入
            question = input("\n🙋 您的问题: ").strip()
            
            if question.lower() in ['quit', 'exit', '退出']:
                print("👋 感谢使用医美智能客服系统！")
                break
            
            if question.lower() == 'demo':
                show_demo_cases(workflow)
                continue
            
            if not question:
                print("❌ 请输入您的问题")
                continue
            
            # 可选：获取上下文
            context = input("📝 上下文(可选，直接回车跳过): ").strip()
            
            # 处理用户输入
            user_input = UserInput(question=question, context=context)
            print("\n🤖 正在处理您的问题...")
            
            result = workflow.process_user_input(user_input)
            
            if result:
                print(f"\n✅ 意图分类: {result['intent']}")
                print(f"✅ 相关产品: {', '.join(result['products'])}")
                
                print(f"\n📚 【专业回复】")
                print(f"{result['professional_response']}")
                
                print(f"\n💬 【拟人化回复】")
                print(f"{result['humanized_response']}")
            else:
                print("\n💭 系统判断无需回复")
                
        except KeyboardInterrupt:
            print("\n\n👋 感谢使用医美智能客服系统！")
            break
        except Exception as e:
            print(f"\n❌ 处理过程中出现错误: {e}")
            print("💡 请稍后重试")


def show_demo_cases(workflow):
    """显示演示案例"""
    print("\n🎯 演示案例")
    print("=" * 50)
    
    demo_cases = [
        {
            "question": "钻石超塑的工作原理是什么？",
            "context": "我想了解这个医美项目的技术原理"
        },
        {
            "question": "热玛吉和超声刀有什么区别？",
            "context": "我35岁，想要面部紧致提升"
        },
        {
            "question": "水光针适合什么年龄做？",
            "context": "我皮肤比较干燥"
        }
    ]
    
    for i, case in enumerate(demo_cases, 1):
        print(f"\n📋 案例 {i}: {case['question']}")
        print(f"📝 上下文: {case['context']}")
        
        user_input = UserInput(
            question=case['question'], 
            context=case['context']
        )
        
        result = workflow.process_user_input(user_input)
        
        if result:
            print(f"✅ 意图: {result['intent']}")
            print(f"✅ 产品: {', '.join(result['products'])}")
            print(f"📚 专业回复预览: {result['professional_response'][:100]}...")
            print(f"💬 拟人化回复预览: {result['humanized_response'][:100]}...")
        else:
            print("💭 无需回复")
        
        print("-" * 30)


if __name__ == "__main__":
    main() 