"""Shared ROS topic naming contract for the four C26 passive workers."""

AGENT_COUNT = 4


def consensus_topic(kind, index):
    if kind not in ("pose", "state"):
        raise ValueError("unsupported consensus topic kind")
    if type(index) is not int or not 0 <= index < AGENT_COUNT:
        raise ValueError("invalid C26 agent index")
    return f"/c26/consensus/{kind}/agent_{index}"
