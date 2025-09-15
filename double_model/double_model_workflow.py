# 1.接收用户问题和上下文
# 示例
# 用户问题：钻石超塑和fortona 4D哪个好？
# 上下文：我最近面部有轻微的皱纹。

# 2.结合用户的问题和上下文，调用 LLM,判断归属那个意图分类和咨询的产品是什么
# 咨询的产品：钻石超塑、fortona 4D
# 意图分类枚举：
# 无需回复：类似好的，嗯嗯知道了等；或者对于用户问题的意图不明确
# 功效案例：用户咨询产品功效以及索要案例
# 活动规则：用户咨询活动规则
# 百科知识：用户咨询产品百科知识，百科知识内容包括：产品类别（仪器药品材料）；注册证号；生产企业；产品规格；产品成分（针剂）；产品原理（设备）；产品功效\适应症；同类产品；产品差异；疼痛管理；正品验真；产品合规性；产品操作时长；适用人群；操作前注意事项；操作中注意事项；操作后注意事项；操作后正常反应；项目使用频率；跨项目间隔周期；
# 照片咨询：用户发送了一张照片，并配有文字描述，需要返回照片咨询的回复

# 3.根据意图分类，调用不同的工作流程判断；
# 涉及内置的各种 LLM 模型，包括：
# 快速回复 LLM
# 专业知识 LLM
# 拟人化 LLM
# 示例：
# 如果为无需回复：直接返回 null
# 如果为功效案例：直接返回 null
# 如果为活动规则：直接返回 null
# 如果为百科知识：结合用户的问题和上下文，使用提示词调用专业知识 LLM 生成专业版本回复；将专业版本回复作为参数，使用提示词调用另外的拟人化 LLM 生成拟人化版本回复
# 如果为照片咨询：直接返回 null

from enum import Enum
from typing import Optional, Dict, Any, List, Tuple
import json
import logging
import requests
import os
import time
import csv
from dataclasses import dataclass, field
from pathlib import Path
import pandas as pd
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def load_env_config() -> Dict[str, str]:
    """
    加载并验证环境变量配置
    
    Returns:
        Dict[str, str]: 配置字典
    
    Raises:
        ValueError: 当必要的配置缺失时
    """
    # 尝试加载 .env 文件
    try:
        from dotenv import load_dotenv
        env_path = Path('.env')
        if env_path.exists():
            load_dotenv(env_path)
            logger.info("成功加载 .env 文件")
        else:
            logger.warning(".env 文件不存在，将使用系统环境变量")
    except ImportError:
        logger.warning("未安装 python-dotenv，将使用系统环境变量")
    
    # 定义必要的配置项
    required_configs = {
        'OPENROUTER_API_KEY': 'OpenRouter API密钥',
        'QUICK_MODEL': '快速回复模型ID',
        'PROFESSIONAL_MODEL': '专业知识模型ID',
        'HUMANIZED_MODEL': '拟人化模型ID'
    }
    
    # 定义可选的配置项及其默认值
    optional_configs = {
        'QUICK_MODEL_TEMPERATURE': '0.1',
        'QUICK_MODEL_MAX_TOKENS': '500',
        'PROFESSIONAL_MODEL_TEMPERATURE': '0.3',
        'PROFESSIONAL_MODEL_MAX_TOKENS': '2048',
        'HUMANIZED_MODEL_TEMPERATURE': '0.7',
        'HUMANIZED_MODEL_MAX_TOKENS': '1500',
        'OPENROUTER_BASE_URL': 'https://openrouter.ai/api/v1',
        'OPENROUTER_TIMEOUT': '60',
        'OPENROUTER_MAX_RETRIES': '3'
    }
    
    # 验证必要的配置
    missing_configs = []
    config = {}
    
    for key, description in required_configs.items():
        value = os.getenv(key)
        if not value:
            missing_configs.append(f"{key} ({description})")
        config[key] = value
    
    if missing_configs:
        raise ValueError(f"缺少必要的环境变量配置：\n" + "\n".join(missing_configs))
    
    # 加载可选的配置
    for key, default_value in optional_configs.items():
        config[key] = os.getenv(key, default_value)
    
    # 记录配置信息
    logger.info("环境变量配置加载完成：")
    for key in required_configs:
        logger.info(f"{key}: {config[key]}")
    
    return config

