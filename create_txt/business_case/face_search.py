"""
DeepFace 人脸数据库比对系统
数据库: huanzhe 文件夹下的人脸照片

face_search.py 默认用 opencv 检测器，兼容中文路径。
自动在 huanzhe/_front_only 下创建仅含 _front.png 的软链接子库，搜索只走这个子集。
--clear 时清除子库缓存；已构建缓存，后续不加 --clear 会更快。
注意事项：
第一次运行会下载 ArcFace 模型（~几百MB），耐心等
第一次会扫描 huanzhe 的 600+ 张图生成 representations_arcface.pkl，可能需要几分钟
如果之后往 huanzhe 加了新照片，跑 --clear 或代码里调 clear_cache()

openpyxl>=3.0.0
deepface>=0.0.93

cd /Users/lizhihua/Downloads/temp_code/create_txt/business_case

arch -arm64 ./face_env/bin/python face_search.py "/Users/lizhihua/Downloads/temp_code/shuziren/张菡1.jpg" --detector opencv


返回结果：
============================================================
DeepFace 人脸搜索
============================================================
目标图片: /Users/lizhihua/Downloads/temp_code/shuziren/用户5.jpg
数据库: huanzhe
模型: ArcFace | 检测器: opencv
------------------------------------------------------------
(已复制到临时文件处理中文路径)
26-01-09 15:53:02 - Found 208 newly added image(s), 0 removed image(s), 0 replaced image(s).
Finding representations: 100%|█████████| 208/208 [00:28<00:00,  7.18it/s]
26-01-09 15:53:31 - There are now 220 representations in ds_model_arcface_detector_opencv_aligned_normalization_base_expand_0.pkl
26-01-09 15:53:32 - Searching /var/folders/jw/dbsd9phd4yz1xrsq3f90krg40000gn/T/tmprogqokml.jpg in 220 length datastore
26-01-09 15:53:32 - find function duration 30.63065814971924 seconds

发现 122 个匹配结果，以下仅显示前 5 个：

1. 20251112204320_front.png
   距离分数: 0.4278 (越小越相似)
   相似度: 37.1%

2. 20251112191902_front.png
   距离分数: 0.4364 (越小越相似)
   相似度: 35.8%

3. 20251118162147_front.png
   距离分数: 0.4508 (越小越相似)
   相似度: 33.7%

4. 20251112185701_front.png
   距离分数: 0.4585 (越小越相似)
   相似度: 32.6%

5. 20251118161658_front.png
   距离分数: 0.4602 (越小越相似)
   相似度: 32.3%

============================================================
"""
import os
import shutil
import tempfile
from deepface import DeepFace
import pandas as pd


def _copy_to_temp(img_path):
    """如果路径包含非ASCII字符，复制到临时文件"""
    try:
        img_path.encode('ascii')
        return img_path, None  # 纯ASCII，不需要复制
    except UnicodeEncodeError:
        # 包含非ASCII字符，复制到临时文件
        ext = os.path.splitext(img_path)[1]
        tmp = tempfile.NamedTemporaryFile(suffix=ext, delete=False)
        tmp.close()
        shutil.copy2(img_path, tmp.name)
        return tmp.name, tmp.name  # 返回临时路径和需要清理的路径


def _ensure_front_only_db(db_path):
    """
    构建仅包含 *_front.png 的数据库目录（使用软链接，便于缓存复用）
    """
    base_db = os.path.abspath(db_path)
    front_dir = os.path.join(base_db, "_front_only")
    if os.path.exists(front_dir):
        shutil.rmtree(front_dir, ignore_errors=True)
    os.makedirs(front_dir, exist_ok=True)

    count = 0
    for f in os.listdir(base_db):
        if not f.lower().endswith("_front.png"):
            continue
        src = os.path.join(base_db, f)
        dst = os.path.join(front_dir, f)
        if not os.path.exists(dst):
            try:
                os.symlink(src, dst)
            except OSError:
                shutil.copy2(src, dst)
        count += 1

    return front_dir, count

# ---------------- 配置区域 ----------------
DB_PATH = "huanzhe"            # 数据库文件夹路径
MODEL_NAME = "ArcFace"         # 推荐: ArcFace, SFace, Facenet512
DETECTOR = "opencv"            # opencv 更快，macOS 无需 TF；可切换 retinaface/mtcnn
DISTANCE_METRIC = "cosine"     # 推荐: cosine (余弦相似度)

# ArcFace + cosine 的常用阈值
THRESHOLD = 0.68


def clear_cache(db_path=DB_PATH, model_name=MODEL_NAME):
    """清除缓存的 pkl 文件（新增照片后需要运行）"""
    pkl_file = os.path.join(db_path, f"representations_{model_name.lower()}.pkl")
    if os.path.exists(pkl_file):
        os.remove(pkl_file)
        print(f"✓ 已删除缓存文件: {pkl_file}")
    else:
        print(f"缓存文件不存在: {pkl_file}")


