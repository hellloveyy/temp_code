#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
专业医美标注脚本
带有指示线的高级标签效果
"""

import os
import sys
import argparse
from PIL import Image, ImageDraw, ImageFont
import math

def add_professional_labels(image_path, labels, output_path=None):
    """
    添加带指示线的专业标签
    """
    try:
        # 打开图片
        image = Image.open(image_path)
        draw = ImageDraw.Draw(image)
        
        # 获取图片尺寸
        width, height = image.size
        
        # 字体设置
        font_size = max(20, min(width, height) // 30)
        font = None
        
        font_paths = [
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/System/Library/Fonts/STHeiti Light.ttc",
            "/System/Library/Fonts/PingFang.ttc",
        ]
        
        for font_path in font_paths:
            if os.path.exists(font_path):
                try:
                    font = ImageFont.truetype(font_path, font_size)
                    print(f"使用字体: {font_path}")
                    break
                except:
                    continue
        
        if font is None:
            font = ImageFont.load_default()
            print("使用默认字体")
        
        # 标注点位置（面部关键区域的相对坐标）
        annotation_points = [
            (0.35, 0.40),   # 左侧法令纹区域
            (0.65, 0.40),   # 右侧法令纹区域  
            (0.50, 0.35),   # 面部中央
            (0.40, 0.55),   # 左侧下颌
            (0.60, 0.55),   # 右侧下颌
            (0.45, 0.45),   # 鼻翼区域
        ]
        
        # 标签显示位置（远离面部的位置）
        label_positions = [
            (0.10, 0.25),   # 左上外侧
            (0.90, 0.25),   # 右上外侧  
            (0.50, 0.10),   # 顶部中央
            (0.15, 0.70),   # 左下外侧
            (0.85, 0.70),   # 右下外侧
            (0.25, 0.15),   # 左上角
        ]
        
        # 配色方案
        color_schemes = [
            {"bg": "#FF6B6B", "text": "white", "border": "#FF5252", "line": "#FF5252"},      # 珊瑚红
            {"bg": "#4ECDC4", "text": "white", "border": "#26A69A", "line": "#26A69A"},      # 青绿色
            {"bg": "#45B7D1", "text": "white", "border": "#2196F3", "line": "#2196F3"},      # 天蓝色
            {"bg": "#96CEB4", "text": "white", "border": "#66BB6A", "line": "#66BB6A"},      # 薄荷绿
            {"bg": "#FFEAA7", "text": "#2D3436", "border": "#FFD54F", "line": "#FFD54F"},    # 柠檬黄
            {"bg": "#DDA0DD", "text": "white", "border": "#BA68C8", "line": "#BA68C8"},      # 紫罗兰
        ]
        
        padding = 10
        border_width = 2
        
        for i, label in enumerate(labels):
            if i >= len(annotation_points):
                break
                
            # 获取文字尺寸
            bbox = draw.textbbox((0, 0), label, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # 计算标注点位置
            point_x = int(width * annotation_points[i][0])
            point_y = int(height * annotation_points[i][1])
            
            # 计算标签位置
            label_x = int(width * label_positions[i][0])
            label_y = int(height * label_positions[i][1])
            
            # 确保标签不超出边界
            label_x = max(padding, min(label_x, width - text_width - padding * 2))
            label_y = max(padding, min(label_y, height - text_height - padding * 2))
            
            # 获取配色方案
            scheme = color_schemes[i % len(color_schemes)]
            
            # 绘制标注点（小圆点）
            point_radius = 4
            draw.ellipse([
                point_x - point_radius, point_y - point_radius,
                point_x + point_radius, point_y + point_radius
            ], fill=scheme["line"], outline="white", width=1)
            
            # 绘制连接线
            draw.line([
                (point_x, point_y),
                (label_x + text_width // 2, label_y + text_height // 2)
            ], fill=scheme["line"], width=2)
            
            # 绘制标签阴影
            shadow_rect = [
                label_x - padding + 2,
                label_y - padding + 2,
                label_x + text_width + padding + 2,
                label_y + text_height + padding + 2
            ]
            draw.rectangle(shadow_rect, fill="#D0D0D0", outline=None)
            
            # 绘制标签背景
            bg_rect = [
                label_x - padding,
                label_y - padding,
                label_x + text_width + padding,
                label_y + text_height + padding
            ]
            draw.rectangle(bg_rect, fill=scheme["bg"], outline=scheme["border"], width=border_width)
            
            # 绘制文字
            draw.text((label_x, label_y), label, fill=scheme["text"], font=font)
            
            print(f"标注: {label} 点位: ({point_x}, {point_y}) 标签: ({label_x}, {label_y})")
        
        # 保存图片
        if output_path is None:
            base_name = os.path.splitext(image_path)[0]
            extension = os.path.splitext(image_path)[1]
            output_path = f"{base_name}_专业标注{extension}"
        
        image.save(output_path)
        print(f"专业标注完成: {output_path}")
        return output_path
        
    except Exception as e:
        print(f"处理错误: {e}")
        return None

def main():
    parser = argparse.ArgumentParser(description="专业医美标注工具")
    parser.add_argument("image", help="输入图片路径")
    parser.add_argument("-l", "--labels", nargs="+", required=True, help="标签列表")
    parser.add_argument("-o", "--output", help="输出图片路径")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.image):
        print(f"错误: 图片文件不存在 - {args.image}")
        return 1
    
    print(f"处理图片: {args.image}")
    print(f"专业标注: {', '.join(args.labels)}")
    
    result = add_professional_labels(args.image, args.labels, args.output)
    
    if result:
        print("✅ 专业标注完成!")
        return 0
    else:
        print("❌ 处理失败!")
        return 1

if __name__ == "__main__":
    # 直接运行模式
    if len(sys.argv) == 1:
        # 使用预设参数
        image_path = "../images/超声炮面部法令纹.png"
        labels = ["法令纹", "面部下垂"]
        
        print(f"直接模式处理图片: {image_path}")
        print(f"标注标签: {', '.join(labels)}")
        
        result = add_professional_labels(image_path, labels)
        if result:
            print("✅ 专业标注完成!")
        else:
            print("❌ 处理失败!")
    else:
        sys.exit(main())