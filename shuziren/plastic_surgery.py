#这是一个基于 Python + OpenCV + MediaPipe 的完整技术实现方案。该方案专为在 Mac（包括 M1/M2 芯片）上运行而设计，侧重于轻量级、无需昂贵GPU的算法实现。
#该方案不使用庞大的 GAN 模型，而是采用工业界常用的局部加权变形算法（Local Warping / Liquify），结合 MediaPipe 的高精度关键点，能够实现“瘦脸”、“大眼”等医美模拟效果。
# 核心技术方案
# 面部感知 (Perception): 使用 Google MediaPipe Face Mesh 提取面部关键点（refine_landmarks=True 时包含虹膜点）。
# 变形引擎 (Deformation Engine): 实现基于“交互式图像变形算法”（Interactive Image Warping）的局部向量场计算。这比全局 MLS 更快，适合模拟具体的整形手术（如推下颌角）。
# 渲染 (Rendering): 使用 OpenCV 的 remap 函数进行亚像素级的纹理重映射。
import cv2
import mediapipe as mp
import numpy as np

class FaceSurgerySimulator:
    def __init__(self):
        # 初始化 MediaPipe Face Mesh
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=True,
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5
        )
        
    def get_landmarks(self, image):
        """获取面部关键点（像素坐标，保留浮点精度）"""
        h, w = image.shape[:2]
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(image_rgb)
        
        if not results.multi_face_landmarks:
            return None
            
        landmarks = []
        for lm in results.multi_face_landmarks[0].landmark:
            landmarks.append((lm.x * w, lm.y * h))
        return np.array(landmarks, dtype=np.float32)

    def local_warp(self, img, center_point, vector, radius, mode='translation'):
        """
        核心变形算法：实现局部液化效果
        img: 输入图像
        center_point: 变形中心 (x, y)
        vector: 变形向量 (dx, dy) 或 缩放比例
        radius: 变形影响半径
        mode: 'translation' (瘦脸/推拉) 或 'scale' (大眼/缩小)
        """
        h, w = img.shape[:2]
        cx, cy = float(center_point[0]), float(center_point[1])
        
        # 1. 创建坐标网格
        # 优化：只在受影响的局部区域计算，大幅提升性能
        min_x = max(0, int(cx - radius))
        max_x = min(w, int(cx + radius))
        min_y = max(0, int(cy - radius))
        max_y = min(h, int(cy + radius))
        
        # 提取局部ROI
        roi = img[min_y:max_y, min_x:max_x]
        roi_h, roi_w = roi.shape[:2]
        if roi_h == 0 or roi_w == 0: return img

        grid_x, grid_y = np.meshgrid(np.arange(roi_w), np.arange(roi_h))
        
        # 相对坐标
        rel_x = grid_x + min_x - cx
        rel_y = grid_y + min_y - cy
        
        # 计算距离平方 (dist^2)
        dist_sq = rel_x**2 + rel_y**2
        radius_sq = radius**2
        
        # 创建掩码：只有在半径内的像素才受影响
        mask = dist_sq < radius_sq
        
        # 计算变形权重 (1 - (r/R)^2)^2
        # 这种权重曲线保证了中心变形最大，边缘平滑过渡为0
        weights = np.zeros_like(dist_sq, dtype=np.float32)
        weights[mask] = (1 - dist_sq[mask] / radius_sq)**2

        # 2. 计算变形映射 (Map Generation)
        map_x = grid_x.astype(np.float32) + min_x
        map_y = grid_y.astype(np.float32) + min_y

        if mode == 'translation':
            # 瘦脸逻辑：将目标像素反向映射回源像素
            # source = target - delta
            dx, dy = vector
            map_x[mask] -= dx * weights[mask]
            map_y[mask] -= dy * weights[mask]
            
        elif mode == 'scale':
            # 大眼逻辑：径向缩放
            # scale > 0 放大, scale < 0 缩小
            scale_factor = vector # 这里 vector 是标量
            # 放大效果：源像素需要更靠近中心 (pulling)
            warp_factor = 1.0 - weights * scale_factor
            map_x[mask] = cx + rel_x[mask] * warp_factor[mask]
            map_y[mask] = cy + rel_y[mask] * warp_factor[mask]

        # 3. 应用重映射 (Remap)
        # 仅对局部区域进行重采样，比全图remap快几十倍
        warped_roi = cv2.remap(img, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        
        # 将变形后的ROI贴回原图
        # 注意：为了平滑边界，可以只更新mask区域，但在remap中已处理连续性
        result = img.copy()
        result[min_y:max_y, min_x:max_x] = warped_roi
        
        return result

    def simulate(self, image_path, output_path, slim_factor=0.3, eye_factor=0.15):
        original = cv2.imread(image_path)
        if original is None:
            print("错误: 无法读取图片")
            return

        print("正在检测面部关键点...")
        landmarks = self.get_landmarks(original)
        if landmarks is None:
            print("未检测到人脸")
            return

        result = original.copy()

        # --- 1. 瘦脸 (V-Line Surgery) ---
        print(f"正在执行瘦脸 (强度: {slim_factor})...")
        # 左脸边缘关键点索引 (MediaPipe)
        left_jaw_idx = 234 
        # 右脸边缘关键点索引
        right_jaw_idx = 454
        # 下巴尖索引
        chin_idx = 152
        
        # 计算面部中心
        face_center = landmarks[2] # 鼻尖附近

        # 左脸内推
        pt = landmarks[left_jaw_idx]
        vector = (face_center - pt) * slim_factor # 指向中心的向量
        radius = np.linalg.norm(pt - landmarks[chin_idx]) * 0.8 # 动态计算影响半径
        result = self.local_warp(result, pt, vector, radius, mode='translation')

        # 右脸内推
        pt = landmarks[right_jaw_idx]
        vector = (face_center - pt) * slim_factor
        radius = np.linalg.norm(pt - landmarks[chin_idx]) * 0.8
        result = self.local_warp(result, pt, vector, radius, mode='translation')


        # --- 2. 大眼 (Eye Enlargement) ---
        print(f"正在执行大眼 (强度: {eye_factor})...")
        left_eye_idx = np.array([33, 133, 160, 159, 158, 144, 145, 153])
        right_eye_idx = np.array([362, 263, 387, 386, 385, 373, 374, 380])

        left_eye_pts = landmarks[left_eye_idx]
        right_eye_pts = landmarks[right_eye_idx]

        left_eye_center = left_eye_pts.mean(axis=0)
        right_eye_center = right_eye_pts.mean(axis=0)

        eye_radius_scale = 1.5
        left_eye_radius = np.linalg.norm(left_eye_pts - left_eye_center, axis=1).max() * eye_radius_scale
        right_eye_radius = np.linalg.norm(right_eye_pts - right_eye_center, axis=1).max() * eye_radius_scale

        # 应用放大
        result = self.local_warp(result, left_eye_center, eye_factor, left_eye_radius, mode='scale')
        result = self.local_warp(result, right_eye_center, eye_factor, right_eye_radius, mode='scale')

        # 保存结果
        cv2.imwrite(output_path, result)
        print(f"处理完成！结果已保存至: {output_path}")

# 使用示例
if __name__ == "__main__":
    simulator = FaceSurgerySimulator()
    # 参数说明: slim_factor (瘦脸力度 0.0-1.0), eye_factor (大眼力度 0.0-0.5)
    simulator.simulate("shuziren/用户5.jpg", "shuziren/用户5-ps.jpg", slim_factor=0.5, eye_factor=0.6)
