from __future__ import annotations


def _solve_linear_8x8(matrix: list[list[float]], rhs: list[float]) -> list[float]:
    n = 8
    aug = [row[:] + [rhs[i]] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(aug[r][col]))
        aug[col], aug[pivot] = aug[pivot], aug[col]
        div = aug[col][col]
        if abs(div) < 1e-12:
            raise ValueError("Degenerate calibration points for homography.")
        for j in range(col, n + 1):
            aug[col][j] /= div
        for r in range(n):
            if r == col:
                continue
            factor = aug[r][col]
            for j in range(col, n + 1):
                aug[r][j] -= factor * aug[col][j]
    return [aug[i][n] for i in range(n)]


class HomographyProjector:
    """3x3 projective homography mapping 2D camera pixels (u, v) to 3D floor (x, z) meters."""

    def __init__(
        self,
        pixel_points: tuple[tuple[float, float], ...],
        world_points: tuple[tuple[float, float], ...],
    ) -> None:
        if len(pixel_points) != 4 or len(world_points) != 4:
            raise ValueError("Exactly 4 calibration point pairs are required.")
        a: list[list[float]] = []
        b: list[float] = []
        for (u, v), (x, z) in zip(pixel_points, world_points, strict=True):
            a.append([u, v, 1.0, 0.0, 0.0, 0.0, -u * x, -v * x])
            b.append(x)
            a.append([0.0, 0.0, 0.0, u, v, 1.0, -u * z, -v * z])
            b.append(z)
        h = _solve_linear_8x8(a, b)
        self._h = (h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7], 1.0)

    def project_to_floor(self, u: float, v: float) -> tuple[float, float]:
        h0, h1, h2, h3, h4, h5, h6, h7, h8 = self._h
        w = h6 * u + h7 * v + h8
        if abs(w) < 1e-9:
            w = 1e-9
        x = (h0 * u + h1 * v + h2) / w
        z = (h3 * u + h4 * v + h5) / w
        return round(x, 3), round(z, 3)

    def project_to_pixel(self, x: float, z: float) -> tuple[float, float]:
        h0, h1, h2, h3, h4, h5, h6, h7, h8 = self._h
        # Adjugate inverse of 3x3 homography matrix
        i0 = h4 * h8 - h5 * h7
        i1 = h2 * h7 - h1 * h8
        i2 = h1 * h5 - h2 * h4
        i3 = h5 * h6 - h3 * h8
        i4 = h0 * h8 - h2 * h6
        i5 = h2 * h3 - h0 * h5
        i6 = h3 * h7 - h4 * h6
        i7 = h1 * h6 - h0 * h7
        i8 = h0 * h4 - h1 * h3
        w = i6 * x + i7 * z + i8
        if abs(w) < 1e-9:
            w = 1e-9
        u = (i0 * x + i1 * z + i2) / w
        v = (i3 * x + i4 * z + i5) / w
        return round(u, 2), round(v, 2)