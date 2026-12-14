# Diagnostic-only prepared source; all grids row-major in snapshot frame.
# snapshot.candidates must be empty; this node generates them with C01.
dynnav_research_interfaces/MissionSnapshot snapshot
uint32 goal_row
uint32 goal_col
float64 resolution_m
float64[] risk_grid
