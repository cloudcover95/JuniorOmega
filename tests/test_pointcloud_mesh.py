"""Unit tests for JuniorOmega pointcloud_mesh (real triangulation, culling, OBJ export, honest errors).

Protocol: goldend-osai-omega/1
"""
from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from junioromega import pointcloud_mesh as pcm  # noqa: E402


class PointCloudMeshTests(unittest.TestCase):
    def test_single_point_builds_unit_voxel_cube(self):
        res = pcm.generate_voxel_surface({"points": [(0.1, 0.1, 0.1)]}, voxel_size=0.5)
        self.assertTrue(res["ok"], res)
        self.assertTrue(res["generated"])
        self.assertEqual(res["voxel_count"], 1)
        self.assertEqual(res["vertex_count"], 8)
        self.assertEqual(res["face_count"], 12)  # 6 faces * 2 triangles
        for n in res["normals"]:
            mag = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
            self.assertAlmostEqual(mag, 1.0, places=5)

    def test_adjacent_voxels_cull_shared_interior_face(self):
        res = pcm.generate_voxel_surface([(0.1, 0.1, 0.1), (0.6, 0.1, 0.1)], voxel_size=0.5)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["voxel_count"], 2)
        # 2 cubes = 12 quads - 2 culled shared faces = 10 quads = 20 triangles
        self.assertEqual(res["face_count"], 20)

    def test_obj_export_valid_indices(self):
        res = pcm.generate_voxel_surface([(0.0, 0.0, 0.0), (1.0, 0.0, 0.0)], voxel_size=1.0)
        obj = pcm.to_obj(res)
        v_lines = [l for l in obj.splitlines() if l.startswith("v ")]
        f_lines = [l for l in obj.splitlines() if l.startswith("f ")]
        self.assertEqual(len(v_lines), res["vertex_count"])
        self.assertEqual(len(f_lines), res["face_count"])

    def test_invalid_inputs_return_honest_errors(self):
        for bad in ({"points": []}, {"points": [(1.0, float("nan"), 0.0)]}, {"points": [(1.0, 2.0)]}, "not_a_cloud"):
            res = pcm.generate_voxel_surface(bad)
            self.assertFalse(res["ok"], res)
            self.assertFalse(res["generated"])
            self.assertIn("error", res)
        self.assertFalse(pcm.generate_voxel_surface([(0, 0, 0)], voxel_size=-1.0)["ok"])
        with self.assertRaises(ValueError):
            pcm.to_obj({"ok": False})


if __name__ == "__main__":
    unittest.main()
