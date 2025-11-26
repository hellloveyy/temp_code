import cv2
import mediapipe as mp
import numpy as np

# 初始化
mp_face_mesh = mp.solutions.face_mesh
mp_selfie_segmentation = mp.solutions.selfie_segmentation

face_mesh = mp_face_mesh.FaceMesh(static_image_mode=True, max_num_faces=1, refine_landmarks=True)
segmentation = mp_selfie_segmentation.SelfieSegmentation(model_selection=1)

def get_profile_line(image):
    h, w, _ = image.shape
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    # 1. 获取关键点 (为了定上下界限)
    mesh_results = face_mesh.process(rgb_image)
    if not mesh_results.multi_face_landmarks:
        return image
    
    landmarks = mesh_results.multi_face_landmarks[0].landmark
    # 获取鼻尖(1) 和 下巴(152) 的坐标
    nose_tip = landmarks[1]
    chin = landmarks[152]
    
    y_min = int(nose_tip.y * h)
    y_max = int(chin.y * h)
    
    # 2. 获取分割 Mask
    seg_results = segmentation.process(rgb_image)
    mask = seg_results.segmentation_mask
    # 二值化处理
    _, binary_mask = cv2.threshold(mask, 0.5, 255, cv2.THRESH_BINARY)
    binary_mask = binary_mask.astype(np.uint8)

    # 3. 提取轮廓
    contours, _ = cv2.findContours(binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    
    if not contours:
        return image
        
    # 假设最大的轮廓是人脸
    cnt = max(contours, key=cv2.contourArea)
    
    # 4. 筛选轮廓点 (只取鼻尖到下巴高度之间的点)
    profile_points = []
    for point in cnt:
        px, py = point[0]
        if y_min <= py <= y_max:
            profile_points.append([px, py])
            
    profile_points = np.array(profile_points)

    # 5. 过滤侧面方向 (假设人朝右，取X最大的点；人朝左，取X最小的点)
    # 我们可以通过比较鼻子和耳朵的X坐标来判断朝向，这里简单处理：
    # 将同一高度(Y)下的点归组，取最外侧的那个X
    
    final_line = []
    # 按Y轴排序
    if len(profile_points) > 0:
        # 这里需要更精细的逻辑来剔除后脑勺的点，只保留面部轮廓
        # 简单方法：根据鼻尖的X坐标，只保留靠近鼻尖一侧的轮廓
        nose_x = int(nose_tip.x * w)
        
        # 假设我们只想要“最突出”的一侧
        # 简单逻辑：如果是正侧面，面部轮廓通常是该行像素的最边缘
        # 这里可以加入更多逻辑判断左右脸
        
        # 绘制演示
        cv2.polylines(image, [profile_points], False, (0, 255, 0), 2)

    return image

# 读取并运行
img = cv2.imread('shuziren/用户7-2.jpg')
res = get_profile_line(img)