# 医美 AI 实验与业务自动化工具集（temp_code）

本项目汇集了医美场景下的 AI 分析、内容生产和业务自动化实验，主要使用 Python，配合 Flask API、HTML 展示页面和少量 Node.js 工具。覆盖从照片分析、面部标注、模拟效果生成，到客户报告、营销素材、咨询话术和语音处理的多个环节。

仓库采用多个独立脚本组织功能，没有统一的应用入口或完整安装流程。部分脚本依赖业务数据库、云服务和本地素材，部分历史入口尚需修复。下载到其他电脑前，请先阅读[换电脑复现指南](#换电脑复现指南)和[已确认的运行阻塞与差异](#已确认的运行阻塞与差异)。

## 功能介绍

| 模块 | 主要功能 | 代码入口 |
| --- | --- | --- |
| 面部美学分析 | 使用正面、侧面照片及中文提示词生成三庭五眼、风格定位和美学分析报告；Kimi、Gemini 入口支持单次与批量模式 | `shuziren/run_kimi_three_ting_five_eye.py`、`run_gemini35_flash_three_ting_five_eye.py`、`report_with_star.py` |
| 症状与皮肤分析 | 根据图片链接批量提取医美症状，输出 JSONL；另有皮肤分析 API 调用实验 | `batch_face_symptoms_gemini.py`、`skin_1.py`、`azura.py` |
| 人脸检测与标注 | 使用 MediaPipe 绘制关键点、三庭五眼辅助线、面部七区域、曲线与箭头；支持正侧脸判断、局部裁剪和动画导出；提供 3DDFA 重建包装脚本 | `shuziren/drew_face_test.py`、`drew_face_mediapipe.py`、`check_face.py`、`check_face_90.py`、`drew_face_3DDFA.py` |
| 模拟效果与方案生成 | 按男女性别和脸型风格批量生成模拟效果图、美学方案与 HTML 结果页；支持并发、重试、跳过已有结果，以及仅生成图片或方案 | `shuziren/batch_evolink_medical_aesthetic.py` |
| 客户报告展示 | HTML 页面读取本地 JSON 或 Flask API，展示面部报告；另有症状报告预览页 | `shuziren/report_renderer.html`、`customer_symptom_report_preview.html`、`api_server.py` |
| 营销内容与素材 | 生成活动文案、1 对 1 触达话术、小红书内容、案例图和海报；支持二维码定位覆盖、H5 生成与转图、飞书上传及 OSS 上传 | `create_txt/chudian_*.py`、`xiaohongshu.py`、`business_case/`、`H5ToCanvas/` |
| 咨询工作流与模型评测 | 意图分类、产品和部位抽取、专业知识回复及拟人化改写的工作流原型；批量评测记录准确率、耗时、Token 与 Excel 结果 | `double_model/double_model_workflow.py`、`create_txt/intent_batch_test.py`、`comparison_test.py` |
| 语音与辅助工具 | ASR 转写、说话人处理、TTS、按识别结果切分音频、视频任务调用、PPT 图片提取及录音设备调试 | `double_model/asr.py`、`shuziren/tts.py`、`cut_sound.py`、`video.py`、`ppt.py`、`audio-recorder-debug.html` |
| 项目排期原型 | 根据项目疗程和间隔规则调用模型生成 JSON 排期，通过 Flask 接收请求 | 根目录 `server.py`，`POST /json_plan`，端口 `6170` |

模型名称以脚本配置为准，脚本存在不代表对应模型接口仍可使用。MiniMax 分析入口主要通过提示词和照片文字描述提供信息，不应等同于已经验证的图片识别接口。咨询工作流和排期功能的当前限制见后文。

## 目录导航

```text
temp_code/
├── README.md
├── batch_face_symptoms_gemini.py     # 图片链接 → 症状 JSONL
├── requirements_skin.txt            # 部分皮肤分析依赖
├── server.py                        # 项目排期 Flask 原型
├── create_txt/
│   ├── chudian_*.py                  # 触达文案、海报与二维码处理
│   ├── intent_batch_test.py          # 意图识别批量评测
│   ├── business_case/               # 案例素材生成、人脸检索
│   ├── daily_case/                  # 日常案例素材
│   ├── H5ToCanvas/                  # H5 模板、浏览器渲染、OSS 工具
│   ├── utils/                       # 飞书等辅助工具
│   └── SourceHanSansSC-*.otf         # 中文字体
├── double_model/
│   ├── double_model_workflow.py      # 咨询工作流原型
│   ├── asr.py                       # 语音识别及说话人处理
│   └── requirements.txt
├── shuziren/
│   ├── run_*_three_ting_five_eye.py   # 不同模型的分析入口
│   ├── batch_evolink_medical_aesthetic.py
│   ├── drew_face_*.py                # 人脸标注、重建与可视化
│   ├── face_landmarker.task          # MediaPipe 模型文件
│   ├── report_renderer.html
│   ├── customer_symptom_report_preview.html
│   ├── api_server.py
│   ├── requirements_api.txt
│   ├── 模拟照片原图/                 # 批量生成输入
│   └── 模拟照片结果图/               # 图片、方案及结果页
├── test_*.py                         # 根目录单元测试
└── docs/superpowers/                 # 设计与实现记录
```

## 换电脑复现指南

### 1. 建立独立运行环境

建议从 Python 3.11 的独立虚拟环境开始；部分代码使用 Python 3.10+ 类型语法。不同模块依赖的机器学习库和 SDK 不同，必要时为人脸处理、DeepFace 和普通 API 脚本分别建环境。

```bash
git clone https://github.com/hellloveyy/temp_code.git
cd temp_code
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

Windows 的激活命令为 `.venv\Scripts\Activate.ps1`；需要自行安装相应 Python 版本。后文命令默认从仓库根目录执行，并使用已激活环境中的 `python`。虚拟环境不能从旧电脑直接复制，需重新创建。

仓库没有统一的根目录 `requirements.txt` 或 Python 依赖锁文件。以下按模块安装，属于依赖起点，并非整库环境锁定清单：

| 使用范围 | 安装命令 / 补充依赖 |
| --- | --- |
| 报告 API | `python -m pip install -r shuziren/requirements_api.txt` |
| 双模型工作流 | `python -m pip install -r double_model/requirements.txt` |
| 皮肤分析脚本 | `python -m pip install -r requirements_skin.txt`；`skin_1.py` 另需 `requests` |
| Gemini 分析入口 | `python -m pip install google-genai` |
| Kimi、MiniMax、Evolink 等入口 | `python -m pip install openai` |
| 面部标注 / 图像处理 | `python -m pip install mediapipe opencv-python numpy Pillow matplotlib scipy` |
| 文案、海报与 Excel | `python -m pip install openai pandas openpyxl python-dotenv psycopg2-binary requests requests-toolbelt Pillow opencv-python volcengine-python-sdk[ark]` |
| 案例与人脸检索 | `python -m pip install -r create_txt/business_case/requirements.txt`；DeepFace 后端还涉及 TensorFlow/Keras，需按操作系统与硬件匹配版本 |
| H5 渲染与上传 | `python -m pip install selenium beautifulsoup4 alibabacloud-oss-v2 Pillow requests`，另需 Chrome 及兼容的 WebDriver |
| 音频、PPT、缓存工具 | 按需安装 `dashscope pydub python-pptx redis httpx`，音频处理另需系统 FFmpeg |

在 zsh 中安装 SDK 可写为 `python -m pip install 'volcengine-python-sdk[ark]'`，避免方括号被当作通配符。MediaPipe、DeepFace、TensorFlow 及 3DDFA 的版本应在目标电脑单独验证；当前仓库没有记录这些模块的完整已验证版本组合。成功运行所需模块后，可在对应虚拟环境中执行 `python -m pip freeze > requirements.local.txt` 保存版本记录。

Node.js 仅在使用 Puppeteer、Vercel 等工具时需要；项目没有声明 Node 版本，需满足所选包的 `engines` 要求。`package-lock.json` 只约束 Node 依赖，不能还原 Python 环境。`npm run search` 当前入口缺失，不能作为项目启动命令。

### 2. 重新配置账号、服务与环境变量

仓库中的硬编码 Key、Secret 及缓存凭据已清空，保留原有参数和配置结构，**没有统一改为环境变量读取**。换电脑后需要自行申请新 Key，并在实际使用的入口重新填写；空字符串不能调用真实服务。

原本从代码读取凭据的脚本，继续在对应配置位置填写；原本读取环境变量或 `.env` 的脚本，继续使用其原有方式。可以复制 `.env.example` 为本机 `.env`，然后只填写所需模块的配置。各脚本加载方式不同，不能假设所有入口都会自动读取根目录 `.env`，也不能假设环境变量会覆盖历史脚本中的常量。

| 功能 | 需要准备的配置 | 说明 |
| --- | --- | --- |
| 图片症状识别 / Gemini 分析 | `GEMINI_API_KEY`；Gemini 分析入口也支持 `GOOGLE_API_KEY` | 症状批处理脚本使用 `GEMINI_API_KEY`；图片链接需可下载 |
| Kimi 分析 / 批量美学方案 | `MOONSHOT_API_KEY` | 批量方案入口还支持 `MOONSHOT_API_BASE_URL`、`MOONSHOT_MODEL` 等参数 |
| Evolink 模拟图片 | `EVOLINK_API_KEY` | 可设置 `EVOLINK_API_BASE_URL`、`EVOLINK_MODEL`、`EVOLINK_IMAGE_SIZE`；图片和方案都生成时还需 Moonshot 配置 |
| MiniMax 分析 | `run_minimax_m27_highspeed_three_ting_five_eye.py` 的 `build_client()` 中的空 `api_key` | 当前没有读取 `MINIMAX_API_KEY`；需填写新 Key，并检查接口地址、提示词及照片描述 |
| 双模型工作流 | `OPENROUTER_API_KEY`、`QUICK_MODEL`、`PROFESSIONAL_MODEL`、`HUMANIZED_MODEL` | 四项均为必填，不能只提供 API Key；旧示例参数与现实现有差异 |
| 报告数据库 | `CORE_DB_HOST`、`CORE_DB_PORT`、`CORE_DB_USER`、`CORE_DB_PASSWORD`、`CORE_DB_NAME` | `shuziren/db_connect.py` 默认前缀为 `CORE`，端口默认 `5432` |
| 文案 / H5 业务数据库 | `CONTENT_DB_HOST`、`CONTENT_DB_PORT`、`CONTENT_DB_USER`、`CONTENT_DB_PASSWORD`、`CONTENT_DB_NAME` | `create_txt` 下数据库类默认前缀为 `CONTENT`，与报告数据库分开配置 |
| 飞书文件上传 | `FEISHU_APP_ID`、`FEISHU_APP_SECRET` | 同时需要新账号有权访问的群、应用或多维表格；部分辅助脚本仍使用自己的配置常量 |
| ASR 与皮肤接口 | `DASHSCOPE_API_KEY`、`DEERAPI_API_KEY`，按模块选择 | 历史 ASR、TTS 脚本还需检查代码中的服务地址和账号配置 |
| OSS、Google Cloud 等 | 对应云账号、存储桶、地域、权限及认证配置 | OSS、GCP 和其他历史脚本有独立配置，不能仅靠上面的变量统一覆盖 |

`create_txt/model_config.py`、`shuziren/model_config.py` 维护多供应商模型字典，部分脚本直接从中读取配置。迁移前需检查实际使用的供应商、模型名和配置来源。双模型的 `load_env_config()` 当前会逐项记录必填配置，连接真实账号前需先去除敏感配置日志。

重新填写 Key 时，优先核对以下位置：

- `create_txt/model_config.py`、`shuziren/model_config.py`：供应商模型字典中的空凭据字段。
- `create_txt/H5ToCanvas/create_h5_*.py`、`create_txt/business_case/`、`create_txt/daily_case/`：直接调用模型的脚本。
- `shuziren/openrouter.py`、`report_with_star.py`、`run_minimax_m27_highspeed_three_ting_five_eye.py`、`evolink.py`、`tuzi.py`、`drew_line.py`：脚本内客户端或请求头配置。
- `azura.py`、`server.py`、`skin_1.py`、`double_model/asr.py` 等独立入口：客户端、请求头或原有环境变量的配置位置。
- 本机 `.env`、`shuziren/evolink_config.json`：根据 `.env.example` 和 `evolink_config.example.json` 重新准备。

本次也移除了版本管理中的 `.env`、Token 缓存、业务日志和项目 Python 缓存，避免这些副本再次携带凭据。`.gitignore` 不会保护已经跟踪的 Python 源文件；如果在源码中填入新 Key，再次提交前务必清空真实值。已经泄露的旧 Key 需要在对应服务后台禁用或删除，代码清空不会使其自动失效。

数据库连接参数不会自动迁移业务数据。报告 API 需要 PostgreSQL 中已有 `tb_facial_report` 表及相应记录；其结构可参考 [API 旧文档](shuziren/API_README.md)，实际字段以 `api_server.py` 查询为准。文案生成还会查询活动、产品等业务表，需要单独准备数据库结构、数据和访问权限。Redis 脚本同样需要可访问的 Redis 实例。

### 3. 检查素材、路径和系统工具

| 复现影响点 | 已发现的位置 / 现象 | 换电脑需要做什么 |
| --- | --- | --- |
| 当前工作目录 | 多个脚本用 `create_txt/...`、`shuziren/...` 等相对路径；双模型从当前目录找 `.env` 和 `qa_test.csv` | 默认在仓库根目录执行；双模型 CSV 入口应进入 `double_model` 后运行，并在该目录或系统环境准备配置 |
| 写死的用户目录 | `azura.py`、`shuziren/openrouter.py`、`create_txt/H5ToCanvas/test_change.py` 使用 `/Users/lizhihua/...` | 改成目标电脑路径、基于脚本目录的相对路径或可配置参数 |
| 测试中的绝对路径 | `test_customer_symptom_report_preview.py` 写死本机 HTML 路径 | 换电脑运行前改成基于测试文件位置解析的路径 |
| 虚拟环境名称 | `activate_env.sh` 使用 `venv`，`run_chudian.sh` 使用 `.venv` | 与自己创建的环境保持一致，不直接复用旧环境目录 |
| 中文字体 | 海报依赖 `create_txt/SourceHanSansSC-*.otf`；七区域绘图还引用 macOS 系统字体路径 | 保留字体文件；Windows/Linux 上配置实际存在的中文字体，检查文字显示 |
| MediaPipe 模型 | `shuziren/face_landmarker.task` 已纳入版本管理 | 确认下载完整，且启动目录与模型路径匹配 |
| 外部模型仓库 | `3DDFA-V3/` 被 Git 忽略，包装脚本要求外部仓库、权重和 PyTorch | 单独准备 3DDFA-V3 及权重，用 `--repo`、`--python-bin`、`--device` 指定；忽略目录不会随 Git 下载 |
| 原始业务素材 | 照片、音频、二维码、模板、CSV、JSON 与数据库记录由各脚本单独指定 | 检查默认输入是否存在，优先显式指定自己的文件；临时文件和本地新增文件不一定在 GitHub 中 |
| 云端图片和音频 URL | 远程文件可能有权限、有效期或不可公开下载 | 确认新电脑和模型服务均可访问；批量图片入口支持 URL 前缀、上传命令或上传服务解析原图 |
| 浏览器与 FFmpeg | Selenium 需要 Chrome/WebDriver；pydub 处理音频依赖系统 FFmpeg | 在目标系统单独安装，确保驱动匹配、FFmpeg 在 `PATH` 中；首次下载驱动或模型需要联网 |
| 本地 SDK 与系统差异 | 仓库含历史 SDK/产物；`deploy-moni.sh` 使用 zsh 专有语法 | SDK 和工具按新系统重新安装；Windows 上部署脚本需要合适的 zsh 环境或调整脚本 |
| 模型服务可用性 | 各供应商的模型名、权限、额度与接口地址独立配置 | 用小样本验证当前账号与模型；相同提示词也不保证模型输出逐字一致 |

### 4. 建议按这个顺序验证

1. 先启动静态服务器查看现有 JSON 报告，确认文件路径和页面资源完整。
2. 运行本地单元测试，先对照下面记录的已有失败；不要把整库测试自动发现当成所有脚本的离线验证。
3. 配好数据库后验证报告 API，再连接前端。
4. 选择一个模型入口，明确照片、提示词和输出路径，先跑单次请求。
5. 单次输出确认后再运行批量任务，最后接入业务数据库、飞书、OSS、语音或部署流程。

## 常见运行方式

### 查看现有报告页面

在仓库根目录执行：

```bash
python -m http.server 8000 --bind 127.0.0.1
```

- JSON 报告：<http://localhost:8000/shuziren/report_renderer.html>，默认读取 `shuziren/user_data.json`。
- 按报告 ID 查看：<http://localhost:8000/shuziren/report_renderer.html?id=1>，需要数据中存在该 ID。
- 症状报告预览：<http://localhost:8000/shuziren/customer_symptom_report_preview.html>。
- 已生成的批量结果：<http://localhost:8000/shuziren/模拟照片结果图/index.html>，需要先有生成的 `index.html` 及配套图片。

静态页面可在本地加载，报告中的外部图片仍可能需要网络。

### 启动报告 API

安装报告 API 依赖，配置 `CORE_DB_*` 并准备好数据库后，在另一个终端执行：

```bash
python shuziren/api_server.py
```

当前监听端口为 **5002**。前端 API 模式地址为 <http://localhost:8000/shuziren/report_renderer.html?source=api&id=1>，页面中的 `API_BASE_URL` 也指向 `http://localhost:5002`；更改端口或部署到其他主机时需同步调整。

| 方法 | 路径 | 作用 |
| --- | --- | --- |
| GET | `/health` | 健康检查 |
| GET | `/api/reports?limit=10&offset=0&status=3` | 分页及状态过滤 |
| GET | `/api/report/<report_id>` | 报告详情 |
| GET | `/api/user/<user_id>/reports` | 用户报告列表 |

### 批量提取图片症状

先在环境中设置 `GEMINI_API_KEY`。创建自己的 `urls.txt`，每行一个可下载的图片 URL，然后执行：

```bash
python batch_face_symptoms_gemini.py urls.txt -o results.jsonl
```

输入支持 TXT、JSON 和 JSONL；输出包含成功状态、识别结果及失败信息。可通过 `--prompt-file`、`--model`、`--max-retries` 等参数调整。当前默认提示词与一项测试的预期不一致，见下方基线。

### 单次 Gemini 面部分析

安装 `google-genai` 并在系统环境中设置 `GEMINI_API_KEY` 后，替换示例照片路径：

```bash
python shuziren/run_gemini35_flash_three_ting_five_eye.py \
  --single \
  --front-image /path/to/front.jpg \
  --side-image /path/to/side.jpg \
  --output report.md
```

可用 `--prompt` 指定提示词、`--model` 指定账号可用模型。Kimi 和 Gemini 这两个入口默认会运行内置批量组合，应显式使用 `--single` 做首次验证；这里的 `--front-image`、`--side-image` 是本地文件路径，即使参数别名含 `url` 也不能直接传网络地址。Kimi 入口目前另有启动阻塞，尚不能直接照此运行。

### 批量生成模拟图片和方案

准备好 `EVOLINK_API_KEY`，同时生成方案时还需 `MOONSHOT_API_KEY`。安装 `openai` 后先查看选项：

```bash
python shuziren/batch_evolink_medical_aesthetic.py --help
```

- 默认输入：`shuziren/模拟照片原图/`；默认输出：`shuziren/模拟照片结果图/`。
- `--input-dir`、`--output-dir` 指定自己的素材和输出目录。
- `--gender female|male` 选择配置，`--face-styles` 选择风格。
- `--generate-mode all|images|aesthetic` 选择生成范围。
- `--single` 只生成第一张原图、首个风格的美学方案，**不生成图片**。
- `--skip-existing` 跳过已有结果；默认会重新生成并替换。
- `--max-attempts` 默认 `0`，表示持续重试；初次验证可显式指定有限次数。

本机配置文件 `shuziren/evolink_config.json` 被 Git 忽略，若使用该配置应根据 `evolink_config.example.json` 在新机重新准备。默认风格文档当前缺少可解析的“成熟脸”，运行美学方案前需修正或使用有效风格子集。

## 已确认的运行阻塞与差异

以下为当前版本的实际问题，本次 README 整理没有修改这些业务代码：

| 位置 | 当前问题 | 复现前处理 |
| --- | --- | --- |
| `shuziren/run_kimi_three_ting_five_eye.py` | 参数初始化引用未定义的 `DEFAULT_OUTPUT_PATH`，会触发 `NameError` | 补齐默认输出路径后再运行；传 `--output` 也不能绕过参数初始化 |
| `shuziren/面部脸型风格美学.md` / 批量生成脚本 | 默认风格内容解析不到“成熟脸” | 补齐风格内容或调整匹配规则；也可选用已存在的风格 |
| `batch_face_symptoms_gemini.py` | 默认提示词未满足测试要求的症状范围 JSON 嵌入形式 | 明确预期提示词结构后，同步实现与测试 |
| `double_model/double_model_workflow.py` | `classify_intent()` 没有返回解析后的 `IntentResult`；拟人化提示词包含未定义的变量；多个非百科意图仅为占位分支 | 先补齐意图解析、业务变量与所需分支，不能视为已贯通的客服服务 |
| `double_model/simple_demo.py`、`openrouter_config_example.py`、`test_classify_intent.py` | 仍从旧模块名 `double_model` 导入 | 对齐现有 `double_model_workflow.py` 模块及接口 |
| `run_chudian.sh` | 调用不存在的 `create_txt/chudian.py` | 改为实际需要的 `chudian_1v1.py`、`chudian_wenan.py` 或海报入口，并核对依赖 |
| `package.json` | `main` 和 `search` 脚本指向不存在的 `google_search_medical_beauty.js` | 恢复对应文件或更新脚本；`npm install` 不会修复缺失入口 |
| `shuziren/API_README.md` | 旧文档使用 `5001`、`CONTENT_DB_*`，现实现为 `5002`、`CORE_DB_*` | 启动报告服务以本 README 和当前代码为准 |
| 根目录 `server.py` | 排期提示词含固定的 2025 年月历及业务规则 | 在用于其他年份或业务前更新日期与规则，并验证排期结果 |

此外，一些历史脚本在模块顶层直接执行业务调用，不能假设 `import` 或运行名字带 `test` 的脚本都没有外部操作。先检查具体入口，再接入真实服务。

## 本地测试与验证范围

以下根目录单元测试使用本地数据、临时目录或模拟客户端验证核心逻辑，不需要真实模型账号。当前电脑可执行：

```bash
python -m unittest -q \
  test_batch_face_symptoms_gemini \
  test_batch_evolink_medical_aesthetic \
  test_run_kimi_three_ting_five_eye \
  test_run_gemini35_flash_three_ting_five_eye \
  test_customer_symptom_report_preview
```

2026-11-06 在 CPython 3.12.12 下的基线为 **74 项测试：71 项通过、1 项失败、2 项报错**。失败对应症状默认提示词；两项报错分别对应“成熟脸”配置和 Kimi 默认输出路径。迁移到其他电脑后，报告预览测试中的绝对路径还需先调整。

这份基线验证了部分本地逻辑，没有验证真实云模型请求、数据库读写、飞书/OSS、浏览器渲染、音视频模型或跨操作系统安装。仓库尚未提供一次安装即可完整复现所有模块的环境；应逐个模块完成配置和小样本验证。

提交前可另外运行凭据回归检查：

```bash
python -m unittest -q test_no_embedded_api_keys
```

该检查用于拦截项目文件中常见格式的 API Key，不替代对新凭据和其他敏感信息的人工检查。

## 部署与更多文档

`deploy-moni.sh` 会打包模拟照片原图和结果目录，部署至 Vercel 生产环境并绑定域名。使用它需要先生成结果页、安装 Node.js/npm、登录有相应权限的 Vercel 账号，并将 `VERCEL_PROJECT`、`CUSTOM_DOMAIN` 等配置改成自己的目标；默认值属于原有环境，不适合作为新电脑的通用部署目标。

- [意图识别批量测试工具](create_txt/README_意图识别测试工具.md)
- [双模型工作流旧文档](double_model/README.md)：用于了解设计背景，运行参数与模块导入以当前代码及上方问题表为准。
- [面部报告 API 旧文档](shuziren/API_README.md)：表结构等可供参考，端口与数据库前缀差异见上文。
- [设计与实现记录](docs/superpowers/)
