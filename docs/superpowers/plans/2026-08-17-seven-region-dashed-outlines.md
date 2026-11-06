# 七区域自适应长虚线 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将七个闭合区域的实线轮廓改为适配不同图片尺寸的 1 像素长虚线，同时完整保留当前区域配置。

**Architecture:** 在七区域绘制模块内增加一个纯函数，根据画布最长边计算虚线长度和间隔。区域仍使用现有曲线路径和连续填充，轮廓改由现有 `draw_dashed_path` 沿完整闭合路径连续绘制；仅七区域调用使用 1 像素非抗锯齿线，以保证实际占用单像素宽度。

**Tech Stack:** Python 3.12、NumPy、OpenCV、unittest、MediaPipe

## Global Constraints

- 不修改 `SEVEN_REGION_CONFIGS` 中当前点位、插值点、曲率、方向、颜色、填充或标签。
- 轮廓线宽固定为 1 像素，不随图片尺寸缩放。
- 虚线长度为 `max(16, round(max_dim * 0.016))`。
- 间隔长度为 `max(7, round(max_dim * 0.0064))`。
- 不恢复或生成其他图片类型。
- 未经用户明确授权不创建 Git 提交。

---

### Task 1: 自适应虚线节奏和单像素区域轮廓

**Files:**
- Modify: `shuziren/drew_face_test.py`
- Test: `test_drew_face_seven_regions.py`

**Interfaces:**
- Consumes: `_build_curved_region_path(...) -> list[list[int, int]]`、`draw_dashed_path(...)`
- Produces: `_calculate_seven_region_dash_pattern(image_width: int, image_height: int) -> tuple[int, int]`
- Extends: `draw_dashed_path(..., line_type=cv2.LINE_AA)`，保持现有调用的默认抗锯齿行为

- [ ] **Step 1: 记录当前测试基线**

Run:

```bash
/Users/lizhihua/.venvs/py312/bin/python -m unittest -v test_drew_face_seven_regions.py
```

Expected: 当前用户自定义曲率可能使旧的“所有曲率均为 0.05/-1”配置断言失败；记录后只修正该过时测试，不改用户配置。

- [ ] **Step 2: 修正过时配置断言并写入失败的绘制行为测试**

将配置覆盖测试改为无向边匹配，并只验证每条曲率规则的结构与合法范围。新增以下行为：

```python
def test_dash_pattern_scales_with_canvas_long_edge(self):
    self.assertEqual(
        drew_face_test._calculate_seven_region_dash_pattern(3328, 4992),
        (80, 32),
    )
    self.assertEqual(
        drew_face_test._calculate_seven_region_dash_pattern(1920, 1080),
        (31, 12),
    )

def test_region_outline_is_dashed_and_one_pixel_wide(self):
    image = np.zeros((200, 200, 3), dtype=np.uint8)
    landmarks = [
        _landmark(0.2, 0.2),
        _landmark(0.8, 0.2),
        _landmark(0.8, 0.8),
        _landmark(0.2, 0.8),
    ]
    configs = [{
        "name": "",
        "indices": [0, 1, 2, 3, 0],
        "curves": [],
        "color": (255, 0, 0),
        "fill_alpha": 0.0,
    }]

    result = drew_face_test.draw_seven_regions_image(
        image,
        SimpleNamespace(face_landmarks=[landmarks]),
        region_configs=configs,
    )

    self.assertEqual(result[40, 48, 0], 255)
    self.assertEqual(result[40, 60, 0], 0)
    self.assertEqual(result[39, 48, 0], 0)
    self.assertEqual(result[41, 48, 0], 0)
```

- [ ] **Step 3: 运行新增测试并确认按预期失败**

Run:

```bash
/Users/lizhihua/.venvs/py312/bin/python -m unittest -v \
  test_drew_face_seven_regions.SevenRegionDrawingTests.test_dash_pattern_scales_with_canvas_long_edge \
  test_drew_face_seven_regions.SevenRegionDrawingTests.test_region_outline_is_dashed_and_one_pixel_wide
```

Expected: FAIL；缩放函数尚不存在，现有区域边界仍为连续实线且宽度大于 1 像素。

- [ ] **Step 4: 实现最小生产代码**

在七区域字体配置后增加：

```python
def _calculate_seven_region_dash_pattern(image_width, image_height):
  max_dim = max(1, int(image_width), int(image_height))
  dash_length = max(16, int(round(max_dim * 0.016)))
  gap_length = max(7, int(round(max_dim * 0.0064)))
  return dash_length, gap_length
```

为现有虚线路径增加可选线型，并在区域绘制中替换实线：

```python
def draw_dashed_path(image, points, color, thickness, dash_length, gap_length,
                     line_type=cv2.LINE_AA):
    # 保留原有节奏逻辑；cv2.line(..., lineType=line_type)

dash_length, gap_length = _calculate_seven_region_dash_pattern(
    image_w, image_h)

draw_dashed_path(
    bgr_image,
    polygon,
    color,
    thickness=1,
    dash_length=dash_length,
    gap_length=gap_length,
    line_type=cv2.LINE_8,
)
```

- [ ] **Step 5: 运行完整测试**

Run:

```bash
/Users/lizhihua/.venvs/py312/bin/python -m unittest -v test_drew_face_seven_regions.py
```

Expected: 全部 PASS。

- [ ] **Step 6: 生成实际图片并检查输出**

Run:

```bash
/Users/lizhihua/.venvs/py312/bin/python \
  /Users/lizhihua/Downloads/temp_code/shuziren/drew_face_test.py
```

Expected: 只更新 `shuziren/美女_seven_regions.jpg`；七个区域保持填充，轮廓为比例一致的 1 像素长虚线。
