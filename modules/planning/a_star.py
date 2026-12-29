import numpy as np

from modules.planning.grid_contract import plan_astar


class AStar:
    def __init__(self):
        pass

    def h(self, a, b):
        return np.linalg.norm(np.array(a)-np.array(b))

    def neighbors(self, p, occ):
        x,y = p
        neigh = [(x+1,y), (x-1,y), (x,y+1), (x,y-1)]
        return [n for n in neigh if 0 <= n[0] < occ.shape[1] 
                               and 0 <= n[1] < occ.shape[0]
                               and occ[n[1],n[0]] == 0]

    def plan(self, occ, start, goal):
        return plan_astar(occ, start, goal)
