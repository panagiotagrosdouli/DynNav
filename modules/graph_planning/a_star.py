#!/usr/bin/env python3
import numpy as np
from modules.planning.grid_contract import plan_astar


class AStar:
    def __init__(self, grid):
        self.grid = grid  # 0 free, 1 obstacle
        self.h = grid.shape[0]
        self.w = grid.shape[1]

    def heuristic(self, a, b):
        return np.linalg.norm(np.array(a) - np.array(b))

    def neighbors(self, node):
        dirs = [(1,0),(-1,0),(0,1),(0,-1)]
        result = []
        for dx,dy in dirs:
            nx, ny = node[0] + dx, node[1] + dy
            if 0 <= nx < self.w and 0 <= ny < self.h and self.grid[ny][nx] == 0:
                result.append((nx,ny))
        return result

    def plan(self, start, goal):
        return plan_astar(self.grid, start, goal)

    def extract_path(self, came, current):
        path = []
        while current:
            path.append(current)
            current = came[current]
        return path[::-1]
