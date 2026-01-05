"""
两步风格报告生成器
第一步：使用 openrouter/gemini 分析用户风格
第二步：使用 zenmux/gpt-5.1 生成完整医美报告
"""
from openai import OpenAI
from pathlib import Path
import base64
import json
import time
import re


base_dir = Path(__file__).resolve().parent


def encode_image(filename: str) -> str:
    """将图片编码为 base64 格式"""
    image_path = base_dir / filename
    with image_path.open("rb") as img:
        data = base64.b64encode(img.read()).decode("utf-8")
    # 根据文件扩展名确定 MIME 类型
    ext = image_path.suffix.lower()
    mime_map = {'.jpg': 'jpeg', '.jpeg': 'jpeg', '.png': 'png', '.gif': 'gif', '.webp': 'webp'}
    mime_type = mime_map.get(ext, 'jpeg')
    return f"data:image/{mime_type};base64,{data}"


def load_style_data() -> list:
    """加载风格库数据"""
    style_path = base_dir / "style_data.json"
    with style_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_prompt(filename: str) -> str:
    """加载 prompt 模板"""
    prompt_path = base_dir / filename
    with prompt_path.open("r", encoding="utf-8") as f:
        return f.read()


def find_style_detail(style_data: list, style_type: str) -> str | None:
    """根据风格类型查找详细阐述，找不到返回 None"""
    if not style_type or style_type == "无":
        return None
    for style in style_data:
        if style["风格类型"] == style_type:
            return style["详细风格表现阐述"]
    # 如果没找到精确匹配，尝试模糊匹配
    for style in style_data:
        if style_type in style["风格类型"] or style["风格类型"] in style_type:
            return style["详细风格表现阐述"]
    # 找不到返回 None
    return None


def parse_json_response(response_text: str) -> dict:
    """解析模型返回的 JSON，支持处理不规范格式"""
    # 尝试直接解析
    try:
        return json.loads(response_text)
    except json.JSONDecodeError:
        pass
    
    # 尝试提取 JSON 块
    json_match = re.search(r'\{[^{}]*"风格类型"[^{}]*\}', response_text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group())
        except json.JSONDecodeError:
            pass
    
    # 尝试修复常见问题后解析
    cleaned = response_text.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    if cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    cleaned = cleaned.strip()
    
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # 最后尝试用正则提取字段
        result = {}
        style_match = re.search(r'"风格类型"\s*:\s*"([^"]+)"', response_text)
        if style_match:
            result["风格类型"] = style_match.group(1)
        feature_match = re.search(r'"当前用户提炼的特征"\s*:\s*"([^"]+)"', response_text)
        if feature_match:
            result["当前用户提炼的特征"] = feature_match.group(1)
        position_match = re.search(r'"风格定位"\s*:\s*"([^"]+)"', response_text, re.DOTALL)
        if position_match:
            result["风格定位"] = position_match.group(1)
        
        if result:
            return result
        raise ValueError(f"无法解析返回内容: {response_text[:200]}...")


def step1_analyze_style(front_image: str, style_data: list) -> dict:
    """
    第一步：风格分析
    使用 openrouter/gemini 分析用户照片风格
    返回: {"风格类型": xxx, "当前用户提炼的特征": xxx, "风格定位": xxx}
    """
    print("=" * 50)
    print("第一步：风格分析")
    print("=" * 50)
    
    # 加载并填充 prompt
    style_prompt = load_prompt("三庭五眼看脸_风格.md")
    style_prompt_filled = style_prompt.replace("{style_data}", json.dumps(style_data, ensure_ascii=False, indent=2))
    
    # 调用 openrouter API
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key="",
    )
    
    start_time = time.time()
    response = client.chat.completions.create(
        model="google/gemini-3-flash-preview",
        messages=[
            {
                "role": "system",
                "content": style_prompt_filled
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": encode_image(front_image)
                        }
                    }
                ]
            }
        ],
        extra_body={"reasoning": {"enabled": True}}
    )
    elapsed = time.time() - start_time
    
    response_text = response.choices[0].message.content
    print(f"原始返回:\n{response_text}")
    print(f"Token 使用: {response.usage}")
    print(f"耗时: {elapsed:.2f} 秒")
    
    # 解析返回
    result = parse_json_response(response_text)
    print(f"\n解析结果:")
    print(f"  风格类型: {result.get('风格类型', 'N/A')}")
    print(f"  风格定位: {result.get('风格定位', 'N/A')[:50]}...")
    
    return result


