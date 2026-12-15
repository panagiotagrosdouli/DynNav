class DStarLite:
    """
    Compatibility name for repeated A* after map edits; not incremental D* Lite.
    """

    def __init__(self, grid):
        self.grid = grid

    def update_obstacle(self, x, y):
        h, w = self.grid.shape
        if not (0 <= x < w and 0 <= y < h):
            raise ValueError("obstacle outside grid")
        self.grid[y][x] = 1

    def replan(self, start, goal):
        from modules.graph_planning.a_star import AStar
        astar = AStar(self.grid)
        return astar.plan(start, goal)
