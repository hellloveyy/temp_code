#!/usr/bin/env python3
"""
OpenRouter Claude Sonnet 4 示例
基于 double_model_workflow.py 简化的 OpenRouter API 调用示例
"""

import os
import json
import requests
import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class OpenRouterConfig:
    """OpenRouter配置类"""
    api_key: str
    base_url: str = "https://openrouter.ai/api/v1"
    timeout: int = 60
    max_retries: int = 3

@dataclass
class ModelConfig:
    """模型配置类"""
    model_id: str = "anthropic/claude-3.5-sonnet"  # 默认使用 Claude 3.5 Sonnet
    temperature: float = 0.7
    max_tokens: int = 2048
    top_p: float = 1.0

class OpenRouterClient:
    """OpenRouter API 客户端"""
    
    def __init__(self, config: OpenRouterConfig, model_config: ModelConfig):
        self.config = config
        self.model_config = model_config
        
        if not self.config.api_key:
            raise ValueError("OpenRouter API密钥未配置，请设置OPENROUTER_API_KEY环境变量")
    
    def _build_headers(self) -> Dict[str, str]:
        """构建请求头"""
        return {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/your-repo",  # 可选：标识你的应用
            "X-Title": "OpenRouter Sonnet4 Example"  # 可选：应用名称
        }
    
    def _build_request_body(self, prompt: str, system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """构建请求体"""
        messages = []
        
        # 添加系统提示词（如果提供）
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        # 添加用户提示词
        messages.append({"role": "user", "content": prompt})
        
        return {
            "model": self.model_config.model_id,
            "messages": messages,
            "temperature": self.model_config.temperature,
            "max_tokens": self.model_config.max_tokens,
            "top_p": self.model_config.top_p,
        }
    
    def chat(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """发送聊天请求到 OpenRouter"""
        url = f"{self.config.base_url}/chat/completions"
        headers = self._build_headers()
        body = self._build_request_body(prompt, system_prompt)
        
        logger.info(f"调用模型: {self.model_config.model_id}")
        logger.info(f"用户提示词: {prompt[:100]}...")
        
        for attempt in range(self.config.max_retries):
            try:
                response = requests.post(
                    url=url,
                    headers=headers,
                    json=body,
                    timeout=self.config.timeout
                )
                response.raise_for_status()
                
                # 解析响应
                data = response.json()
                content = self._extract_content(data)
                
                # 记录使用统计
                self._log_usage_stats(data)
                
                return content
                
            except requests.exceptions.RequestException as e:
                if attempt == self.config.max_retries - 1:
                    logger.error(f"API请求失败: {e}")
                    raise e
                logger.warning(f"API请求失败 (尝试 {attempt + 1}/{self.config.max_retries}): {e}")
    
    def _extract_content(self, response_data: Dict[str, Any]) -> str:
        """提取响应内容"""
        if "choices" not in response_data or not response_data["choices"]:
            raise ValueError("API响应格式错误: 缺少choices字段")
        
        choice = response_data["choices"][0]
        if "message" not in choice:
            raise ValueError("API响应格式错误: 缺少message字段")
        
        return choice["message"].get("content", "")
    
    def _log_usage_stats(self, response_data: Dict[str, Any]) -> None:
        """记录使用统计和成本"""
        if "usage" not in response_data:
            return
        
        usage = response_data["usage"]
        prompt_tokens = usage.get('prompt_tokens', 0)
        completion_tokens = usage.get('completion_tokens', 0)
        total_tokens = usage.get('total_tokens', 0)
        
        # Claude Sonnet 4 定价 (2025年7月参考价格，单位：美元每1K tokens)
        pricing = {
            "anthropic/claude-3.5-sonnet": {"input": 0.003, "output": 0.015},
            "anthropic/claude-sonnet-4": {"input": 0.003, "output": 0.015},  # 假设价格
        }
        
        model_pricing = pricing.get(self.model_config.model_id, {"input": 0.003, "output": 0.015})
        cost_usd = (prompt_tokens / 1000) * model_pricing["input"] + (completion_tokens / 1000) * model_pricing["output"]
        cost_rmb = cost_usd * 7.2  # 假设汇率
        
        logger.info(f"Token使用情况 - 输入: {prompt_tokens}, 输出: {completion_tokens}, 总计: {total_tokens}")
        logger.info(f"预估成本: ${cost_usd:.4f} ≈ ¥{cost_rmb:.4f}")

def load_config() -> OpenRouterConfig:
    """加载配置"""
    # 尝试从 .env 文件加载
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        logger.warning("未安装 python-dotenv，使用系统环境变量")
    
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError("请设置 OPENROUTER_API_KEY 环境变量")
    
    return OpenRouterConfig(
        api_key=api_key,
        base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
        timeout=int(os.getenv("OPENROUTER_TIMEOUT", "60")),
        max_retries=int(os.getenv("OPENROUTER_MAX_RETRIES", "3"))
    )

def main():
    """主函数示例"""
    try:
        # 加载配置
        config = load_config()
        
        # 配置模型 - 使用 Claude Sonnet 4 (如果可用) 或 Claude 3.5 Sonnet
        model_config = ModelConfig(
            model_id="anthropic/claude-3.5-sonnet",  # 或 "anthropic/claude-sonnet-4"
            temperature=0.7,
            max_tokens=1500
        )
        
        # 创建客户端
        client = OpenRouterClient(config, model_config)
        
        # 系统提示词
        system_prompt = """你是一个专业的AI助手，擅长回答各种问题。
请用中文回答，保持专业和友好的语调。"""
        
        # 用户提示词
        user_prompt = """请解释一下什么是机器学习，并给出一个简单的例子。
要求：
1. 解释要通俗易懂
2. 举例要贴近生活
3. 控制在200字以内"""
        
        # 发送请求
        logger.info("开始调用 OpenRouter API...")
        response = client.chat(user_prompt, system_prompt)
        
        # 输出结果
        print("\n" + "="*50)
        print("AI 回复:")
        print("="*50)
        print(response)
        print("="*50)
        
    except Exception as e:
        logger.error(f"程序执行出错: {e}")
        raise

if __name__ == "__main__":
    main()