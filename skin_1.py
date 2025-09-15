# 单张照片分析
import os
import time
import requests
import json
import warnings
from typing import Dict, Any, Optional
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# 抑制urllib3的SSL警告
warnings.filterwarnings('ignore', message='.*OpenSSL.*')
warnings.filterwarnings('ignore', category=requests.packages.urllib3.exceptions.InsecureRequestWarning)

# 配置requests的SSL验证
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class DeerAPISkinDetector:
    """DeerAPI o3模型皮肤检测器"""
    
    def __init__(self, api_key: Optional[str] = None, use_proxy: bool = False, proxy_url: str = None, verify_ssl: bool = True):
        """初始化DeerAPI配置"""
        self.api_key = api_key or os.getenv("DEERAPI_API_KEY", "")
        self.api_url = "https://api.deerapi.com/v1/chat/completions"
        self.model = "gpt-5"
        self.use_proxy = use_proxy
        self.proxy_url = proxy_url
        self.verify_ssl = verify_ssl
        
        # 配置requests session with retry strategy
        self.session = requests.Session()
        retry_strategy = Retry(
            total=3,  # 总重试次数
            backoff_factor=1,  # 重试间隔
            status_forcelist=[429, 500, 502, 503, 504],  # 需要重试的HTTP状态码
            allowed_methods=["POST"]  # 允许重试的HTTP方法
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # 价格配置 (美元/1M tokens)
        self.input_price = 2.00      # Input tokens
        self.cached_input_price = 0.50  # Cached input tokens  
        self.output_price = 8.00     # Output tokens
        self.exchange_rate = 7.5     # 美元兑人民币汇率

    def __del__(self):
        """析构函数，关闭session"""
        if hasattr(self, 'session'):
            self.session.close()

    def calculate_cost(self, token_usage: Dict[str, int]) -> Dict[str, float]:
        """
        计算token消耗费用
        Args:
            token_usage: 包含prompt_tokens, completion_tokens, total_tokens的字典
        Returns:
            包含各项费用和总费用的字典
        """
        prompt_tokens = token_usage.get('prompt_tokens', 0)
        completion_tokens = token_usage.get('completion_tokens', 0)
        total_tokens = token_usage.get('total_tokens', 0)
        
        # 计算费用 (美元)
        input_cost_usd = (prompt_tokens / 1_000_000) * self.input_price
        output_cost_usd = (completion_tokens / 1_000_000) * self.output_price
        total_cost_usd = input_cost_usd + output_cost_usd
        
        # 转换为人民币
        input_cost_rmb = input_cost_usd * self.exchange_rate
        output_cost_rmb = output_cost_usd * self.exchange_rate
        total_cost_rmb = total_cost_usd * self.exchange_rate
        
        return {
            'input_cost_usd': round(input_cost_usd, 6),
            'output_cost_usd': round(output_cost_usd, 6),
            'total_cost_usd': round(total_cost_usd, 6),
            'input_cost_rmb': round(input_cost_rmb, 3),
            'output_cost_rmb': round(output_cost_rmb, 3),
            'total_cost_rmb': round(total_cost_rmb, 3),
            'prompt_tokens': prompt_tokens,
            'completion_tokens': completion_tokens,
            'total_tokens': total_tokens
        }

    def detect_skin(self, image_url_before: str, image_url_after: str = None, prompt: str = None) -> Dict[str, Any]:
        """
        使用DeerAPI o3模型进行皮肤检测
        Args:
            image_url_before: 第一张照片URL（历史照片或单张照片）
            image_url_after: 第二张照片URL（现在照片，可选）
            prompt: 检测提示词
        Returns:
            包含检测结果、耗时和token消耗的字典
        """
        
        start_time = time.time()
        
        try:
            # 构建消息内容
            content = [{"type": "text", "text": prompt}]
            
            # 添加第一张照片
            content.append({"type": "image_url", "image_url": {"url": image_url_before}, "detail": "high"})
            
            # 如果有第二张照片，则添加
            if image_url_after:
                content.append({"type": "image_url", "image_url": {"url": image_url_after}, "detail": "high"})
            
            # 构建消息
            messages = [
                {
                    "role": "user",
                    "content": content
                }
            ]
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.model,
                "stream": False,
                "messages": messages
            }
            
            print("正在调用DeerAPI...")
            max_retries = 2
            for attempt in range(max_retries + 1):
                try:
                    if attempt > 0:
                        print(f"重试第 {attempt} 次...")
                    
                    timeout_config = (10, 120) if attempt == 0 else (15, 180)
                    response = self.session.post(
                        self.api_url, 
                        headers=headers, 
                        data=json.dumps(payload),
                        timeout=timeout_config,
                        verify=self.verify_ssl
                    )
                    break  # 成功则跳出循环
                    
                except requests.exceptions.Timeout as e:
                    if attempt < max_retries:
                        wait_time = 2 ** attempt  # 指数退避
                        print(f"请求超时，{wait_time}秒后重试...")
                        time.sleep(wait_time)
                        continue
                    else:
                        raise e  # 最后一次重试失败则抛出异常
                        
                except requests.exceptions.RequestException as e:
                    if attempt < max_retries:
                        wait_time = 2 ** attempt
                        print(f"请求失败: {str(e)[:100]}...，{wait_time}秒后重试...")
                        time.sleep(wait_time)
                        continue
                    else:
                        raise e
            
            end_time = time.time()
            elapsed_time = end_time - start_time
            
            if response.status_code == 200:
                data = response.json()
                token_usage = data.get("usage", {})
                
                # 计算费用
                cost_info = self.calculate_cost(token_usage)
                
                result = {
                    "success": True,
                    "detection_result": data["choices"][0]["message"]["content"],
                    "elapsed_time": round(elapsed_time, 2),
                    "token_usage": token_usage,
                    "cost_info": cost_info,
                    "model": self.model,
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                return result
            else:
                return {
                    "success": False,
                    "error": f"HTTP {response.status_code}: {response.text}",
                    "elapsed_time": round(elapsed_time, 2),
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                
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
        print("皮肤检测结果 (DeerAPI)")
        print("="*60)
        
        if result["success"]:
            print(f"检测时间: {result['timestamp']}")
            print(f"耗时: {result['elapsed_time']} 秒")
            print(f"使用模型: {result['model']}")
            print("\nToken消耗统计:")
            if result.get("token_usage"):
                print(f"  提示词Token: {result['token_usage'].get('prompt_tokens', '-')}")
                print(f"  完成Token: {result['token_usage'].get('completion_tokens', '-')}")
                print(f"  总Token: {result['token_usage'].get('total_tokens', '-')}")
            
            # 显示费用信息
            if result.get("cost_info"):
                cost_info = result["cost_info"]
                print("\n费用统计:")
                print(f"  输入费用: ${cost_info['input_cost_usd']:.6f} (¥{cost_info['input_cost_rmb']:.3f})")
                print(f"  输出费用: ${cost_info['output_cost_usd']:.6f} (¥{cost_info['output_cost_rmb']:.3f})")
                print(f"  总费用: ${cost_info['total_cost_usd']:.6f} (¥{cost_info['total_cost_rmb']:.3f})")
            
            print("\n检测结果:")
            print("-" * 40)
            print(result["detection_result"])
        else:
            print(f"检测失败: {result['error']}")
            print(f"耗时: {result['elapsed_time']} 秒")
        
        print("="*60)

def main():
    detector = DeerAPISkinDetector()
    
    # 使用公网图片URL
    image_url_old = "https://static.soyoung.com/sy-pre/1tslrt9dqowtl-1750324200633.jpeg"  # 历史照片
    image_url_now = "https://static.soyoung.com/sy-pre/1ts5sxu3f8d74-1750324200633.jpeg"  # 现在照片
    
    custom_prompt_now = """
#角色
你是一名资深的医美医生，擅长通过只有一张正面面部照片和一张用户的历史照片分析用户的面部情况

#用户信息
- 上次用户面部肤测数据：
    [
        一、炎敏程度（皮肤屏障健康度）
        1. 泛红 70/100  
        说明：面部仅在鼻翼及两颊有零星轻微潮红，不伴明显刺痛或热感；多数时间肤色平稳，提示屏障功能基本正常，但仍略受外界刺激影响。  
        2. 红血丝 85/100  
        说明：肉眼几乎未见明显扩张毛细血管，脸颊皮肤厚度尚可，偶有温差时轻微泛粉，整体属低风险。  
        3. 痤疮 60/100  
        说明：面颊与下颌可见少量闭口和已消退的痘印，现有炎症丘疹极少，属轻-中度粉刺期，油脂控制需加强。

        二、肤色均匀度
        1. 色斑 65/100  
        说明：两颊散在浅褐色雀斑/晒斑及少数炎症后印记，面积小、颜色浅，仍处早期，可经防晒 + 淡斑护肤改善。  
        2. 肤色不均 60/100  
        说明：T 区较亮、U 区略暗，面中部与颧部存在可见色差，普通室内光线下即可察觉，需要做整体提亮及色素代谢管理。

        三、肤质（毛孔、油脂与细腻度）
        1. 黑头 55/100  
        说明：鼻头及鼻翼黑头较集中，已出现点状氧化栓，毛孔口微张；需规律温和溶栓/刷酸。  
        2. 毛孔 50/100  
        说明：鼻侧、颊部靠近鼻翼处毛孔直径明显，可见橘皮感，为轻-中度粗大；与油脂分泌及轻度松弛共同作用。  
        3. T 区出油 45/100  
        说明：额头、鼻梁拍照时已有反光，易午后油光，夏季或久坐空调房更明显；控油、补水需并重。  
        4. U 区出油 70/100  
        说明：脸颊触感相对平衡，仅生理周期或换季时略泛油，整体属轻度。  

        四、衰老指标
        1. 抬头纹 80/100  
        说明：静态几乎不可见，仅抬眉时有浅纹，胶原尚充足，日常防晒 + 轻表情管理即可。  
        2. 鱼尾纹 75/100  
        说明：笑时出现细短纹路，静态基本平滑，属早期表情纹阶段，可配合保湿眼霜或预防性肉毒。  
        3. 眼底细纹 65/100  
        说明：下睑有轻微干纹，熬夜后更明显，需加强保湿与抗氧。  
        4. 眉间纹 80/100  
        说明：静态平整，偶尔皱眉时显现，属可逆阶段。  
        5. 鼻根纹 85/100  
        说明：拍照未见“兔子纹”，问题轻微。  
        6. 面部松弛 70/100  
        说明：苹果肌位置尚饱满，但下颌缘略显圆钝，法令纹轻笑时可见，胶原流失进入早期，需要开始抗老防松弛护理。

        五、肤龄预测
        综合炎敏、色素、毛孔与早期纹路判断：肤龄 ≈ 31-33 岁 
    ]
- 用户皮肤状态：素颜
- 拍摄设备：visit
- 用户近期医美史：无
- 用户近期面诊
    + 面诊时间：2025-06-09 16:49:13
    + 面诊详情：1.主要想改善痘印 建议做抗炎配合相控 不做 ， 已经告知下巴现在痘痘后期会有起痘的风险 今日治疗： 相控微针面部2，主诉：祛斑3，即往史：无。为做过医美项目4，今日未面诊医生，客人有晒斑，雀斑，从十几岁有，鼻头泛红，中度敏感，遗传性黑眼圈，中度眼袋，颜值规划短期，舒敏修复，3～5次，光子6次起，改善泛红，晒斑， 水光推荐 润致，胶原水光3次起，中期规划，热玛吉眼周，fotona眼周，疗程3次起，建议结合，胶原补充3次疗程，长期规划，海菲秀定期清洁，
- 用户性别：女

#要求
1. 第一张照片为用户的历史照片，第二张为当前的用户照片，你需要借鉴第一张照片，分析第二张照片；
2. 分析5个方向：炎敏程度、肤色、肤质、衰老程度、肤龄预测；
    - 每个方向下面又细分为不同的症状以及程度；
    - 每个子项例如泛红都要给到具体的分值，分值在 0-100 分之间；
    - 每个分值给出 1-2 句打分分值解释
3. 炎敏程度：敏感主要反应皮肤屏障的健康状态，通过对用户图像分析，综合考察皮肤红敏、皮下毛细血管充血状态等，进行评估。分值越高，代表皮肤屏障状态越好
    - 泛红：皮肤表面出现异常的红色或红斑，由皮肤血管扩张或炎症反应引起。
        + 轻度：主要以粉刺和闭口为主，伴有少量炎性皮损/经期前后的姨妈痘；
        + 中度：较多粉刺或小脓疱，炎性皮损数量增加
        + 重度：大量炎性皮损（丘疹/脓疱），可能还伴有结节痘，囊肿痘及痤疮瘢痕
    - 红血丝：面部皮肤表层可见的细小血管扩张，呈现红色或紫红色，通常在皮肤较薄，敏感区域，如脸颊，鼻翼缘和下巴等区域，常伴有灼热感或刺痛感。
    - 痤疮：是一种发生在毛囊和皮脂腺慢性炎症性皮肤病，发病机制复杂，主要受激素水平变化，毛囊角化异常，细菌感染，炎症反应，遗传因素及环境和生活方式等影响。
4. 肤色：肤色主要反应皮肤色素的多少，通过对用户图像分析，综合考察皮肤白光图、棕区等，进行评估。分值越高，代表皮肤色素越少，肤色越均匀
    - 色斑：皮肤局部色素沉着，形成颜色深浅不一的斑点或斑片。
        + 轻度：色斑面积较小，散状斑点，数量较少，颜色较浅，多为晒斑或雀斑
        + 中度：色斑面积较大，可能融合成片，颜色较深，常出现在面颊，额头，下巴等多个区域，可能联合黄褐斑一同出现。
        + 重度：色斑面积较大，覆盖面部多个位置，颜色深，呈深褐色，可表现为片状及点状融合性斑片
    - 肤色不均：皮肤表面颜色不均匀。常见原因包括紫外线照射、炎症后色素沉着、内分泌失调、老化、环境污染及不当护肤等。
        + 轻度：局部轻微色差，不明显，仅在特定光线下可见。
        + 中度：色差范围扩大，明显可见，尤其在面部中央区域。
        + 重度：大面积色差，颜色深浅不一，可能伴有色斑或色素沉着，严重影响外观。
5. 肤质：主要反应皮肤的衰老状态，通过对用户图像分析，综合考察皮肤纹路、毛孔数量等，进行评估。分值越高，代表皮肤肤质约细腻
    - 黑头：又称黑头粉刺，是皮肤毛囊口处的角质和皮脂混合物，氧化后呈黑色。其形成原因主要包括皮脂分泌旺盛、角质代谢异常、清洁不当、环境及生活方式因素等。
        + 轻度：鼻部或T区有少量黑头，分布较分散，毛孔无明显扩张。
        + 中度：黑头数量较多，集中在鼻部、额头等部位，毛孔有轻度扩张。
        + 重度：黑头数量多且密集，分布范围广，毛孔明显扩张，可能伴有皮肤粗糙、暗沉。
    - 毛孔：是皮肤表面的小开口，皮脂腺通过毛孔分泌油脂。毛孔粗大可能由遗传、油脂分泌过多、皮肤老化、角质堆积等原因引起。
        + 轻度：毛孔轻微可见，主要分布在T区，无明显扩张。
        + 中度：毛孔明显扩张，主要集中在鼻部和额头，可能伴有油脂分泌增多。
        + 重度：毛孔显著扩张，全脸分布密集，可能伴有皮肤粗糙和油脂分泌过多。
    - T区出油：T区（额头、鼻子、下巴）是皮脂腺分布密集的区域，容易出油。出油过多可能由遗传、荷尔蒙水平、饮食、压力等因素引起。
        + 轻度：T区轻微油光，无明显油腻感。
        + 中度：T区油光明显，可能伴有毛孔扩张和轻微粉刺。
        + 重度：T区油光严重，毛孔显著扩张，可能伴有粉刺或痤疮。
    - U区出油：U区（脸颊、下巴）通常较干燥，但某些情况下也会出油。出油可能由内分泌失调、护肤不当、环境因素等引起。
        + 轻度：U区皮肤正常或偏干，偶尔出油。
        + 中度：U区出油增加，皮肤油光感明显，可能伴有毛孔扩张和轻微粉刺。
        + 重度：U区油光严重，毛孔显著扩张，可能伴有大量粉刺或痤疮。
6. 衰老：主要反应皮肤的衰老状态，通过对用户图像分析，综合考察皮肤纹路、毛孔数量等，进行评估。分值越高，代表皮肤衰老程度越轻。
    - 抬头纹：由于上睑下垂、额肌过度收缩等原因，产生额头横向的皱纹
        + 轻度：静态时纹路不可见，仅动态时见明显表情肌隆起及纹路
        + 中度：静态时可见轻微纹路
        + 重度：静态时可见明显纹路
    - 鱼尾纹：由于眼轮匝肌外侧肌纤维过度收缩、眼周皮肤菲薄，光老化等原因，产生外眼角向外呈放射状的皱纹
        + 轻度：静态时纹路不可见，仅动态时见明显表情肌隆起及纹路
        + 中度：静态时可见轻微纹路
        + 重度：静态时可见明显纹路
    - 眼底细纹：由于眼轮匝肌外侧肌纤维过度收缩、眼周皮肤菲薄，光老化等原因，产生下眼睑斜向外下方的细小皱纹
        + 轻度：静态时纹路不可见，仅动态时见明显表情肌隆起及纹路
        + 中度：静态时可见轻微纹路
        + 重度：静态时可见明显纹路
    - 眉间纹：皱眉时眉间复合肌产生的“川”字形皱纹
        + 轻度：静态时纹路不可见，仅动态时见明显表情肌隆起及纹路
        + 中度：静态时可见轻微纹路
        + 重度：静态时可见明显纹路
    - 鼻根纹：鼻背肌及降眉间肌肉收缩产生的复合皱纹，又称“兔子纹”
        + 轻度：静态时纹路不可见，仅动态时见明显表情肌隆起及纹路
        + 中度：静态时可见轻微纹路
        + 重度：静态时可见明显纹路
    - 面部松弛：皮肤及皮下组织因衰老，胶原，脂肪及骨骼的流失导致面部支撑力下降，表现为软组织移位，皮肤弹性下降，轮廓不清晰等综合表现。
        + 轻度：面部轮廓轻微模糊，鼻唇沟笑时显现，皮肤弹性下降，无明显组织移位。
        + 中度：面部可见苹果肌移位，鼻唇沟加深，下颌缘模糊（双下巴出现），中面部凹陷，口角囊袋彭出等表现
        + 重度：面部整体松垂，面部静态纹路法令纹，木偶纹，眼袋，口角囊袋等明显出现，面颈部分界线完全模糊，眼周严重松弛，静态皱纹严重。
6. 肤龄：通过以上症状判断当前用户的面部年龄    
"""

    custom_prompt_old = """
#角色
你是一名资深的医美医生，擅长通过只有一张正面面部照片分析用户的面部情况，并给出专业的分析报告。

#用户信息
- 用户皮肤状态：素颜
- 拍摄设备：visit
- 用户近期医美史：无
- 用户近期面诊
    + 面诊时间：2025-05-19 16:49:13
    + 面诊详情：无
- 用户性别：女

#要求
1. 分析5个方向：炎敏程度、肤色、肤质、衰老程度、肤龄预测；
    - 每个方向下面又细分为不同的症状以及程度；
    - 每个子项例如泛红都要给到具体的分值，分值在 0-100 分之间；
    - 每个子项分值给出打分分值具体解释，这个解释面相用户，需要通俗易懂；
2. 炎敏程度：敏感主要反应皮肤屏障的健康状态，通过对用户图像分析，综合考察皮肤红敏、皮下毛细血管充血状态等，进行评估。分值越高，代表皮肤屏障状态越好
    - 泛红：皮肤表面出现异常的红色或红斑，由皮肤血管扩张或炎症反应引起。
        + 轻度：主要以粉刺和闭口为主，伴有少量炎性皮损/经期前后的姨妈痘；
        + 中度：较多粉刺或小脓疱，炎性皮损数量增加
        + 重度：大量炎性皮损（丘疹/脓疱），可能还伴有结节痘，囊肿痘及痤疮瘢痕
    - 红血丝：面部皮肤表层可见的细小血管扩张，呈现红色或紫红色，通常在皮肤较薄，敏感区域，如脸颊，鼻翼缘和下巴等区域，常伴有灼热感或刺痛感。
    - 痤疮：是一种发生在毛囊和皮脂腺慢性炎症性皮肤病，发病机制复杂，主要受激素水平变化，毛囊角化异常，细菌感染，炎症反应，遗传因素及环境和生活方式等影响。
3. 肤色：肤色主要反应皮肤色素的多少，通过对用户图像分析，综合考察皮肤白光图、棕区等，进行评估。分值越高，代表皮肤色素越少，肤色越均匀
    - 色斑：皮肤局部色素沉着，形成颜色深浅不一的斑点或斑片。
        + 轻度：色斑面积较小，散状斑点，数量较少，颜色较浅，多为晒斑或雀斑
        + 中度：色斑面积较大，可能融合成片，颜色较深，常出现在面颊，额头，下巴等多个区域，可能联合黄褐斑一同出现。
        + 重度：色斑面积较大，覆盖面部多个位置，颜色深，呈深褐色，可表现为片状及点状融合性斑片
    - 肤色不均：皮肤表面颜色不均匀。常见原因包括紫外线照射、炎症后色素沉着、内分泌失调、老化、环境污染及不当护肤等。
        + 轻度：局部轻微色差，不明显，仅在特定光线下可见。
        + 中度：色差范围扩大，明显可见，尤其在面部中央区域。
        + 重度：大面积色差，颜色深浅不一，可能伴有色斑或色素沉着，严重影响外观。
4. 肤质：主要反应皮肤的衰老状态，通过对用户图像分析，综合考察皮肤纹路、毛孔数量等，进行评估。分值越高，代表皮肤肤质约细腻
    - 黑头：又称黑头粉刺，是皮肤毛囊口处的角质和皮脂混合物，氧化后呈黑色。其形成原因主要包括皮脂分泌旺盛、角质代谢异常、清洁不当、环境及生活方式因素等。
        + 轻度：鼻部或T区有少量黑头，分布较分散，毛孔无明显扩张。
        + 中度：黑头数量较多，集中在鼻部、额头等部位，毛孔有轻度扩张。
        + 重度：黑头数量多且密集，分布范围广，毛孔明显扩张，可能伴有皮肤粗糙、暗沉。
    - 毛孔：是皮肤表面的小开口，皮脂腺通过毛孔分泌油脂。毛孔粗大可能由遗传、油脂分泌过多、皮肤老化、角质堆积等原因引起。
        + 轻度：毛孔轻微可见，主要分布在T区，无明显扩张。
        + 中度：毛孔明显扩张，主要集中在鼻部和额头，可能伴有油脂分泌增多。
        + 重度：毛孔显著扩张，全脸分布密集，可能伴有皮肤粗糙和油脂分泌过多。
    - T区出油：T区（额头、鼻子、下巴）是皮脂腺分布密集的区域，容易出油。出油过多可能由遗传、荷尔蒙水平、饮食、压力等因素引起。
        + 轻度：T区轻微油光，无明显油腻感。
        + 中度：T区油光明显，可能伴有毛孔扩张和轻微粉刺。
        + 重度：T区油光严重，毛孔显著扩张，可能伴有粉刺或痤疮。
    - U区出油：U区（脸颊、下巴）通常较干燥，但某些情况下也会出油。出油可能由内分泌失调、护肤不当、环境因素等引起。
        + 轻度：U区皮肤正常或偏干，偶尔出油。
        + 中度：U区出油增加，皮肤油光感明显，可能伴有毛孔扩张和轻微粉刺。
        + 重度：U区油光严重，毛孔显著扩张，可能伴有大量粉刺或痤疮。
5. 衰老：主要反应皮肤的衰老状态，通过对用户图像分析，综合考察皮肤纹路、毛孔数量等，进行评估。分值越高，代表皮肤衰老程度越轻。
    - 抬头纹：由于上睑下垂、额肌过度收缩等原因，产生额头横向的皱纹
        + 轻度：静态时纹路不可见，仅动态时见明显表情肌隆起及纹路
        + 中度：静态时可见轻微纹路
        + 重度：静态时可见明显纹路
    - 鱼尾纹：由于眼轮匝肌外侧肌纤维过度收缩、眼周皮肤菲薄，光老化等原因，产生外眼角向外呈放射状的皱纹
        + 轻度：静态时纹路不可见，仅动态时见明显表情肌隆起及纹路
        + 中度：静态时可见轻微纹路
        + 重度：静态时可见明显纹路
    - 眼底细纹：由于眼轮匝肌外侧肌纤维过度收缩、眼周皮肤菲薄，光老化等原因，产生下眼睑斜向外下方的细小皱纹
        + 轻度：静态时纹路不可见，仅动态时见明显表情肌隆起及纹路
        + 中度：静态时可见轻微纹路
        + 重度：静态时可见明显纹路
    - 眉间纹：皱眉时眉间复合肌产生的"川"字形皱纹
        + 轻度：静态时纹路不可见，仅动态时见明显表情肌隆起及纹路
        + 中度：静态时可见轻微纹路
        + 重度：静态时可见明显纹路
    - 鼻根纹：鼻背肌及降眉间肌肉收缩产生的复合皱纹，又称"兔子纹"
        + 轻度：静态时纹路不可见，仅动态时见明显表情肌隆起及纹路
        + 中度：静态时可见轻微纹路
        + 重度：静态时可见明显纹路
    - 面部松弛：皮肤及皮下组织因衰老，胶原，脂肪及骨骼的流失导致面部支撑力下降，表现为软组织移位，皮肤弹性下降，轮廓不清晰等综合表现。
        + 轻度：面部轮廓轻微模糊，鼻唇沟笑时显现，皮肤弹性下降，无明显组织移位。
        + 中度：面部可见苹果肌移位，鼻唇沟加深，下颌缘模糊（双下巴出现），中面部凹陷，口角囊袋彭出等表现
        + 重度：面部整体松垂，面部静态纹路法令纹，木偶纹，眼袋，口角囊袋等明显出现，面颈部分界线完全模糊，眼周严重松弛，静态皱纹严重。
6. 肤龄：通过以上症状判断当前用户的面部年龄
    """
    
    print("开始皮肤检测 (DeerAPI)...")
    result = detector.detect_skin(image_url_old, image_url_now, custom_prompt_now)
    detector.print_result(result)

if __name__ == "__main__":
    main() 