def step2_generate_report(front_image: str, side_image: str, 
                          style_type: str, style_detail: str) -> str:
    """
    第二步：生成完整报告
    使用 zenmux/gpt-5.1 生成医美分析报告
    """
    print("\n" + "=" * 50)
    print("第二步：生成完整报告")
    print("=" * 50)
    
    # 加载并填充 prompt
    report_prompt = load_prompt("三庭五眼看脸_明星.md")
    report_prompt_filled = report_prompt.replace("{user_style}", style_type)
    report_prompt_filled = report_prompt_filled.replace("{style_detail}", style_detail)
    
    # 调用 zenmux API
    client = OpenAI(
        base_url="https://zenmux.ai/api/v1",
        api_key="",
    )
    
    start_time = time.time()
    response = client.chat.completions.create(
        model="openai/gpt-5.1:openai",
        messages=[
            {
                "role": "system",
                "content": report_prompt_filled
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "请根据正面与侧面照片做美学分析。"
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": encode_image(front_image)
                        }
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": encode_image(side_image)
                        }
                    }
                ]
            }
        ],
        extra_body={"reasoning": {"enabled": True}}
    )
    elapsed = time.time() - start_time
    
    report = response.choices[0].message.content
    print(f"Token 使用: {response.usage}")
    print(f"耗时: {elapsed:.2f} 秒")
    
    return report


def insert_style_positioning(report: str, style_positioning: str) -> str:
    """
    在报告最上方插入风格定位
    """
    insert_content = f"风格定位：{style_positioning}\n\n---\n\n"
    return insert_content + report


def generate_full_report(front_image: str, side_image: str) -> str:
    """
    主函数：生成完整的两步报告
    
    Args:
        front_image: 正面照片文件名
        side_image: 侧面照片文件名
    
    Returns:
        完整的医美分析报告
    """
    print("\n" + "=" * 60)
    print("开始生成两步风格报告")
    print(f"正面照片: {front_image}")
    print(f"侧面照片: {side_image}")
    print("=" * 60)
    
    # 1. 加载风格库数据
    style_data = load_style_data()
    print(f"已加载 {len(style_data)} 种风格类型")
    
    # 2. 第一步：风格分析
    step1_result = step1_analyze_style(front_image, style_data)
    
    style_type = step1_result.get("风格类型", "")
    style_positioning = step1_result.get("风格定位", "")
    
    # 3. 根据风格类型查找详细阐述
    style_detail = find_style_detail(style_data, style_type)
    
    # 4. 判断是否继续第二步
    if style_detail is None:
        print("\n" + "=" * 60)
        print(f"风格类型为「{style_type}」，无法匹配风格库数据，跳过第二步")
        print("=" * 60)
        return None
    
    print(f"\n找到风格 [{style_type}] 的详细阐述 ({len(style_detail)} 字)")
    
    # 5. 第二步：生成完整报告
    report = step2_generate_report(front_image, side_image, style_type, style_detail)
    
    # 6. 在报告最上方插入风格定位
    final_report = insert_style_positioning(report, style_positioning)
    
    print("\n" + "=" * 60)
    print("报告生成完成！")
    print("=" * 60)
    
    return final_report


if __name__ == "__main__":
    # 使用示例
    front_image = "用户10.jpg"
    side_image = "用户10.jpg"
    
    # 生成报告
    report = generate_full_report(front_image, side_image)
    
    # 输出报告
    if report:
        print("\n" + "=" * 60)
        print("最终报告")
        print("=" * 60)
        print(report)
    else:
        print("\n未生成报告（风格类型无法匹配）")
