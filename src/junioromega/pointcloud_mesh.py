#!/usr/bin/env python3
"""Real point-cloud-to-mesh builder for JuniorOmega (additive, no stubs).

Protocol: goldend-osai-omega/1
Builds a valid triangulated 3D mesh from finite (x, y, z) point clouds via
voxel-surface reconstruction with exposed-face culling, computes unit face
normals, bounding box, and Wavefront OBJ output. Never returns vertices=None
with generated=True; invalid or empty inputs return honest structured errors.
"""
from __future__ import annotations

import math
from typing import Any, Iterable, Sequence

PROTOCOL_ID = "goldend-osai-omega/1"

# 6 axis-aligned neighbor offsets and corresponding outward-facing quad corners
# (each face is 2 CCW triangles when viewed from outside the voxel).
_FACES = (
    ((1, 0, 0), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))),
    ((-1, 0, 0), ((0, 0, 1), (0, 1, 1), (0, 1, 0), (0, 0, 0))),
    ((0, 1, 0), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0))),
    ((0, -1, 0), ((0, 0, 1), (0, 0, 0), (1, 0, 0), (1, 0, 1))),
    ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))),
    ((0, 0, -1), ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0))),
)


def _extract_points(point_cloud: Any) -> list[tuple[float, float, float]]:
    raw = point_cloud.get("points") if isinstance(point_cloud, dict) else point_cloud
    if not isinstance(raw, (list, tuple)):
        raise ValueError("point_cloud must be a list of (x, y, z) tuples or a dict with a 'points' list")
    pts: list[tuple[float, float, float]] = []
    for idx, p in enumerate(raw):
        if not isinstance(p, (list, tuple)) or len(p) != 3:
            raise ValueError(f"point at index {idx} must have exactly 3 coordinates")
        x, y, z = float(p[0]), float(p[1]), float(p[2])
        if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
            raise ValueError(f"point at index {idx} contains non-finite coordinate")
        pts.append((x, y, z))
    if not pts:
        raise ValueError("point_cloud contains zero points")
    return pts


def _cross_unit(a: Sequence[float], b: Sequence[float], c: Sequence[float]) -> tuple[float, float, float]:
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    mag = math.sqrt(nx * nx + ny * ny + nz * nz)
    if mag <= 1e-12:
        return (0.0, 0.0, 0.0)
    return (round(nx / mag, 6), round(ny / mag, 6), round(nz / mag, 6))


def generate_voxel_surface(point_cloud: Any, voxel_size: float = 0.25) -> dict[str, Any]:
    """Convert a 3D point cloud into a deduplicated triangulated voxel-surface mesh."""
    if not isinstance(voxel_size, (int, float)) or isinstance(voxel_size, bool) or not math.isfinite(voxel_size) or voxel_size <= 0:
        return {"ok": False, "generated": False, "protocol": PROTOCOL_ID, "error": "voxel_size must be a positive finite number"}
    try:
        pts = _extract_points(point_cloud)
    except (TypeError, ValueError) as e:
        return {"ok": False, "generated": False, "protocol": PROTOCOL_ID, "error": str(e)}

    vs = float(voxel_size)
    voxels: set[tuple[int, int, int]] = {
        (math.floor(x / vs), math.floor(y / vs), math.floor(z / vs))
        for x, y, z in pts
    }

    vert_index: dict[tuple[int, int, int], int] = {}
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []
    normals: list[tuple[float, float, float]] = []

    def get_v(gx: int, gy: int, gz: int) -> int:
        key = (gx, gy, gz)
        idx = vert_index.get(key)
        if idx is None:
            idx = len(vertices)
            vert_index[key] = idx
            vertices.append((round(gx * vs, 6), round(gy * vs, 6), round(gz * vs, 6)))
        return idx

    for vx, vy, vz in sorted(voxels):
        for (dx, dy, dz), corners in _FACES:
            if (vx + dx, vy + dy, vz + dz) in voxels:
                continue  # interior shared face culled
            c_idx = [get_v(vx + cx, vy + cy, vz + cz) for cx, cy, cz in corners]
            t1 = (c_idx[0], c_idx[1], c_idx[2])
            t2 = (c_idx[0], c_idx[2], c_idx[3])
            faces.append(t1)
            normals.append(_cross_unit(vertices[t1[0]], vertices[t1[1]], vertices[t1[2]]))
            faces.append(t2)
            normals.append(_cross_unit(vertices[t2[0]], vertices[t2[1]], vertices[t2[2]]))

    xs = [v[0] for v in vertices]
    ys = [v[1] for v in vertices]
    zs = [v[2] for v in vertices]
    return {
        "ok": True,
        "generated": True,
        "protocol": PROTOCOL_ID,
        "type": "mesh",
        "voxel_size": vs,
        "voxel_count": len(voxels),
        "vertices": vertices,
        "faces": faces,
        "normals": normals,
        "vertex_count": len(vertices),
        "face_count": len(faces),
        "bounds": {"min": [min(xs), min(ys), min(zs)], "max": [max(xs), max(ys), max(zs)]},
    }


def to_obj(mesh: dict[str, Any]) -> str:
    """Serialize a generated mesh dictionary to Wavefront OBJ text."""
    if not mesh.get("ok") or not mesh.get("vertices") or not mesh.get("faces"):
        raise ValueError("cannot export OBJ from an invalid or empty mesh")
    lines = [f"# JuniorOmega pointcloud_mesh ({PROTOCOL_ID})"]
    for x, y, z in mesh["vertices"]:
        lines.append(f"v {x:.6f} {y:.6f} {z:.6f}")
    for a, b, c in mesh["faces"]:
        lines.append(f"f {a + 1} {b + 1} {c + 1}")
    return "\n".join(lines) + "\n"
