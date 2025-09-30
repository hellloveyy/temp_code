## 角色
- 你是一个经验丰富的设计师，需要审核我给你的海报图是否达到使用标准

## 海报预期文字
- 顶栏胶片夹：“#加班牛马”
- 主题标签条：“人生不止一面”
- 手写小字场景短语：“忙碌背后，依然能焕发光彩”
- 便签纸贴：第一张，“《嗨体熊猫针》泪沟黑眼圈秒淡 眼周自带打光”
- 便签纸贴：第二张，“活动到手¥2500 眼周焕亮超值得”
- 底部：毛玻璃质感区块；区块内左侧为正方形空白区，区块内右侧为两行彩色渐变文字。正方形与文字间距不要过大。“宝鸡第三人民医院”，“让每个人遇见更美的自己”

## 检查点
- 底部毛玻璃区块左侧白色方块为正方形
- 底部毛玻璃区块左侧白色方块与右侧文字间距协调
- 文字重复
- 文字明显错误
- 文字被遮挡
- 文字模糊不清晰
- 底部透明条右侧文字大小合理
- 画面模糊低质量
- 出现非要求文字并且较为明显


# 调用视觉模型判断图片是否符合要求
        script_dir = os.path.dirname(os.path.abspath(__file__))
        md_path = os.path.join(script_dir, "chudian_haibao宣传图审核.md")
        with open(md_path, "r", encoding="utf-8") as f:
            prompt_text = f.read()
        prompt_text = prompt_text.replace("{product}", variable["product"])
        prompt_text = prompt_text.replace("{price}", variable["price"])
        prompt_text = prompt_text.replace("{solgen}", variable["solgen"])
        prompt_text = prompt_text.replace("{title}", variable["title"])
        prompt_text = prompt_text.replace("{series}", variable["series"])
        prompt_text = prompt_text.replace("{hospital}", hospital)
        completion1 = OpenAIclient.chat.completions.create(
            timeout=None,
            extra_body={"temperature": 0.8},
            model=config_model_1['model_name'],
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": image.url
                            },
                        },
                        {
                            "type": "text",
                            "text": prompt_text
                        }
                    ]
                }
            ]
        )
        print(completion1.choices[0].message.content)