class IntentClassification(Enum):
    """意图分类枚举"""
    NO_REPLY = "无需回复"
    EFFICACY_CASE = "咨询效果或者案例"
    ACTIVITY_RULE = "活动规则"
    ENCYCLOPEDIA = "百科知识"
    PHOTO_CONSULTATION = "照片咨询"
    RISK_CONTROL = "风险控制"


class LLMType(Enum):
    """LLM模型类型枚举"""
    QUICK_REPLY = "快速回复LLM"
    PROFESSIONAL_KNOWLEDGE = "专业知识LLM"
    HUMANIZED = "拟人化LLM"


class UserInput:
    """用户输入数据结构"""
    def __init__(self, question: str, context: str = "", photo_path: Optional[str] = None):
        self.question = question
        self.context = context
        self.photo_path = photo_path


class IntentResult:
    """意图识别结果"""
    def __init__(self, intent: IntentClassification, products: List[str], body_parts: List[str]):
        self.intent = intent
        self.products = products
        self.body_parts = body_parts


@dataclass
class OpenRouterConfig:
    """OpenRouter配置类"""
    api_key: str
    base_url: str
    timeout: int
    max_retries: int
    site_url: str = ""
    site_name: str = ""


@dataclass 
class ModelConfig:
    """模型配置类"""
    model_id: str
    temperature: float
    max_tokens: int
    top_p: float = 1.0
    frequency_penalty: float = 0.0
    presence_penalty: float = 0.0
    response_format: Optional[Dict[str, Any]] = None
    
    # 针对意图分类，我们可能需要结构化输出
    def with_json_response(self) -> 'ModelConfig':
        """启用JSON响应格式"""
        new_config = ModelConfig(
            model_id=self.model_id,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            top_p=self.top_p,
            frequency_penalty=self.frequency_penalty,
            presence_penalty=self.presence_penalty,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "intent_classification",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "properties": {
                            "intent": {
                                "type": "string",
                                "description": "意图分类",
                                "enum": ["无需回复", "咨询效果或者案例", "活动规则", "百科知识", "照片咨询", "风险控制"]
                            },
                            "products": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "识别的产品列表"
                            },
                            "body_parts": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "识别的部位列表"
                            }
                        },
                        "required": ["intent", "products", "body_parts"],
                        "additionalProperties": False
                    }
                }
            }
        )
        return new_config


