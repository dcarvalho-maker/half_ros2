"""Lightweight V20 plate envelope sampled in millimetres, symmetric about X and Y."""
from math import hypot
from struct import pack

STATIONS = (
    (0, 541.9), (275, 541.9), (303, 540), (329, 534), (354, 523), (375, 509),
    (410, 473), (438, 434), (467, 397), (485, 381), (502, 370), (524, 362),
    (549, 359.6), (687, 358.4), (800, 355), (891, 350), (932, 347),
    (962, 344), (1015, 337.5), (1050, 331), (1069, 325), (1082, 317),
    (1091, 306.5), (1098, 293.6), (1103, 278.5), (1107, 261.5),
    (1109, 243), (1111, 223), (1113, 200), (1115, 174), (1117, 143),
    (1118.2, 109), (1119.3, 70), (1119.9, 27), (1120, 0)
)


def triangles():
    """Star fan around the centre and a closed rim, in metres."""
    half = [(-x, y) for x, y in reversed(STATIONS[1:])] + list(STATIONS)
    outline = [(x/1000, -y/1000) for x, y in half]
    outline += [(x/1000, y/1000) for x, y in reversed(half[1:-1])]
    for a, b in zip(outline, outline[1:]+outline[:1]):
        p, q = (*a, .02), (*b, .02)
        u, v = (*a, -.02), (*b, -.02)
        yield ((0., 0., .02), p, q)
        yield ((0., 0., -.02), v, u)
        yield (u, v, q)
        yield (u, q, p)


def binary_stl():
    facets = list(triangles())
    result = bytearray(pack('<80sI', b'HALF V20 simplified plate in metres', len(facets)))
    for a, b, c in facets:
        u = [x-y for x, y in zip(b, a)]
        v = [x-y for x, y in zip(c, a)]
        n = [u[i-2]*v[i-1]-u[i-1]*v[i-2] for i in range(3)]
        scale = hypot(*n)
        result.extend(pack('<12fH', *(x/scale for x in n), *a, *b, *c, 0))
    return bytes(result)


if __name__ == '__main__':
    import sys
    sys.stdout.buffer.write(binary_stl())
