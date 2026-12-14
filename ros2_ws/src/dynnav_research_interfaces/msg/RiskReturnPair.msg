# Assembled research pair. NOT an actuator command.
# Context must identify a single session with a fixed map/base convention.
# Producer must increment each counter only upon a new respective observation.
# Receiver validates receipt freshness, not acquisition timestamps.
string context_id
uint64 risk_sequence
uint64 return_sequence
bool risk_valid
bool return_valid
float64 risk_proxy
float64 return_cost
float64 unreachable_cost
