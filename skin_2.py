# 所有代码以及实现在本文件内部，不新增文件以及配置
# 目标：使用微软的azure模型，调用 o3模型，实现通过本地照片地址以及提示词，生成皮肤检测文本、耗时、token 消耗
# azure 示例代码：
import os
import base64
from openai import AzureOpenAI
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

endpoint = os.getenv("ENDPOINT_URL", "https://soyoung-gpt-o3.openai.azure.com/")
deployment = os.getenv("DEPLOYMENT_NAME", "o3")

# 使用 Entra ID 身份验证初始化 Azure OpenAI 客户端
token_provider = get_bearer_token_provider(
    DefaultAzureCredential(),
    "https://cognitiveservices.azure.com/.default"
)

client = AzureOpenAI(
    azure_endpoint=endpoint,
    azure_ad_token_provider=token_provider,
    api_version="2025-01-01-preview",
)


chat_prompt = [
    {
        "role": "system",
        "content": "你是一个皮肤检测专家，请根据用户提供的照片，分析皮肤状况，并给出具体的建议。"
    },
    {
        "role": "user",
        "content": "请分析这张照片中的皮肤状况，包括：1. 皮肤类型和色调 2. 可见的皮肤问题（如痘痘、色斑、皱纹、干燥等） 3. 皮肤整体健康状况评估 4. 护肤建议 请用专业但易懂的语言描述，并提供具体的建议。"
    }
]

# 如果已启用语音，则包括语音结果
messages = chat_prompt

completion = client.chat.completions.create(
    model=deployment,
    messages=messages,
    max_tokens=100000,
    temperature=0.7,
    top_p=0.95,
    frequency_penalty=0,
    presence_penalty=0,
    stop=None,
    stream=False
)

print(completion.to_json())