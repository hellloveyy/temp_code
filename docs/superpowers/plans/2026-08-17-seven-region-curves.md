# Seven Region Curves Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make every edge of the seven colored face regions independently adjustable with `[[start, end], curvature, direction]` rules.

**Architecture:** Add explicit `curves` rules beside each region's ordered `indices`, then build one dense closed path by resolving each adjacent edge and sampling it with the existing quadratic Bézier helper. Use that same path for fill, outline, and label placement so the visual layers cannot diverge.

**Tech Stack:** Python 3.12, OpenCV, NumPy, MediaPipe, Pillow, unittest.

## Global Constraints

- Every adjacent pair and closing pair has an explicit curve rule.
- Initial curvature is `0.05` for every edge.
- Initial direction is `-1` for every region because all seven current paths are counter-clockwise in image coordinates; each rule remains independently editable.
- Invalid or missing rules fall back to a straight segment.
- Preserve colors, transparency, labels, original canvas size, and `GENERATE_ONLY_SEVEN_REGIONS = True`.
- Do not commit automatically in the existing dirty `main` worktree.

---

### Task 1: Curved closed-path builder

**Files:**
- Modify: `shuziren/drew_face_test.py`
- Test: `test_drew_face_seven_regions.py`

**Interfaces:**
- Consumes: `resolve_pixel_point(...)`, `_build_special_lookup(...)`, and `sample_curved_segment(...)`.
- Produces: `_build_curved_region_path(face_landmarks, point_specs, curve_rules, image_width, image_height, virtual_landmarks) -> list[tuple[int, int]]`.

- [ ] **Step 1: Write a failing path-shape test**

```python
def test_build_curved_region_path_bows_segment_in_configured_direction(self):
    landmarks = [_landmark(0.2, 0.3), _landmark(0.8, 0.3), _landmark(0.5, 0.8)]
    path = drew_face_test._build_curved_region_path(
        landmarks,
        [0, 1, 2, 0],
        [[[0, 1], 0.2, -1]],
        100,
        100,
        virtual_landmarks={},
    )
    top_edge = [point for point in path if 20 <= point[0] <= 80]
    self.assertLess(min(point[1] for point in top_edge), 30)
```

- [ ] **Step 2: Run the focused test and verify red**

Run: `/Users/lizhihua/.venvs/py312/bin/python -m unittest -v test_drew_face_seven_regions.SevenRegionDrawingTests.test_build_curved_region_path_bows_segment_in_configured_direction`

Expected: FAIL because `_build_curved_region_path` does not exist.

- [ ] **Step 3: Implement the path builder**

Resolve vertices and normalized specs together. For each adjacent pair, look up a forward rule, then a reversed rule with inverted direction. Append `sample_curved_segment(... )[:-1]`; use `[start, end][:-1]` when no valid rule exists, and append the first sampled point once to close the result.

- [ ] **Step 4: Run the focused test and verify green**

Run: `/Users/lizhihua/.venvs/py312/bin/python -m unittest -v test_drew_face_seven_regions.SevenRegionDrawingTests.test_build_curved_region_path_bows_segment_in_configured_direction`

Expected: PASS.

### Task 2: Explicit rules for all seven regions

**Files:**
- Modify: `shuziren/drew_face_test.py`
- Test: `test_drew_face_seven_regions.py`

**Interfaces:**
- Consumes: each region's ordered `indices`.
- Produces: `config["curves"]`, a literal list containing one rule for every adjacent edge including the closing edge.

- [ ] **Step 1: Write a failing coverage test**

```python
def test_every_region_edge_has_an_editable_curve_rule(self):
    for config in drew_face_test.SEVEN_REGION_CONFIGS:
        indices = config["indices"]
        vertices = indices[:-1] if indices[0] == indices[-1] else indices
        expected_pairs = {
            (str(vertices[i]), str(vertices[(i + 1) % len(vertices)]))
            for i in range(len(vertices))
        }
        rules = config["curves"]
        actual_pairs = {(str(rule[0][0]), str(rule[0][1])) for rule in rules}
        self.assertEqual(actual_pairs, expected_pairs)
        self.assertEqual(len(rules), len(vertices))
        self.assertTrue(all(rule[1:] == [0.05, -1] for rule in rules))
```

- [ ] **Step 2: Run the focused test and verify red**

Run: `/Users/lizhihua/.venvs/py312/bin/python -m unittest -v test_drew_face_seven_regions.SevenRegionDrawingTests.test_every_region_edge_has_an_editable_curve_rule`

Expected: ERROR or FAIL because `curves` is absent.

- [ ] **Step 3: Add literal curve lists**

For each region, copy its adjacent pairs in order into `curves`. Each entry starts as `[[start, end], 0.05, -1]`; string interpolation specs remain quoted. Include the last unique vertex back to the first vertex.

- [ ] **Step 4: Run the focused and existing tests**

Run: `/Users/lizhihua/.venvs/py312/bin/python -m unittest -v test_drew_face_seven_regions.py`

Expected: all tests pass.

### Task 3: Render fill and outline from the same curved path

**Files:**
- Modify: `shuziren/drew_face_test.py`
- Test: `test_drew_face_seven_regions.py`

**Interfaces:**
- Consumes: `_build_curved_region_path(...)` and `config["curves"]`.
- Produces: `draw_seven_regions_image(...)` using the sampled curve path for `cv2.fillPoly`, `cv2.polylines`, and label bounds.

- [ ] **Step 1: Write a failing renderer test**

Create a black image and a triangular region whose top edge curves outward with `[[[0, 1], 0.3, -1]]`. Assert a pixel above the original straight top edge receives the region's blended fill color; this proves the renderer consumes the curved path rather than only drawing a curved outline.

- [ ] **Step 2: Run the focused test and verify red**

Run: `/Users/lizhihua/.venvs/py312/bin/python -m unittest -v test_drew_face_seven_regions.SevenRegionDrawingTests.test_curved_region_fill_follows_sampled_boundary`

Expected: FAIL because the pixel outside the straight polygon remains unchanged.

- [ ] **Step 3: Switch the renderer to the curved path**

Replace `_resolve_region_polygon(...)` inside `draw_seven_regions_image(...)` with `_build_curved_region_path(...)`, passing `config.get("curves", [])`. Use the returned dense path as the sole polygon array and keep the current straight fallback.

- [ ] **Step 4: Run all focused tests**

Run: `/Users/lizhihua/.venvs/py312/bin/python -m unittest -v test_drew_face_seven_regions.py`

Expected: all tests pass.

- [ ] **Step 5: Generate and inspect the real image**

Run: `/Users/lizhihua/.venvs/py312/bin/python shuziren/drew_face_test.py`

Expected: only `shuziren/美女_seven_regions.jpg` is generated. Inspect all seven closed boundaries for smoothness, correct direction, synchronized fill, and readable labels. If one edge bends the wrong way, change only that literal rule's direction.
