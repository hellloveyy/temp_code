#!/bin/bash
# 图片标签工具快速启动脚本

echo "🎨 图片标签工具集"
echo "=================="

# 检查虚拟环境是否存在
if [ ! -d "env/image_env" ]; then
    echo "❌ 虚拟环境不存在，请先运行安装脚本"
    exit 1
fi

# 激活虚拟环境
source env/image_env/bin/activate

echo "✅ 虚拟环境已激活"
echo ""

# 显示菜单
echo "请选择要运行的脚本："
echo "1. 基础美观标签 (image_labeling.py)"
echo "2. 专业医美标注 (professional_image_labeling.py)" 
echo "3. 通用命令行工具 (universal_image_labeling.py)"
echo "4. 查看使用说明"
echo "5. 退出"

read -p "请输入选项 (1-5): " choice

case $choice in
    1)
        echo "🚀 运行基础美观标签脚本..."
        python scripts/image_labeling.py
        ;;
    2)
        echo "🏥 运行专业医美标注脚本..."
        python scripts/professional_image_labeling.py
        ;;
    3)
        echo "🔧 通用命令行工具使用示例："
        echo "python scripts/universal_image_labeling.py \"图片路径\" -l \"标签1\" \"标签2\""
        echo ""
        echo "请手动运行上述命令，或查看说明文档获取更多选项"
        ;;
    4)
        echo "📖 打开使用说明..."
        if command -v open &> /dev/null; then
            open docs/图片标签说明.md
        else
            echo "请查看 docs/图片标签说明.md 文件"
        fi
        ;;
    5)
        echo "👋 再见！"
        exit 0
        ;;
    *)
        echo "❌ 无效选项，请重新运行脚本"
        exit 1
        ;;
esac

echo ""
echo "✅ 任务完成！生成的图片保存在 images/ 目录中"