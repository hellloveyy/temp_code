# 所有代码以及实现在本文件内部，不新增文件以及配置
# 目标：使用微软的azure模型，调用 o3模型，实现通过本地照片地址以及提示词，生成皮肤检测文本、耗时、token 消耗
# 这是一个用于皮肤检测的Azure OpenAI实现

import os
import time
import base64
from openai import AzureOpenAI
from typing import Dict, Any, Optional
import json

class AzureSkinDetector:
    """Azure OpenAI o3模型皮肤检测器"""
    
    def __init__(self):
        """初始化Azure OpenAI配置"""
        self.client = AzureOpenAI(
            api_key="",
            api_version="2025-04-01-preview",
            azure_endpoint="https://soyoungai2b-gpt-o1.openai.azure.com/"
        )
        
    def encode_image_to_base64(self, image_path: str) -> str:
        """将本地图片编码为base64格式"""
        try:
            with open(image_path, "rb") as image_file:
                encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
                return encoded_string
        except FileNotFoundError:
            raise FileNotFoundError(f"图片文件未找到: {image_path}")
        except Exception as e:
            raise Exception(f"图片编码失败: {str(e)}")
    
    def detect_skin(self, image_path: str, prompt: str = None) -> Dict[str, Any]:
        """
        使用Azure OpenAI o3模型进行皮肤检测
        
        Args:
            image_path: 本地图片路径
            prompt: 检测提示词，如果为None则使用默认提示词
            
        Returns:
            包含检测结果、耗时和token消耗的字典
        """
        # 默认皮肤检测提示词
        if prompt is None:
            prompt = """请分析这张照片中的皮肤状况，包括：
1. 皮肤类型和色调
2. 可见的皮肤问题（如痘痘、色斑、皱纹、干燥等）
3. 皮肤整体健康状况评估
4. 护肤建议
请用专业但易懂的语言描述，并提供具体的建议。"""
        
        start_time = time.time()
        
        try:
            # 编码图片
            print("正在编码图片...")
            base64_image = self.encode_image_to_base64(image_path)
            
            # 构建消息
            messages = [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ]
            
            print("正在调用Azure OpenAI API...")
            
            # 调用Azure OpenAI API（新版本方式）
            response = self.client.chat.completions.create(
                model="o3",  # 使用o3模型
                messages=messages,
                max_tokens=2000,
                temperature=0.7
            )
            
            end_time = time.time()
            elapsed_time = end_time - start_time
            
            # 提取结果信息
            result = {
                "success": True,
                "detection_result": response.choices[0].message.content,
                "elapsed_time": round(elapsed_time, 2),
                "token_usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                },
                "model": "o3",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            return result
            
        except Exception as e:
            end_time = time.time()
            elapsed_time = end_time - start_time
            
            return {
                "success": False,
                "error": str(e),
                "elapsed_time": round(elapsed_time, 2),
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
            }
    
    def print_result(self, result: Dict[str, Any]):
        """格式化打印检测结果"""
        print("\n" + "="*60)
        print("皮肤检测结果")
        print("="*60)
        
        if result["success"]:
            print(f"检测时间: {result['timestamp']}")
            print(f"耗时: {result['elapsed_time']} 秒")
            print(f"使用模型: {result['model']}")
            print("\nToken消耗统计:")
            print(f"  提示词Token: {result['token_usage']['prompt_tokens']}")
            print(f"  完成Token: {result['token_usage']['completion_tokens']}")
            print(f"  总Token: {result['token_usage']['total_tokens']}")
            print("\n检测结果:")
            print("-" * 40)
            print(result["detection_result"])
        else:
            print(f"检测失败: {result['error']}")
            print(f"耗时: {result['elapsed_time']} 秒")
        
        print("="*60)

def main():
    """主函数示例"""
    detector = AzureSkinDetector()
    
    # 示例用法
    image_path = "/Users/lizhihua/Downloads/历史.png"  # 使用用户提供的本地图片路径
    
    # 自定义提示词示例
    custom_prompt = """作为专业的皮肤科医生，请详细分析这张照片中的皮肤状况：
1. 皮肤纹理和光泽度
2. 毛孔状况
3. 色素沉着情况
4. 是否有炎症或其他皮肤问题
5. 针对发现的问题提供专业建议
请提供详细的分析报告。"""
    
    print("开始皮肤检测...")
    
    # 执行检测
    result = detector.detect_skin(image_path, custom_prompt)
    
    # 打印结果
    detector.print_result(result)
    
    # 保存结果到JSON文件（可选）
    output_file = f"skin_detection_result_{int(time.time())}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print(f"\n结果已保存到: {output_file}")

if __name__ == "__main__":
    main()

# 示例请求代码（原注释内容保留）：
# import os
# import openai
# openai.api_type = "azure"
# openai.api_base =  "https://soyoungai2b-gpt-o1.openai.azure.com/"
# openai.api_version = "2024-12-01-preview"
# #openai.api_key = "05b2d2ce89f84e0fb83db1f2d53b9d5f"
# openai.api_key = ""

# response = openai.ChatCompletion.create(
#     engine="o1", # engine = "deployment_name".

#     messages=[
#         {"role": "user", "content": "Does Azure OpenAI support customer managed keys?"},
#         {"role": "assistant", "content": "Yes, customer managed keys are supported by Azure OpenAI."},
#         {"role": "user", "content": "用户说"下颌缘+颈阔肌 一起多少 不打瘦脸部位"，他是什么意图？"}
#         ]
#     )
