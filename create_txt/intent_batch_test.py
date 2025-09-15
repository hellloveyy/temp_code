import json
import pandas as pd
import datetime
import os
import sys
from openai import OpenAI
from model_config import Config_model

def count_chinese_characters(text: str) -> int:
    """Count the number of Chinese Han characters in the given text.

    The ranges include CJK Unified Ideographs, Extension A, and most
    supplementary CJK ranges up to U+2EBEF.
    """
    if not text:
        return 0
    count = 0
    for character in text:
        codepoint = ord(character)
        if (
            0x3400 <= codepoint <= 0x4DBF or  # CJK Extension A
            0x4E00 <= codepoint <= 0x9FFF or  # CJK Unified Ideographs
            0x20000 <= codepoint <= 0x2EBEF   # CJK Extensions B..I (most)
        ):
            count += 1
    return count

def load_test_data(json_file_path, limit=None):
    """加载测试数据集"""
    with open(json_file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    if limit:
        return data[:limit]
    return data

def load_prompt_template():
    """加载意图识别提示词模板"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    md_path = os.path.join(script_dir, "意图识别_new.md")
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
            extra_body={"temperature": 0.8},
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

def run_batch_test(test_limit=None, write_to_excel=True):
    """运行批量测试"""
    # 配置模型
    config_model = Config_model["kimi"]["k2-turbo"]
    
    client = OpenAI(
        base_url=config_model['url'],
        api_key=config_model['api_key'],
    )
    
    # 加载测试数据和提示词模板
    script_dir = os.path.dirname(os.path.abspath(__file__))
    test_data_path = os.path.join(script_dir, "意图识别效果和案例.json")
    test_data = load_test_data(test_data_path, test_limit)
    prompt_template = load_prompt_template()
    
    # 准备结果列表
    results = []
    
    print(f"开始批量测试，共 {len(test_data)} 个问题...")
    
    for i, item in enumerate(test_data, 1):
        question = item["问题"]
        expected_intent = item["意图分类"]
        
        print(f"正在测试第 {i}/{len(test_data)} 个问题: {question}")
        
        # 测试意图分类
        test_result = test_intent_classification(question, client, config_model, prompt_template)
        
        if test_result['success']:
            predicted_intent = test_result['result']
            # 判断意图分类是否一致
            is_correct = 1 if predicted_intent == expected_intent else 0
        else:
            predicted_intent = test_result['result']
            is_correct = 0
        
        # 保存结果
        result_item = {
            '问题': question,
            '测试数据中的意图分类': expected_intent,
            '模型判断出意图分类': predicted_intent,
            '意图分类是否一致': is_correct,
            '意图识别时间': test_result['response_time'],
            '意图识别token': test_result['total_tokens']
        }
        
        results.append(result_item)
        
        print(f"原意图分类: {expected_intent} | 测试结果: {predicted_intent} | 正确: {'是' if is_correct else '否'}")
    
    # 转换为DataFrame
    df = pd.DataFrame(results)
    
    output_file = None
    if write_to_excel:
        # 生成输出文件名（包含时间戳）
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        suffix = f"_sample_{len(test_data)}" if test_limit else ""
        output_file = os.path.join(script_dir, f"意图识别测试结果_{timestamp}{suffix}.xlsx")
        
        # 保存到Excel
        df.to_excel(output_file, index=False, engine='openpyxl')
    
    # 统计结果
    total_questions = len(results)
    correct_predictions = sum(result['意图分类是否一致'] for result in results)
    accuracy = correct_predictions / total_questions if total_questions > 0 else 0
    avg_response_time = sum(result['意图识别时间'] for result in results) / total_questions if total_questions > 0 else 0
    total_tokens = sum(result['意图识别token'] for result in results)
    
    print(f"\n=== 测试完成 ===")
    print(f"总问题数: {total_questions}")
    print(f"正确预测数: {correct_predictions}")
    print(f"准确率: {accuracy:.2%}")
    print(f"平均响应时间: {avg_response_time:.2f} 秒")
    print(f"总Token使用: {total_tokens}")
    if write_to_excel and output_file:
        print(f"结果已保存到: {output_file}")
    else:
        print("未保存Excel文件")
    
    return output_file

def print_usage():
    """打印使用说明"""
    print("=== 意图识别批量测试工具 ===")
    print("此工具参考 openai_spec.py 脚本，调用意图识别.md中的提示词")
    print("对意图识别测试数据.json中的问题进行批量测试")
    print()
    print("使用方法:")
    print("  python3 intent_batch_test.py [数量] [--no-excel]")
    print()
    print("参数说明:")
    print("  数量      - 可选，指定测试的问题数量")
    print("            如果不指定，则运行全量测试")
    print("  --no-excel - 可选，不保存Excel文件，只显示结果")
    print()
    print("示例:")
    print("  python3 intent_batch_test.py              # 全量测试并保存Excel")
    print("  python3 intent_batch_test.py 10           # 测试前10个问题并保存Excel")
    print("  python3 intent_batch_test.py 50 --no-excel # 测试前50个问题不保存Excel")
    print("  python3 intent_batch_test.py --no-excel   # 全量测试不保存Excel")

def main():
    """主函数"""
    # 获取测试数据总数
    script_dir = os.path.dirname(os.path.abspath(__file__))
    test_data_path = os.path.join(script_dir, "意图识别测试数据.json")
    
    try:
        with open(test_data_path, 'r', encoding='utf-8') as f:
            total_data = json.load(f)
    except FileNotFoundError:
        print(f"错误: 找不到测试数据文件 {test_data_path}")
        return
    
    total_count = len(total_data)
    
    # 解析命令行参数
    test_limit = None
    write_to_excel = False
    
    # 处理参数
    args = sys.argv[1:]
    
    # 检查帮助参数
    if any(arg in ['-h', '--help', 'help'] for arg in args):
        print_usage()
        return
    
    # 检查是否有--no-excel参数
    if '--no-excel' in args:
        write_to_excel = False
        args.remove('--no-excel')
    
    # 处理数量参数
    if len(args) == 0:
        # 没有数量参数，运行全量测试
        print(f"开始全量测试，共 {total_count} 个问题...")
    elif len(args) == 1:
        try:
            test_limit = int(args[0])
            if test_limit <= 0:
                print("错误: 测试数量必须大于0")
                return
            elif test_limit > total_count:
                print(f"警告: 指定数量({test_limit})超过总数据量({total_count})，将测试全部数据")
                test_limit = None
            
            print(f"开始测试前 {test_limit if test_limit else total_count} 个问题...")
        except ValueError:
            print(f"错误: 无效的数量参数 '{args[0]}'")
            print_usage()
            return
    else:
        print("错误: 参数过多")
        print_usage()
        return
    
    # 显示Excel保存状态
    if not write_to_excel:
        print("注意: 将不保存Excel文件，仅显示测试结果")
    
    # 运行测试
    run_batch_test(test_limit, write_to_excel)

if __name__ == "__main__":
    main()