class OpenRouterLLMClient:
    """基于OpenRouter的LLM客户端"""
    
    def __init__(self, config: OpenRouterConfig, model_config: ModelConfig, model_type: LLMType):
        self.config = config
        self.model_config = model_config
        self.model_type = model_type
        
        # 验证模型配置
        if not self.model_config.model_id:
            raise ValueError(f"{self.model_type.value}模型ID未配置，请设置相应的环境变量")
        
        # 验证API密钥
        if not self.config.api_key:
            raise ValueError("OpenRouter API密钥未配置，请设置OPENROUTER_API_KEY环境变量")
    
    def _build_headers(self) -> Dict[str, str]:
        """构建请求头"""
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json"
        }
        
        # 添加可选的网站标识头
        if self.config.site_url:
            headers["HTTP-Referer"] = self.config.site_url
        if self.config.site_name:
            headers["X-Title"] = self.config.site_name
            
        return headers
    
    def _build_request_body(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        """构建请求体"""
        body = {
            "model": self.model_config.model_id,
            "messages": messages,
            "temperature": self.model_config.temperature,
            "max_tokens": self.model_config.max_tokens,
            "top_p": self.model_config.top_p,
            "frequency_penalty": self.model_config.frequency_penalty,
            "presence_penalty": self.model_config.presence_penalty,
        }
        
        # 如果配置了响应格式，添加到请求体
        if self.model_config.response_format:
            body["response_format"] = self.model_config.response_format
            
        return body
    
    def call(self, prompt: str, context: str = "") -> str:
        """调用OpenRouter API"""
        if not self.config.api_key:
            logger.info(f"使用模拟模式调用{self.model_type.value}模型")
            logger.info(f"输入提示词: {prompt[:100]}...")
            return self._mock_response(prompt)
        
        # 构建消息
        messages = []
        if context:
            messages.append({"role": "system", "content": context})
        messages.append({"role": "user", "content": prompt})
        
        try:
            response = self._make_api_request(messages)
            return self._extract_content(response)
            
        except Exception as e:
            logger.error(f"调用{self.model_type.value}模型失败: {e}")
            logger.info("回退到模拟模式")
            return self._mock_response(prompt)
    
    def _make_api_request(self, messages: List[Dict[str, str]]) -> requests.Response:
        """发起API请求"""
        url = f"{self.config.base_url}/chat/completions"
        headers = self._build_headers()
        body = self._build_request_body(messages)
        
        logger.info(f"调用{self.model_type.value}模型: {self.model_config.model_id}")
        
        for attempt in range(self.config.max_retries):
            try:
                response = requests.post(
                    url=url,
                    headers=headers,
                    json=body,
                    timeout=self.config.timeout
                )
                response.raise_for_status()
                return response
                
            except requests.exceptions.RequestException as e:
                if attempt == self.config.max_retries - 1:
                    raise e
                logger.warning(f"API请求失败 (尝试 {attempt + 1}/{self.config.max_retries}): {e}")
    
    def _extract_content(self, response: requests.Response) -> str:
        """提取响应内容"""
        data = response.json()
        
        if "choices" not in data or not data["choices"]:
            raise ValueError("API响应格式错误: 缺少choices字段")
        
        choice = data["choices"][0]
        
        if "message" not in choice:
            raise ValueError("API响应格式错误: 缺少message字段")
        
        content = choice["message"].get("content", "")
        
        # 记录使用统计和成本（如果可用）
        if "usage" in data:
            usage = data["usage"]
            prompt_tokens = usage.get('prompt_tokens', 0)
            completion_tokens = usage.get('completion_tokens', 0)
            total_tokens = usage.get('total_tokens', 0)
            
            # 计算成本（基于OpenRouter定价）
            # 价格参考（2025年7月，单位：美元每1K tokens）
            pricing = {
                "openai/gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
                "openai/gpt-4o": {"input": 0.0025, "output": 0.01},
                "anthropic/claude-3.5-sonnet": {"input": 0.003, "output": 0.015},
                "anthropic/claude-sonnet-4": {"input": 0.003, "output": 0.015},
                "anthropic/claude-3.7-sonnet": {"input": 0.003, "output": 0.015},
                "anthropic/claude-3.5-haiku": {"input": 0.0008, "output": 0.004},
                "google/gemini-2.5-flash-preview-05-20": {"input": 0.0015, "output": 0.006},
                "google/gemini-2.0-flash": {"input": 0.00015, "output": 0.0006},
                "meta/llama-3.1-70b": {"input": 0.00088, "output": 0.00088},
                "meta/llama-3.1-8b": {"input": 0.0003, "output": 0.0006}
            }
            
            model_pricing = pricing.get(self.model_name, {"input": 0.002, "output": 0.008})
            cost_usd = (prompt_tokens / 1000) * model_pricing["input"] + (completion_tokens / 1000) * model_pricing["output"]
            cost_rmb = cost_usd * 7.2  # 假设美元兑换人民币汇率
            
            logger.info(f"Token使用情况 - 输入: {prompt_tokens}, "
                       f"输出: {completion_tokens}, "
                       f"总计: {total_tokens}, "
                       f"成本: ${cost_usd:.4f} ≈ ¥{cost_rmb:.4f}")
        
        return content
    
    def _mock_response(self, prompt: str) -> str:
        """模拟响应（当API密钥未配置时使用）"""
        if self.model_type == LLMType.QUICK_REPLY:
            # 意图分类的模拟响应
            if "钻石超塑" in prompt or "fortona" in prompt:
                return json.dumps({
                    "intent": "百科知识",
                    "products": ["钻石超塑", "fortona 4D"]
                }, ensure_ascii=False)
            else:
                return json.dumps({
                    "intent": "无需回复", 
                    "products": []
                }, ensure_ascii=False)
        else:
            return f"模拟{self.model_type.value}响应：这是基于输入提示词生成的模拟专业回复内容。"


class DoubleModelWorkflow:
    """双模型工作流程主类"""
    
    def __init__(self, config: Optional[Dict[str, str]] = None):
        # 加载配置
        if config is None:
            config = load_env_config()
        
        # 创建OpenRouter配置
        self.openrouter_config = OpenRouterConfig(
            api_key=config['OPENROUTER_API_KEY'],
            base_url=config['OPENROUTER_BASE_URL'],
            timeout=int(config['OPENROUTER_TIMEOUT']),
            max_retries=int(config['OPENROUTER_MAX_RETRIES'])
        )
        
        # 配置三种不同的模型
        # 1. 快速回复LLM - 用于意图分类，需要结构化输出
        self.quick_model_config = ModelConfig(
            model_id=config['QUICK_MODEL'],
            temperature=float(config['QUICK_MODEL_TEMPERATURE']),
            max_tokens=int(config['QUICK_MODEL_MAX_TOKENS'])
        ).with_json_response()
        
        # 2. 专业知识LLM - 用于生成专业医美知识回复
        self.professional_model_config = ModelConfig(
            model_id=config['PROFESSIONAL_MODEL'],
            temperature=float(config['PROFESSIONAL_MODEL_TEMPERATURE']),
            max_tokens=int(config['PROFESSIONAL_MODEL_MAX_TOKENS'])
        )
        
        # 3. 拟人化LLM - 用于将专业回复转换为亲切表达
        self.humanized_model_config = ModelConfig(
            model_id=config['HUMANIZED_MODEL'],
            temperature=float(config['HUMANIZED_MODEL_TEMPERATURE']),
            max_tokens=int(config['HUMANIZED_MODEL_MAX_TOKENS'])
        )
        
        # 创建三个LLM客户端实例
        self.quick_reply_llm = OpenRouterLLMClient(
            self.openrouter_config, self.quick_model_config, LLMType.QUICK_REPLY
        )
        self.professional_llm = OpenRouterLLMClient(
            self.openrouter_config, self.professional_model_config, LLMType.PROFESSIONAL_KNOWLEDGE
        )
        self.humanized_llm = OpenRouterLLMClient(
            self.openrouter_config, self.humanized_model_config, LLMType.HUMANIZED
        )
        
        logger.info("双模型工作流程初始化完成")
        logger.info(f"快速回复模型: {self.quick_model_config.model_id}")
        logger.info(f"专业知识模型: {self.professional_model_config.model_id}")
        logger.info(f"拟人化模型: {self.humanized_model_config.model_id}")
        
        self.start_time = None
        self.time_stats = {}
    
    @classmethod
    def create_with_custom_models(cls, 
                                  openrouter_config: OpenRouterConfig,
                                  quick_model: Optional[str] = None,
                                  professional_model: Optional[str] = None, 
                                  humanized_model: Optional[str] = None) -> 'DoubleModelWorkflow':
        """
        使用自定义模型创建工作流程实例
        
        Args:
            openrouter_config: OpenRouter配置
            quick_model: 快速回复模型ID (可选，不设置则使用环境变量或默认值)
            professional_model: 专业知识模型ID (可选，不设置则使用环境变量或默认值)
            humanized_model: 拟人化模型ID (可选，不设置则使用环境变量或默认值)
            
        Raises:
            ValueError: 当未配置任何模型ID时抛出
        """
        instance = cls.__new__(cls)
        
        # 获取模型配置，优先使用传入参数，其次使用环境变量
        quick_model_id = quick_model or os.getenv("QUICK_MODEL")
        professional_model_id = professional_model or os.getenv("PROFESSIONAL_MODEL")
        humanized_model_id = humanized_model or os.getenv("HUMANIZED_MODEL")
        
        # 验证必要的模型配置
        if not any([quick_model_id, professional_model_id, humanized_model_id]):
            raise ValueError("未配置任何模型ID，请至少设置一个模型的环境变量或传入参数")
        
        # 自定义模型配置
        quick_model_config = ModelConfig(
            model_id=quick_model_id,
            temperature=float(os.getenv("QUICK_MODEL_TEMPERATURE", "0.1")),
            max_tokens=int(os.getenv("QUICK_MODEL_MAX_TOKENS", "500"))
        ).with_json_response()
        
        professional_model_config = ModelConfig(
            model_id=professional_model_id,
            temperature=float(os.getenv("PROFESSIONAL_MODEL_TEMPERATURE", "0.3")),
            max_tokens=int(os.getenv("PROFESSIONAL_MODEL_MAX_TOKENS", "2048"))
        )
        
        humanized_model_config = ModelConfig(
            model_id=humanized_model_id,
            temperature=float(os.getenv("HUMANIZED_MODEL_TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv("HUMANIZED_MODEL_MAX_TOKENS", "1500"))
        )
        
        # 创建LLM客户端
        instance.quick_reply_llm = OpenRouterLLMClient(
            openrouter_config, quick_model_config, LLMType.QUICK_REPLY
        )
        instance.professional_llm = OpenRouterLLMClient(
            openrouter_config, professional_model_config, LLMType.PROFESSIONAL_KNOWLEDGE
        )
        instance.humanized_llm = OpenRouterLLMClient(
            openrouter_config, humanized_model_config, LLMType.HUMANIZED
        )
        
        logger.info("自定义双模型工作流程初始化完成")
        logger.info(f"快速回复模型: {quick_model_id}")
        logger.info(f"专业知识模型: {professional_model_id}")
        logger.info(f"拟人化模型: {humanized_model_id}")
        
        return instance
    
    def classify_intent(self, user_input: UserInput) -> IntentResult:
        
        json_format = r'{"intent": "意图分类", "products": ["产品1", "产品2"], "body_parts": ["部位1", "部位2"]}'
        
        # 构建意图分类提示词
        prompt = f"""
        ## 角色
        - 你是一名医美机构【北京梅朵】的专业医美咨询师，负责识别用户在微信群内的问题，并根据意图分类进行精准的划分。

        ## 活动背景信息
        - 活动信息
            + 机构名：北京梅朵医疗美容
            + 机构信息：
            + 主题：夏日超塑减脂爆品特惠
            + 活动规则：正品验真，随时可退，假一赔十
        - 产品信息，钻石超塑
            超塑瘦双下巴280元
            超塑瘦下颌缘280元
            超塑瘦妈妈臀550元
            超塑瘦蝴蝶袖550元
            超塑瘦腰腹（上腹+下腹）1280元
            超塑瘦大腿980元
        
        ## 聊天内容
        - 用户昵称（海）的问题：{user_input.question}
        - 群内所有人聊天上下文：{user_input.context}

        ## 要求
        1. 只根据本次用户问题，判断本次用户问题的意图分类，在意图分类上不进行上下文的扩展；
        2. 根据用户问题、活动信息以及上下文，判断用户咨询的产品以及部位；
        
        
        ## 意图分类选项
        - 咨询案例或者效果：用户咨询产品案例，用户咨询治疗完之后的对比效果；示例问题："这个效果怎么样"，"有没有案例看看"，"治疗完之后自然么"等
        - 活动规则：用户咨询活动规则以及活动相关的内容
        - 机构信息：用户咨询机构信息，包括机构地址，联系方式等
        - 百科知识：用户咨询产品百科知识，百科知识内容包括：产品类别（仪器药品材料）；注册证号；生产企业；产品规格；产品成分（针剂）；产品原理（设备）；产品功效/适应症；同类产品；产品差异；疼痛管理；正品验真；产品合规性；产品操作时长；适用人群；操作前注意事项；操作中注意事项；操作后注意事项；操作后正常反应；项目使用频率；跨项目间隔周期；
        - 照片咨询：用户发送了一张照片，并配有文字描述
        - 风险控制：用户发送涉及抹黑，诋毁，攻击，辱骂，威胁机构等信息
        - 无需回复：类似好的，嗯嗯知道了等；或者对于用户问题的意图不明确；或者所有非医美以及非本次活动相关的内容；
        
        ## 返回格式
        请返回JSON格式，并且只返回 json:{json_format}
        """
        

        response = self.quick_reply_llm.call(prompt)
        # 打印用户问题以及上下文
        logger.info(f"==========\n 用户海问题: {user_input.question} \n 上下文: {user_input.context} \n 返回: {response}")
        # 解析JSON响应
        # try:
        #     # 尝试解析JSON响应
        #     response_data = json.loads(response)
            
        #     # 验证响应格式
        #     # if not isinstance(response_data, dict) or "intent" not in response_data or "products" not in response_data:
        #     #     raise ValueError("响应格式不正确")
            
        #     # 映射意图分类字符串到枚举
        #     intent_mapping = {
        #         "无需回复": IntentClassification.NO_REPLY,
        #         "咨询案例或者效果": IntentClassification.EFFICACY_CASE,
        #         "活动规则": IntentClassification.ACTIVITY_RULE,
        #         "百科知识": IntentClassification.ENCYCLOPEDIA,
        #         "照片咨询": IntentClassification.PHOTO_CONSULTATION,
        #         "风险控制": IntentClassification.RISK_CONTROL
        #     }
            
        #     intent_str = response_data["intent"]
        #     intent = intent_mapping.get(intent_str, IntentClassification.NO_REPLY)
        #     products = response_data.get("products", [])
        #     body_parts = response_data.get("body_parts", [])

        #     logger.info(f"意图分类成功: {intent_str}, 产品: {products}")
            
        #     return IntentResult(
        #         intent=intent,
        #         products=products,
        #         body_parts=body_parts
        #     )
            
        # except (json.JSONDecodeError, ValueError, KeyError) as e:
        #     logger.error(f"解析意图分类JSON响应失败: {e}")
        #     logger.error(f"原始响应: {response}")
            
        #     # 当解析失败时返回默认的无需回复结果
        #     return IntentResult(
        #         intent=IntentClassification.NO_REPLY,
        #         products=[],
        #         body_parts=[]
        #     )
    
    def _record_time(self, stage: str) -> None:
        """记录某个阶段的耗时"""
        if self.start_time is None:
            self.start_time = time.time()
        current_time = time.time()
        elapsed = current_time - self.start_time
        self.time_stats[stage] = elapsed
        logger.info(f"{stage}耗时: {elapsed:.2f}秒")

    def handle_encyclopedia_intent(self, user_input: UserInput, products: List[str], body_parts: List[str]) -> Dict[str, str]:
        """
        处理百科知识意图：
        1. 调用专业知识LLM生成专业版本回复
        2. 调用拟人化LLM生成拟人化版本回复
        """
        # 构建专业知识查询提示词
        professional_prompt = f"""
        请基于以下信息生成专业的产品知识回复：
        
        用户问题：{user_input.question}
        上下文：{user_input.context}
        咨询部位：{', '.join(body_parts)}
        咨询产品：{', '.join(products)}
        
        可以从以下的维度中选择适合的维度提供专业回复：
        - 产品类别（仪器药品材料）
        - 注册证号
        - 生产企业
        - 产品规格
        - 产品成分（针剂）
        - 产品原理（设备）
        - 产品功效/适应症
        - 同类产品
        - 产品差异
        - 疼痛管理
        - 正品验真
        - 产品合规性
        - 产品操作时长
        - 适用人群
        - 操作前注意事项
        - 操作中注意事项
        - 操作后注意事项
        - 操作后正常反应
        - 项目使用频率
        - 跨项目间隔周期
        
        请提供准确、专业的医美知识回复。
        """
        
        # 调用专业知识LLM
        professional_response = self.professional_llm.call(professional_prompt)
        self._record_time("专业回复生成完成")
        
        # 构建拟人化提示词
        humanized_prompt = f"""
        ## 角色
        - 你是一名医美机构【北京梅朵{变量}】的专业医美咨询师，负责在企微群内回复用户，从知识库内容中提炼回复，擅长以专业性角度，口语化回复问题。
        
        ## 活动背景信息
        - 活动信息
            + 机构名：{变量}
            + 机构信息：{变量}
            + 主题：{变量}
            + 活动规则：{变量}
        - 产品信息
            {变量}
            {产品名称:润致娃娃针;所用仪器、药品、材料:润致娃娃针;价格：1999/3支;涉及案例编号：343,2366,123,5622,679005}

        ## 知识库
        - 专业回复内容：{professional_response}
        
        ## 用户问题相关
        - 上下文：{user_input.context}
        - 用户问题：{user_input.question}
        
        ## 回复要求
        - 涉及到用户对比的问题，回复内容突出我们产品信息，扬长避短，但不过分夸张，来达成售卖目的
        - 以群内咨询客服的口吻进行肯定性回复，不需要反问用户
        - 要求回复内容从知识库中进行提炼，并且问答呈现鼓励积极性和真实性
        - 使用口语化表达，避免过于正式的医学术语
        - 句式长短结合，避免过于规整；适当进行换行便于用户阅读
        - 回复内容在50-100字以内

        ## 禁止
        - 回复话术禁止建议联系客服
        - 回复中禁止询问客户
        - 禁止提及活动背景信息中不存在的优惠信息，赠品信息等
        - 用户咨询的优惠信息完全以活动背景信息中包含的信息进行回复，禁止拓展

        ## 示例
        问题：我最近想要做这个听朋友说有些疼。。。
        回答：姐妹，热玛吉的疼痛感因人而异，虽然确实会有短暂刺痛，但全程医生会调整能量参数，配合冷敷舒缓，绝大多数姐妹都能轻松耐受~ 术后效果超惊艳，冲就完事啦！

        问题：热超或者热玛吉需要几天恢复时间能上日常妆
        回答：无创类表皮治疗其实次日就可以正常上淡妆的，但是一般建议72H后再正常化妆，一是给到皮肤一定恢复时间，二是治疗后恢复期间可能会有轻微干燥的情况，上妆状态也不会很好~

        问题：我上次打的瑞兰，这次买了需要囤多久才能打
        回答：姐妹可以先囤着哈，一般瑞蓝需要半年以上，不过也得看你的吸收效果哈，可以约面诊看一下吸收效果
        """
        
        # 调用拟人化LLM
        humanized_response = self.humanized_llm.call(humanized_prompt)
        self._record_time("拟人化回复生成完成")
        logger.info(f"拟人化回复: {humanized_response}")
        return {
            "professional_response": professional_response,
            "humanized_response": humanized_response
        }
    
    def process_user_input(self, user_input: UserInput) -> Optional[Dict[str, Any]]:
        """
        3. 根据意图分类，调用不同的工作流程
        主流程：处理用户输入并返回相应结果
        """
        self.start_time = time.time()
        self.time_stats = {}
        logger.info(f"开始处理用户输入: {user_input.question}")
        
        # 步骤2：意图分类和产品识别
        self._record_time("开始处理")
        intent_result = self.classify_intent(user_input)
        self._record_time("意图分类完成")
        
        # 步骤3：根据意图分类执行不同逻辑
        if intent_result.intent == IntentClassification.NO_REPLY:
            logger.info("无需回复")
            self._record_time("处理完成")
            return None
        
        elif intent_result.intent == IntentClassification.EFFICACY_CASE:
            logger.info("案例咨询，暂不处理")
            self._record_time("处理完成")
            return None
        
        elif intent_result.intent == IntentClassification.ACTIVITY_RULE:
            logger.info("活动规则咨询，暂不处理")
            self._record_time("处理完成")
            return None
        
        elif intent_result.intent == IntentClassification.ENCYCLOPEDIA:
            logger.info("百科知识咨询，调用双模型工作流程")
            responses = self.handle_encyclopedia_intent(user_input, intent_result.products, intent_result.body_parts)
            self._record_time("百科知识处理完成")
            result = {
                "intent": intent_result.intent.value,
                "products": intent_result.products,
                "time_stats": self.time_stats,
                **responses
            }
            self._record_time("处理完成")
            return result
        
        elif intent_result.intent == IntentClassification.PHOTO_CONSULTATION:
            logger.info("照片咨询，暂不处理")
            self._record_time("处理完成")
            return None
        
        else:
            logger.warning(f"未知意图分类: {intent_result.intent}")
            self._record_time("处理完成")
            return None


def process_csv_file(file_path: str) -> None:
    """处理CSV文件中的问题，严格按照文件行顺序逐行处理"""
    try:
        # 加载配置
        config = load_env_config()
        
        # 初始化工作流程
        workflow = DoubleModelWorkflow(config)
        
        # 删除已存在的结果文件
        result_file = "results_all.csv"
        if os.path.exists(result_file):
            os.remove(result_file)
            logger.info(f"已删除旧的结果文件: {result_file}")
        
        # 读取CSV文件，处理BOM和空格
        df = pd.read_csv(file_path, encoding='utf-8-sig')
        df.columns = df.columns.str.strip()
        
        # 验证必要的列是否存在
        required_columns = ['产品', '问题']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise ValueError(f"CSV文件格式错误：缺少必要的列（{', '.join(missing_columns)}）")
        
        # 准备结果列表
        results = []
        total_rows = len(df)
        
        # 严格按照CSV文件的行顺序逐行处理
        for index, row in df.iterrows():
            if index > 5:
                break
                
            try:
                # 获取问题和产品信息
                question = row['问题'].strip()
                product_name = row['产品'].strip()
                
                if not question or not product_name:
                    logger.warning(f"跳过第 {index + 1} 行：空问题或空产品")
                    continue
                    
                logger.info(f"\n处理第 {index + 1}/{total_rows} 行 - 产品: {product_name}, 问题: {question}")
                
                # 获取分类信息（如果存在）
                category = row.get('问题分类', '未分类')
                
                # 创建用户输入对象，将产品和问题组合
                combined_question = f"{product_name} {question}"
                user_input = UserInput(question=combined_question)
                
                # 处理问题
                start_time = time.time()
                intent_result = workflow.process_user_input(user_input)
                end_time = time.time()
                total_seconds = end_time - start_time
                
                # 记录结果
                result = {
                    '产品': product_name,
                    '问题分类': category,
                    '问题': question,
                    '拟人化回复输出': intent_result.get('humanized_response', '') if intent_result else '',
                    '意图识别输出': intent_result.get('intent', '') if intent_result else '',
                    '百科输出': intent_result.get('professional_response', '') if intent_result else '',
                    '执行秒数': round(total_seconds, 2)  # 只保留总执行秒数，保留两位小数
                }
                results.append(result)
                
                # 每处理完一行就立即写入文件，避免内存占用过大
                if index == 0:
                    # 第一行，创建新文件并写入表头
                    pd.DataFrame([result]).to_csv(result_file, index=False, encoding='utf-8-sig')
                else:
                    # 追加模式写入，不包含表头
                    pd.DataFrame([result]).to_csv(result_file, mode='a', header=False, index=False, encoding='utf-8-sig')
                
                logger.info(f"已保存第 {index + 1} 行结果到: {result_file}")
                
                
            except Exception as e:
                logger.error(f"处理第 {index + 1} 行时出错: {str(e)}", exc_info=True)
                # 记录错误行到单独的文件
                error_file = "error_rows.csv"
                error_df = pd.DataFrame([{
                    '行号': index + 1,
                    '产品': product_name if 'product_name' in locals() else '',
                    '问题': question if 'question' in locals() else '',
                    '错误信息': str(e)
                }])
                if not os.path.exists(error_file):
                    error_df.to_csv(error_file, index=False, encoding='utf-8-sig')
                else:
                    error_df.to_csv(error_file, mode='a', header=False, index=False, encoding='utf-8-sig')
                continue
        
        logger.info(f"\n所有行处理完成，共处理 {len(results)}/{total_rows} 行")
        
    except Exception as e:
        logger.error(f"处理CSV文件时出错: {str(e)}", exc_info=True)
        raise

def main():
    """主函数"""
    try:
        # 处理CSV文件
        csv_file = "qa_test.csv"
        if not os.path.exists(csv_file):
            logger.error(f"找不到CSV文件: {csv_file}")
            return
            
        logger.info(f"开始处理CSV文件: {csv_file}")
        process_csv_file(csv_file)
        logger.info("处理完成")
        
    except Exception as e:
        logger.error(f"程序执行出错: {str(e)}", exc_info=True)
        raise


if __name__ == "__main__":
    main()

