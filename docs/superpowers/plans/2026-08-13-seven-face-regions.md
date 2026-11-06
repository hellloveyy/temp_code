# Seven Face Regions Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generate a standalone face image containing seven colored closed regions and Chinese labels within the original canvas.

**Architecture:** Keep the seven-region data in a dedicated configuration, reuse the existing landmark resolver, and add one rendering entry point that composites translucent polygons before drawing Chinese labels. The existing outputs remain unchanged; `main()` only adds one new save operation.

**Tech Stack:** Python, OpenCV, NumPy, MediaPipe landmarks, Pillow, unittest/pytest.

## Global Constraints

- Preserve the original image dimensions.
- Draw seven distinct translucent colors with matching outlines.
- Place full Chinese labels near each region on the outer side of the face.
- Do not change existing drawing outputs.

---

### Task 1: Seven-region rendering

**Files:**
- Modify: `shuziren/drew_face_test.py`
- Create: `test_drew_face_seven_regions.py`

**Interfaces:**
- Consumes: `resolve_pixel_point(face_landmarks, point_spec, w, h, virtual_landmarks)` and `build_virtual_landmarks(face_landmarks)`.
- Produces: `draw_seven_regions_image(rgb_image, detection_result, region_configs=SEVEN_REGION_CONFIGS) -> np.ndarray` and `calculate_region_label_position(...) -> tuple[int, int]`.

- [ ] **Step 1: Write the failing tests**

  Add tests with synthetic landmarks and a real image buffer. Assert that all seven configured fill colors appear after alpha compositing, the returned image keeps its source dimensions, and calculated label boxes stay within image bounds.

- [ ] **Step 2: Run tests to verify they fail**

  Run: `python -m pytest -q test_drew_face_seven_regions.py`

  Expected: collection fails because the seven-region configuration/rendering functions do not exist.

- [ ] **Step 3: Implement the minimal renderer**

  Add the seven point lists, color/name/side configuration, polygon alpha compositing, anti-aliased outlines, Pillow Chinese label drawing, and bounded label positioning. Set `SEVEN_REGIONS_IMAGE_PATH` to `<input stem>_seven_regions.jpg` and repair `IMAGE_PATH` to `shuziren/美女.jpeg`.

- [ ] **Step 4: Run the focused tests**

  Run: `python -m pytest -q test_drew_face_seven_regions.py`

  Expected: all focused tests pass.

### Task 2: Main-flow integration and visual verification

**Files:**
- Modify: `shuziren/drew_face_test.py`

**Interfaces:**
- Consumes: `draw_seven_regions_image(...)`.
- Produces: `shuziren/美女_seven_regions.jpg` when the script runs without a variant argument.

- [ ] **Step 1: Add a failing main-flow assertion**

  Test a small helper that writes the renderer result to the configured independent output path and raises on write failure without touching existing paths.

- [ ] **Step 2: Run the focused test to verify failure**

  Run: `python -m pytest -q test_drew_face_seven_regions.py`

  Expected: failure because the new main-flow save call is absent.

- [ ] **Step 3: Integrate the output**

  Call `draw_seven_regions_image` after detection in the default flow and save it through `cv2.imwrite(SEVEN_REGIONS_IMAGE_PATH, image)`, with a specific error and success message.

- [ ] **Step 4: Verify code and image**

  Run: `python -m pytest -q test_drew_face_seven_regions.py && python shuziren/drew_face_test.py`

  Expected: tests pass and `shuziren/美女_seven_regions.jpg` is created. Inspect the image for correct shapes, colors, transparency, Chinese text, bounds, and overlap.
