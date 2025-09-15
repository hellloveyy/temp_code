class Product(QianShuModel):
    """产品"""

    name = models.CharField(
        max_length=255, unique=True, db_index=True, help_text="产品名称"
    )
    alias = models.CharField(max_length=255)
    description = models.TextField()
    part_ids = models.CharField(max_length=255)
    effect_ids = models.CharField(max_length=255)


class Part(QianShuModel):
    """部位"""

    name = models.CharField(max_length=255)
    alias = models.CharField(max_length=255)
    source = models.CharField(max_length=50, help_text="来源, 如: 小红书等")


class Effect(QianShuModel):
    """功效"""

    name = models.CharField(max_length=255)
    alias = models.CharField(max_length=255)
    principle = models.TextField(help_text="原理")  # 原理


class Case(QianShuModel):
    """案例"""

    description = models.TextField()
    url = models.CharField(max_length=255)
    tag_ids = models.CharField(max_length=255)
    relation = models.JSONField(null=True)


class PopularScience(QianShuModel):
    """科普"""
    product_id = models.IntegerField(default=0)
    description = models.TextField()
    url = models.CharField(max_length=255, help_text='视频、图片链接')
    type = models.CharField(max_length=255, help_text='类型, 如: 科普视频、产品海报、产品对比、产品案例、产品评价')
    problem_id = models.IntegerField(default=0)


class ProblemAnswer(QianShuModel):
    """问答"""

    product_id = models.IntegerField(default=0)
    product_name = models.CharField(max_length=255)
    problem = models.CharField(max_length=255, db_index=True)
    answer = models.TextField()
    source = models.CharField(max_length=50, help_text="来源, 如: 小红书")


class BaiKe(QianShuModel):
    """产品百科"""

    product_id = models.IntegerField(default=0)
    product_name = models.CharField(max_length=255)
    manufacturer = models.CharField(max_length=128, help_text="生产厂家")
    origin = models.CharField(max_length=128, help_text="产地")
    brand = models.CharField(max_length=128, help_text="品牌商/代理商")
    available_time = models.CharField(max_length=128, help_text="上市时间")
    certification = models.CharField(max_length=128, help_text="认证情况")
    cert_no = models.CharField(max_length=128, help_text="认证编号")
    price_range = models.CharField(max_length=128, help_text="价格区间")
    ingredients = models.CharField(max_length=128, help_text="产品成分")
    features = models.CharField(max_length=128, help_text="产品特点")
    market = models.CharField(max_length=128, help_text="市场定位")
    effects = models.CharField(max_length=255, help_text="功效")
    body_parts = models.CharField(max_length=128, help_text="使用部位")
    method = models.CharField(max_length=128, help_text="治疗方法")
    tech_points = models.CharField(max_length=128, help_text="技术要点")
    group = models.CharField(max_length=64, help_text="使用人群")
    before_op = models.TextField(default="", help_text="术前注意事项")
    after_op = models.TextField(default="", help_text="术后注意事项")