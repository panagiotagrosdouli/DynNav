# Assembled research snapshot. Source times use the producer's ROS clock.
# All metrics/grid/cells must refer to the same context and frame.
# Source must increment each counter only upon a genuinely new observation.
string context_id
string frame_id
uint64 risk_sequence
uint64 return_sequence
float64 risk_time_s
float64 return_time_s
bool uncertainty_issued
bool uncertainty_quality_ok
float64 uncertainty_radius_m
float64 uncertainty_time_s
float64 uncertainty_horizon_s
dynnav_research_interfaces/RouteCandidate[] candidates
uint32 width
uint32 height
bool[] free_mask
float64[] irreversibility
uint32 base_row
uint32 base_col
uint32 current_row
uint32 current_col
