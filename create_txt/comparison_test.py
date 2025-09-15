import json
import pandas as pd
import datetime
import os
from openai import OpenAI
from model_config import Config_model

def load_test_data(json_file_path, limit=None):
    """加载测试数据集"""
    with open(json_file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    if limit:
        return data[:limit]
    return data

def load_prompt_template(filename):
    """加载意图识别提示词模板"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    md_path = os.path.join(script_dir, filename)
    with open(md_path, "r", encoding="utf-8") as f:
        template = f.read()
    return template

def create_prompt_for_question(template, question):
    """为特定问题创建提示词"""
    # 替换模板中的用户问题
    prompt = template.replace("习近平做过医美吗", question)
    return prompt

def test_intent_classification(question, client, config_model, prompt_template):
    """测试单个问题的意图分类"""
    prompt = create_prompt_for_question(prompt_template, question)
    
    try:
        # 记录开始时间
        start_time = datetime.datetime.now()
        
        # 调用模型
        completion = client.chat.completions.create(
            extra_body={"temperature": 0.3},  # 降低temperature提高一致性
            model=config_model["model_name"],
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ]
        )
        
        # 记录结束时间
        end_time = datetime.datetime.now()
        response_time = (end_time - start_time).total_seconds()
        
        # 获取返回结果
        result = completion.choices[0].message.content.strip()
        
        # 获取token使用情况
        usage = getattr(completion, "usage", None)
        total_tokens = 0
        if usage:
            total_tokens = getattr(usage, "total_tokens", 0)
        
        return {
            'success': True,
            'result': result,
            'response_time': response_time,
            'total_tokens': total_tokens
        }
        
    except Exception as e:
        return {
            'success': False,
            'result': f"错误: {str(e)}",
            'response_time': 0,
            'total_tokens': 0
        }

def run_comparison_test(test_limit=50):
    """运行对比测试"""
    # 配置模型
    config_model = Config_model["kimi"]["k2-turbo"]
    
    client = OpenAI(
        base_url=config_model['url'],
        api_key=config_model['api_key'],
    )
    
    # 加载测试数据
    script_dir = os.path.dirname(os.path.abspath(__file__))
    test_data_path = os.path.join(script_dir, "意图识别测试数据.json")
    test_data = load_test_data(test_data_path, test_limit)
    
    # 加载两个版本的提示词模板
    old_template = load_prompt_template("意图识别.md")
    new_template = load_prompt_template("意图识别_new.md")
    
    # 准备结果列表
    results = []
    
    print(f"开始对比测试，共 {len(test_data)} 个问题...")
    print("正在测试新版本提示词的效果...")
    
    for i, item in enumerate(test_data, 1):
        question = item["问题"]
        expected_intent = item["意图分类"]
        
        print(f"正在测试第 {i}/{len(test_data)} 个问题: {question[:30]}...")
        
        # 使用新版本模板测试
        new_result = test_intent_classification(question, client, config_model, new_template)
        
        if new_result['success']:
            new_predicted = new_result['result']
            new_correct = 1 if new_predicted == expected_intent else 0
        else:
            new_predicted = new_result['result']
            new_correct = 0
        
        # 保存结果
        result_item = {
            '问题': question,
            '标准答案': expected_intent,
            '新版本预测': new_predicted,
            '新版本正确': new_correct,
            '响应时间': new_result['response_time'],
            'Token使用': new_result['total_tokens']
        }
        
        results.append(result_item)
        
        print(f"新版本: {new_predicted} | 正确: {'是' if new_correct else '否'}")
    
    # 转换为DataFrame并保存为Excel
    df = pd.DataFrame(results)
    
    # 生成输出文件名
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(script_dir, f"意图识别对比测试_{timestamp}_sample_{len(test_data)}.xlsx")
    
    # 保存到Excel
    df.to_excel(output_file, index=False, engine='openpyxl')
    
    # 统计结果
    total_questions = len(results)
    new_correct_count = sum(result['新版本正确'] for result in results)
    new_accuracy = new_correct_count / total_questions if total_questions > 0 else 0
    avg_response_time = sum(result['响应时间'] for result in results) / total_questions if total_questions > 0 else 0
    total_tokens = sum(result['Token使用'] for result in results)
    
    print(f"\n=== 新版本测试完成 ===")
    print(f"总问题数: {total_questions}")
    print(f"新版本正确数: {new_correct_count}")
    print(f"新版本准确率: {new_accuracy:.2%}")
    print(f"平均响应时间: {avg_response_time:.2f} 秒")
    print(f"总Token使用: {total_tokens}")
    print(f"结果已保存到: {output_file}")
    
    return output_file

if __name__ == "__main__":
    # 运行50个问题的对比测试
    run_comparison_test(50)