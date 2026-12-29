"""Known-answer controller representation contracts; no ROS runtime evidence."""
import math
import unittest

from controller_path import adapt, intersected_cells


class Map:
    res=.1
    def __init__(self, blocked=()):
        self.blocked=set(blocked)
    def free(self, c):
        return all(0<=v<20 for v in c) and c not in self.blocked
    def point(self, c):
        return tuple((v+.5)*self.res for v in c)


class ControllerPathTest(unittest.TestCase):
    def test_corner_contacts_are_checked(self):
        self.assertEqual(set(intersected_cells((0,0),(1,1))),{(0,0),(0,1),(1,0),(1,1)})
        self.assertEqual(set(intersected_cells((1,1),(0,0))),{(0,0),(0,1),(1,0),(1,1)})

    def test_staircase_is_adapted_with_same_endpoints_and_dense_sampling(self):
        route=[(1,1),(2,1),(2,2),(3,2),(3,3),(4,3),(4,4)]
        grid=Map()
        points,anchors=adapt(route,grid)
        self.assertEqual(anchors,[route[0],route[-1]])
        self.assertEqual((points[0],points[-1]),(grid.point(route[0]),grid.point(route[-1])))
        self.assertTrue(all(math.dist(a,b)<=grid.res+1e-12 for a,b in zip(points,points[1:], strict=False)))

    def test_blocked_corner_prevents_diagonal(self):
        route=[(1,1),(2,1),(2,2)]
        _,anchors=adapt(route,Map([(1,2)]))
        self.assertEqual(anchors,route)

    def test_shortcut_does_not_leave_native_corridor(self):
        route=[(1,1),(2,1),(3,1),(4,1),(4,2),(4,3),(4,4)]
        _,anchors=adapt(route,Map())
        self.assertGreater(len(anchors),2)
        corridor={(x+dx,y+dy) for x,y in route for dx,dy in ((0,0),(1,0),(-1,0),(0,1),(0,-1))}
        self.assertTrue(all(c in corridor for a,b in zip(anchors,anchors[1:], strict=False) for c in intersected_cells(a,b)))

    def test_c01_reported_route_shape_preserves_endpoints_and_clearance(self):
        # Relative cell pattern from C01 run 49753457201; synthetic free grid.
        route=[(1, y) for y in range(1, 10)] + [(2,9),(2,10),(3,10),(3,11),(3,12)]
        grid=Map()
        grid.res=.05
        points,anchors=adapt(route,grid)
        self.assertEqual((points[0],points[-1]),(grid.point(route[0]),grid.point(route[-1])))
        self.assertLess(len(anchors),len(route))
        self.assertTrue(all(math.dist(a,b)<=grid.res+1e-12 for a,b in zip(points,points[1:], strict=False)))
        corridor={(x+dx,y+dy) for x,y in route for dx,dy in ((0,0),(1,0),(-1,0),(0,1),(0,-1))}
        self.assertTrue(all(c in corridor and grid.free(c) for a,b in zip(anchors,anchors[1:], strict=False) for c in intersected_cells(a,b)))

    def test_invalid_native_path_is_rejected(self):
        for route in ([(1,1)],[(1,1),(2,2)],[(1,1),(2,1)]):
            with self.assertRaises(ValueError):
                adapt(route,Map([(2,1)]))
