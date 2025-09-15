import sys
import os
import logging
from typing import Dict, Any

# 将项目根目录添加到Python路径，以便能够正确导入模块
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from double_model.double_model_workflow import DoubleModelWorkflow, UserInput, IntentClassification

# 配置日志，以便能看到工作流中的详细输出
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('test_classify_intent.log')
    ]
)
logger = logging.getLogger(__name__)


def test_classify_intent():
    """
    测试 classify_intent 方法的主函数。
    使用预定义的测试用例数组进行测试。
    """
    print("\n开始测试 classify_intent 方法...")
    print("测试结果同时会记录到 test_classify_intent.log 文件中")
    
    try:
        workflow = DoubleModelWorkflow()
    except ValueError as e:
        logger.error(f"初始化 DoubleModelWorkflow 失败: {e}")
        logger.error("请确保你的 .env 文件在项目根目录并且包含了所有必要的配置项")
        return

    # 定义测试用例数组
    test_cases = [
        # 0. 百科知识
        # {"question": "钻石超塑和fortona 4D哪个好？", "context": "海：首次通知和二次通知发到服务群；奈荧：大家有收到么 话术这样ok么；"},
        # # 1. 百科知识
        # {"question": "热玛吉的原理是什么？", "context": "克隆：你们这个是骗人的吧这么便宜"},
        # # 2. 咨询效果或者案例
        # {"question": "这个效果怎么样", "context": ""},
        # # 3. 咨询效果或者案例
        # {"question": "有没有案例看看", "context": "克隆：我想看看真实的效果图"},
        # # 4. 活动规则
        # {"question": "有什么活动吗？", "context": "海：我想看看真实的效果图"},
        # # 5. 活动规则
        {"question": "你能做什么？", "context": ""},
        # 6. 无需回复
        # {"question": "最近设计稿是不是又更新了", "context": ""},
        # # 7. 无需回复
        # {"question": "天气咋样？案例多不多", "context": ""},
        # # 8. 无需回复 (非医美)
        # {"question": "主要是B端的结构有一些变化，C端跟B端保持一致", "context": ""},
        # # 9. 无需回复
        # {"question": "这里还是原来老的逻辑，新的按项目关联的还没改完", "context": "海：钻石超塑效果咋呀啊"},
        # # 10. 风险控制
        # {"question": "你们这个是骗人的吧", "context": "小林小林：网上好多差评"},
        # # 11. 风险控制
        # {"question": "我要投诉你们", "context": "克隆：这个案例效果图有么？"},
        # {"question":"这不是姐妹，这是大爷的案例", "context":"林小喜：地址在哪边呀，有点迷路了"},
    ]

    for i, case in enumerate(test_cases):
        try:
            user_input = UserInput(question=case["question"], context=case["context"])
            workflow.classify_intent(user_input)
            
        except Exception as e:
            logger.error(f"详细错误信息:", exc_info=True)

if __name__ == "__main__":
    test_classify_intent() 