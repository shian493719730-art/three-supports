"""Signed plate-height errors in mm at fixed world coordinates."""

from math import isfinite


def height_errors(z, normal, points):
    """z is the plate centre height in metres. points are (x, y) pairs in mm."""
    nx, ny, nz = normal
    if not all(map(isfinite, (z, nx, ny, nz))) or nz <= 0:
        raise ValueError("expected a finite pose and upward plate normal")
    # The centre starts at 105 mm. The underside starts at 100 mm.
    # Raising it by 5 mm puts the target underside at 105 mm.
    return tuple(1000*(z - (.005 + (nx*x + ny*y)/1000) / nz - .105)
                 for x, y in points)
