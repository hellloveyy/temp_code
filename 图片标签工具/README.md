# 图片标签工具集

专业的图片标签添加工具，支持中文显示和美观的医美标注效果。

## 📁 项目结构

```
图片标签工具/
├── README.md                 # 项目说明文件（本文件）
├── run.sh                   # 快速启动脚本
├── scripts/                 # 脚本文件目录
│   ├── image_labeling.py           # 基础美观标签脚本
│   ├── universal_image_labeling.py # 通用命令行工具
│   └── professional_image_labeling.py # 专业医美标注脚本
├── docs/                    # 文档目录
│   ├── image_requirements.txt      # Python依赖包
│   └── 图片标签说明.md             # 详细使用说明
├── images/                  # 图片文件目录
│   ├── 超声炮面部法令纹.png         # 原始图片
│   ├── 超声炮面部法令纹_标签.png    # 基础标签效果
│   ├── 超声炮面部法令纹_美观标签.png # 多彩标签效果
│   ├── 超声炮面部法令纹_专业标注.png # 专业标注效果
│   └── 超声炮面部法令纹_专业多标签.png # 专业多标签效果
└── env/                     # Python环境目录
    └── image_env/               # 虚拟环境
```

## 🚀 快速开始

### 1. 使用启动脚本（推荐）
```bash
chmod +x run.sh
./run.sh
```

### 2. 手动运行
```bash
# 激活环境
source env/image_env/bin/activate

# 运行基础标签脚本
python scripts/image_labeling.py

# 运行专业标注脚本
python scripts/professional_image_labeling.py
```

### 3. 命令行工具
```bash
source env/image_env/bin/activate

# 自定义图片和标签
python scripts/universal_image_labeling.py "your_image.png" -l "标签1" "标签2"

# 专业医美标注
python scripts/professional_image_labeling.py "your_image.png" -l "法令纹" "面部下垂"
```

## ✨ 功能特点

- 🎨 **美观设计**: 6种精美配色，分散布局
- 🏥 **专业标注**: 医美行业标准的指示线标注
- 🌏 **中文支持**: 完美支持中文字符显示
- 🔧 **灵活配置**: 支持命令行参数自定义
- 🖼️ **智能布局**: 自动防止标签超出图片边界

## 📖 详细说明

请查看 [docs/图片标签说明.md](docs/图片标签说明.md) 获取完整的使用说明和配置选项。

## 🛠️ 技术支持

- Python 3.7+
- PIL/Pillow 图像处理库
- 跨平台支持（macOS/Windows/Linux）
- 中文字体自动检测

## 📄 许可证

本项目仅供学习和个人使用。