def search_face(target_img, db_path=DB_PATH, model_name=MODEL_NAME,
                detector=DETECTOR, clear_pkl=False):
    """
    在 huanzhe 数据库中搜索相似人脸
    
    Args:
        target_img: 待识别的照片路径
        db_path: 数据库文件夹
        model_name: 模型名称 (ArcFace, Facenet512, SFace等)
        detector: 检测器 (retinaface, opencv, mtcnn)
        clear_pkl: 是否清除缓存重新建立索引
    
    Returns:
        list: 匹配结果列表 [{'identity': 文件名, 'distance': 分数, 'similarity': 百分比}, ...]
    """
    print(f"\n{'='*60}")
    print(f"DeepFace 人脸搜索")
    print(f"{'='*60}")
    print(f"目标图片: {target_img}")
    print(f"数据库: {db_path}")
    print(f"模型: {model_name} | 检测器: {detector}")
    print("-" * 60)
    
    # 处理中文文件名
    actual_img, tmp_file = _copy_to_temp(target_img)
    if tmp_file:
        print(f"(已复制到临时文件处理中文路径)")

    # 构建仅 front 的数据库目录
    front_db_path, front_count = _ensure_front_only_db(db_path)
    if front_count == 0:
        print("✗ 数据库中没有 *_front.png 文件")
        return []
    effective_db_path = front_db_path

    if clear_pkl:
        clear_cache(effective_db_path, model_name)
    
    try:
        # 核心函数: DeepFace.find
        # 第一次运行会下载模型权重(~几百MB)并生成 .pkl 缓存
        results = DeepFace.find(
            img_path=actual_img,
            db_path=effective_db_path,
            model_name=model_name,
            detector_backend=detector,
            distance_metric=DISTANCE_METRIC,
            enforce_detection=False  # 检测不到脸也不报错
        )
        
        matches = []
        
        if len(results) > 0:
            df = results[0]
            
            if df.empty:
                print("\n>>> 数据库中没有找到相似的人脸。")
            else:
                print(f"\n>>> 发现 {len(df)} 个匹配结果，以下仅显示前 5 个：\n")

                # 获取距离列名（兼容不同 DeepFace 版本）
                candidates = [
                    c for c in df.columns
                    if model_name.lower() in c.lower() or "distance" in c.lower()
                ]
                distance_col = candidates[0] if candidates else f"{model_name}_{DISTANCE_METRIC}"
                
                for i, (_, row) in enumerate(df.iterrows(), 1):
                    file_path = row['identity']
                    score = row.get(distance_col, None)
                    if score is None:
                        continue
                    
                    # 提取文件名
                    person_name = os.path.basename(file_path)
                    
                    # 计算相似度百分比（非严格科学，但直观）
                    similarity = max(0, (1 - score / THRESHOLD) * 100)
                    
                    match_info = {
                        'identity': person_name,
                        'full_path': file_path,
                        'distance': float(score),
                        'similarity': similarity
                    }
                    matches.append(match_info)
                
                # 按距离升序排序（越小越相似）
                matches.sort(key=lambda m: m['distance'])
                top_matches = matches[:5]

                for i, m in enumerate(top_matches, 1):
                    print(f"{i}. {m['identity']}")
                    print(f"   距离分数: {m['distance']:.4f} (越小越相似)")
                    print(f"   相似度: {m['similarity']:.1f}%")
                    print()
                
                # 只返回前 5 个
                matches = top_matches
        else:
            print("\n>>> 未检测到结果。")
        
        print('='*60)
        return matches

    except Exception as e:
        print(f"发生错误: {e}")
        import traceback
        traceback.print_exc()
        return []
    finally:
        # 清理临时文件
        if tmp_file and os.path.exists(tmp_file):
            os.remove(tmp_file)


def batch_search(image_list, db_path=DB_PATH, clear_pkl=False):
    """
    批量搜索多张图片
    
    Args:
        image_list: 图片路径列表
        clear_pkl: 是否清除缓存
    
    Returns:
        dict: {图片路径: 匹配结果列表}
    """
    if clear_pkl:
        clear_cache(db_path)
    
    all_results = {}
    for img_path in image_list:
        matches = search_face(img_path, db_path, clear_pkl=False)
        all_results[img_path] = matches
    
    return all_results


def list_db_faces(db_path=DB_PATH):
    """列出数据库中的所有人脸文件"""
    faces = []
    for f in os.listdir(db_path):
        if f.lower().endswith(('.jpg', '.jpeg', '.png')):
            faces.append(f)
    print(f"数据库中共有 {len(faces)} 张人脸照片")
    return sorted(faces)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='DeepFace 人脸搜索')
    parser.add_argument('target', nargs='?', help='目标图片路径')
    parser.add_argument('--clear', action='store_true', help='清除缓存重新建立索引')
    parser.add_argument('--detector', default=DETECTOR, 
                        choices=['retinaface', 'opencv', 'mtcnn', 'ssd'], 
                        help='检测器')
    parser.add_argument('--model', default=MODEL_NAME,
                        choices=['ArcFace', 'Facenet512', 'SFace', 'VGG-Face', 'Facenet'],
                        help='识别模型')
    parser.add_argument('--list', action='store_true', help='列出数据库中的人脸')
    
    args = parser.parse_args()
    
    if args.list:
        list_db_faces()
    elif args.target:
        search_face(args.target, detector=args.detector, 
                   model_name=args.model, clear_pkl=args.clear)
    else:
        parser.print_help()
