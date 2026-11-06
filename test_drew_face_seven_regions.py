from types import SimpleNamespace
import os
import sys
import tempfile
import unittest

import numpy as np

from shuziren import drew_face_test


def _landmark(x, y):
    return SimpleNamespace(x=x, y=y, z=0.0)


class SevenRegionDrawingTests(unittest.TestCase):

    def test_build_curved_region_path_bows_segment_in_configured_direction(self):
        self.assertTrue(
            callable(getattr(
                drew_face_test, "_build_curved_region_path", None)))
        landmarks = [
            _landmark(0.2, 0.3),
            _landmark(0.8, 0.3),
            _landmark(0.5, 0.8),
        ]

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

    def test_every_region_edge_has_an_editable_curve_rule(self):
        for config in drew_face_test.SEVEN_REGION_CONFIGS:
            self.assertIn("curves", config, config["name"])
            indices = config["indices"]
            vertices = indices[:-1] if indices[0] == indices[-1] else indices
            expected_pairs = {
                tuple(sorted((
                    str(vertices[index]),
                    str(vertices[(index + 1) % len(vertices)]),
                )))
                for index in range(len(vertices))
            }
            rules = config["curves"]
            actual_pairs = {
                tuple(sorted((str(rule[0][0]), str(rule[0][1]))))
                for rule in rules
            }

            self.assertEqual(actual_pairs, expected_pairs, config["name"])
            self.assertEqual(len(rules), len(vertices), config["name"])
            for rule in rules:
                self.assertEqual(len(rule), 3, config["name"])
                self.assertEqual(len(rule[0]), 2, config["name"])
                self.assertGreaterEqual(rule[1], 0.0, config["name"])
                self.assertIn(rule[2], (-1, 1), config["name"])

    def test_all_configured_region_boundary_points_resolve(self):
        landmarks = [_landmark(index / 1000, index / 2000)
                     for index in range(507)]
        for config in drew_face_test.SEVEN_REGION_CONFIGS:
            polygon = drew_face_test._resolve_region_polygon(
                landmarks,
                config["indices"],
                1000,
                2000,
                virtual_landmarks={},
            )
            expected_count = len(config["indices"])
            if config["indices"][0] == config["indices"][-1]:
                expected_count -= 1

            self.assertEqual(len(polygon), expected_count, config["name"])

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

    def test_draw_seven_regions_keeps_canvas_and_renders_every_region_color(self):
        self.assertTrue(
            callable(getattr(drew_face_test, "draw_seven_regions_image", None)))
        image = np.zeros((240, 420, 3), dtype=np.uint8)
        landmarks = []
        configs = []
        colors = [
            (255, 119, 22),
            (194, 194, 19),
            (26, 196, 82),
            (222, 84, 146),
            (22, 140, 250),
            (150, 47, 235),
            (255, 177, 105),
        ]

        for region_index, color in enumerate(colors):
            column = region_index % 4
            row = region_index // 4
            x0 = 0.08 + column * 0.22
            y0 = 0.15 + row * 0.45
            indices = []
            for x, y in ((x0, y0), (x0 + 0.12, y0),
                         (x0 + 0.12, y0 + 0.18), (x0, y0 + 0.18)):
                indices.append(len(landmarks))
                landmarks.append(_landmark(x, y))
            configs.append({
                "name": f"区域{region_index + 1}",
                "indices": indices,
                "color": color,
                "fill_alpha": 0.25,
                "label_side": "top" if row == 0 else "bottom",
            })

        result = drew_face_test.draw_seven_regions_image(
            image,
            SimpleNamespace(face_landmarks=[landmarks]),
            region_configs=configs,
        )

        self.assertEqual(result.shape, image.shape)
        for region_index, color in enumerate(colors):
            column = region_index % 4
            row = region_index // 4
            sample_x = int((0.14 + column * 0.22) * image.shape[1])
            sample_y = int((0.24 + row * 0.45) * image.shape[0])
            expected = np.rint(np.array(color) * 0.25).astype(np.uint8)
            self.assertTrue(
                np.allclose(result[sample_y, sample_x], expected, atol=2))

    def test_curved_region_fill_follows_sampled_boundary(self):
        image = np.zeros((100, 100, 3), dtype=np.uint8)
        landmarks = [
            _landmark(0.2, 0.3),
            _landmark(0.8, 0.3),
            _landmark(0.5, 0.8),
        ]
        configs = [{
            "name": "",
            "indices": [0, 1, 2, 0],
            "curves": [[[0, 1], 0.3, -1]],
            "color": (200, 0, 0),
            "fill_alpha": 0.5,
            "label_side": "top",
        }]

        result = drew_face_test.draw_seven_regions_image(
            image,
            SimpleNamespace(face_landmarks=[landmarks]),
            region_configs=configs,
        )

        self.assertGreater(result[25, 50, 0], 50)

    def test_calculate_region_label_position_clamps_each_side_to_canvas(self):
        self.assertTrue(
            callable(getattr(
                drew_face_test, "calculate_region_label_position", None)))
        polygon = [(2, 2), (98, 2), (98, 78), (2, 78)]
        image_size = (100, 80)
        text_size = (46, 18)

        for side in ("left", "right", "top", "bottom"):
            x, y = drew_face_test.calculate_region_label_position(
                polygon,
                text_size,
                image_size,
                side=side,
                gap=20,
                margin=4,
            )
            self.assertGreaterEqual(x, 4)
            self.assertLessEqual(x, image_size[0] - text_size[0] - 4)
            self.assertGreaterEqual(y, 4)
            self.assertLessEqual(y, image_size[1] - text_size[1] - 4)

    def test_save_seven_regions_image_writes_only_requested_output(self):
        self.assertTrue(
            callable(getattr(drew_face_test, "save_seven_regions_image", None)))
        image = np.zeros((80, 100, 3), dtype=np.uint8)
        landmarks = [
            _landmark(0.2, 0.2),
            _landmark(0.8, 0.2),
            _landmark(0.8, 0.8),
            _landmark(0.2, 0.8),
        ]
        configs = [{
            "name": "测试区域",
            "indices": [0, 1, 2, 3],
            "color": (255, 0, 0),
            "fill_alpha": 0.25,
            "label_side": "top",
        }]

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = os.path.join(temp_dir, "seven_regions.jpg")
            saved_path = drew_face_test.save_seven_regions_image(
                image,
                SimpleNamespace(face_landmarks=[landmarks]),
                output_path,
                region_configs=configs,
            )

            self.assertEqual(saved_path, output_path)
            self.assertTrue(os.path.isfile(output_path))
            written = drew_face_test.cv2.imread(output_path)
            self.assertEqual(written.shape[:2], image.shape[:2])
            self.assertEqual(os.listdir(temp_dir), ["seven_regions.jpg"])

    def test_main_currently_generates_only_the_seven_regions_image(self):
        output_names = {
            "ANNOTATED_IMAGE_PATH": "points.jpg",
            "ANGLE_IMAGE_PATH": "angle.jpg",
            "SEVEN_LINE_IMAGE_PATH": "seven_line.jpg",
            "SEVEN_REGIONS_IMAGE_PATH": "seven_regions.jpg",
            "CIRCLE_IMAGE_PATH": "circle.jpg",
            "SEVEN_CIRCLE_IMAGE_PATH": "seven_circle.jpg",
            "NOSE_IMAGE_PATH": "nose.jpg",
        }
        original_paths = {
            name: getattr(drew_face_test, name) for name in output_names
        }
        original_variant_paths = drew_face_test.POINTS_VARIANT_IMAGE_PATHS
        original_argv = sys.argv

        with tempfile.TemporaryDirectory() as temp_dir:
            try:
                for name, filename in output_names.items():
                    setattr(drew_face_test, name, os.path.join(temp_dir, filename))
                drew_face_test.POINTS_VARIANT_IMAGE_PATHS = {
                    index: os.path.join(temp_dir, f"points_{index}.jpg")
                    for index in (1, 2, 3)
                }
                sys.argv = ["drew_face_test.py"]

                drew_face_test.main()

                self.assertEqual(os.listdir(temp_dir), ["seven_regions.jpg"])
            finally:
                for name, value in original_paths.items():
                    setattr(drew_face_test, name, value)
                drew_face_test.POINTS_VARIANT_IMAGE_PATHS = original_variant_paths
                sys.argv = original_argv


if __name__ == "__main__":
    unittest.main()
