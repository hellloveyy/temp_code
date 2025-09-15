#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片标签添加脚本
在指定图片上添加文字标签
"""

import os
from PIL import Image, ImageDraw, ImageFont
import sys

def add_labels_to_image(image_path, labels, output_path=None):
    """
    在图片上添加标签
    
    Args:
        image_path (str): 输入图片路径
        labels (list): 标签列表
        output_path (str): 输出图片路径，如果为None则覆盖原图片
    """
    try:
        # 打开图片
        image = Image.open(image_path)
        draw = ImageDraw.Draw(image)
        
        # 获取图片尺寸
        width, height = image.size
        
        # 尝试加载中文字体
        font_size = max(20, min(width, height) // 25)  # 动态调整字体大小
        font = None
        
        # 尝试不同的中文字体路径
        font_paths = [
            "/System/Library/Fonts/STHeiti Medium.ttc",  # macOS中文字体
            "/System/Library/Fonts/STHeiti Light.ttc",   # macOS中文字体备选
            "/System/Library/Fonts/PingFang.ttc",        # macOS PingFang
            "/System/Library/Fonts/Helvetica.ttc",       # macOS备选
            "C:/Windows/Fonts/msyh.ttc",                 # Windows微软雅黑
            "C:/Windows/Fonts/simsun.ttc",               # Windows宋体
            "/usr/share/fonts/truetype/droid/DroidSansFallback.ttf",  # Linux
        ]
        
        for font_path in font_paths:
            if os.path.exists(font_path):
                try:
                    font = ImageFont.truetype(font_path, font_size)
                    print(f"使用字体: {font_path}")
                    break
                except:
                    continue
        
        # 如果没有找到合适的字体，使用默认字体
        if font is None:
            font = ImageFont.load_default()
            print("使用默认字体")
        
        # 预定义的标签位置（相对于图片尺寸的百分比）
        label_positions = [
            (0.15, 0.25),   # 左上区域
            (0.75, 0.20),   # 右上区域  
            (0.85, 0.45),   # 右中区域
            (0.70, 0.75),   # 右下区域
            (0.20, 0.80),   # 左下区域
            (0.45, 0.15),   # 顶部中央
        ]
        
        # 美观的标签配色方案
        color_schemes = [
            {"bg": "#FF6B6B", "text": "white", "border": "#FF5252"},      # 珊瑚红
            {"bg": "#4ECDC4", "text": "white", "border": "#26A69A"},      # 青绿色
            {"bg": "#45B7D1", "text": "white", "border": "#2196F3"},      # 天蓝色
            {"bg": "#96CEB4", "text": "white", "border": "#66BB6A"},      # 薄荷绿
            {"bg": "#FFEAA7", "text": "#2D3436", "border": "#FFD54F"},    # 柠檬黄
            {"bg": "#DDA0DD", "text": "white", "border": "#BA68C8"},      # 紫罗兰
        ]
        
        padding = 8          # 内边距
        border_width = 2     # 边框宽度
        corner_radius = 6    # 圆角半径（模拟效果）
        
        for i, label in enumerate(labels):
            # 获取文字尺寸
            bbox = draw.textbbox((0, 0), label, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # 选择位置和配色
            pos_index = i % len(label_positions)
            color_index = i % len(color_schemes)
            
            # 计算标签位置（基于图片尺寸的百分比）
            rel_x, rel_y = label_positions[pos_index]
            x = int(width * rel_x)
            y = int(height * rel_y)
            
            # 确保标签不会超出图片边界
            x = max(padding, min(x, width - text_width - padding * 2))
            y = max(padding, min(y, height - text_height - padding * 2))
            
            # 获取配色方案
            scheme = color_schemes[color_index]
            
            # 绘制标签阴影（偏移2像素创建阴影效果）
            shadow_rect = [
                x - padding + 2,
                y - padding + 2,
                x + text_width + padding + 2,
                y + text_height + padding + 2
            ]
            draw.rectangle(shadow_rect, fill="#C0C0C0", outline=None)  # 浅灰色阴影
            
            # 绘制主标签背景
            bg_rect = [
                x - padding,
                y - padding,
                x + text_width + padding,
                y + text_height + padding
            ]
            draw.rectangle(bg_rect, fill=scheme["bg"], outline=scheme["border"], width=border_width)
            
            # 绘制文字
            draw.text((x, y), label, fill=scheme["text"], font=font)
            
            print(f"添加标签: {label} 位置: ({x}, {y}) 配色: {scheme['bg']}")
        
        # 保存图片
        if output_path is None:
            # 生成带标签的新文件名
            base_name = os.path.splitext(image_path)[0]
            extension = os.path.splitext(image_path)[1]
            output_path = f"{base_name}_标签{extension}"
        
        image.save(output_path)
        print(f"标签添加完成，输出文件: {output_path}")
        
        return output_path
        
    except Exception as e:
        print(f"处理图片时出错: {e}")
        return None

def main():
    """主函数"""
    # 设置图片路径和标签
    image_path = "../images/超声炮面部法令纹.png"
    labels = ["法令纹", "面部下垂"]
    
    # 检查图片是否存在
    if not os.path.exists(image_path):
        print(f"错误: 图片文件不存在 - {image_path}")
        return
    
    print(f"处理图片: {image_path}")
    print(f"添加标签: {', '.join(labels)}")
    
    # 添加标签
    result = add_labels_to_image(image_path, labels)
    
    if result:
        print("处理完成!")
    else:
        print("处理失败!")

if __name__ == "__main__":
    main() 