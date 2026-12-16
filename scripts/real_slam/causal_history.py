"""Bounded causal lookup for recorded pose support, not clock calibration."""
from collections import deque


class CausalHistory:
    def __init__(self, header_ns, bag_ns):
        if any(type(v) is not int or v <= 0 for v in (header_ns, bag_ns)):
            raise ValueError("positive integer timing bounds required")
        self.header_ns = header_ns
        self.bag_ns = bag_ns
        self.rows = deque()
        self.last_bag_ns = None

    def _advance(self, bag_ns):
        if type(bag_ns) is not int or bag_ns < 0:
            raise ValueError("invalid bag timestamp")
        if self.last_bag_ns is not None and bag_ns < self.last_bag_ns:
            raise ValueError("bag timestamps must be nondecreasing")
        self.last_bag_ns = bag_ns
        while self.rows and bag_ns - self.rows[0][0] > self.bag_ns:
            self.rows.popleft()

    def add(self, row):
        bag_ns, stamp_ns, *_ = row
        self._advance(bag_ns)
        if type(stamp_ns) is not int or stamp_ns < 0:
            raise ValueError("invalid header timestamp")
        self.rows.append(row)

    def select(self, bag_ns, stamp_ns):
        """Return best prior header within both original inclusive bounds."""
        self._advance(bag_ns)
        if type(stamp_ns) is not int or stamp_ns < 0:
            raise ValueError("invalid scan timestamp")
        eligible = [r for r in self.rows if 0 <= stamp_ns-r[1] <= self.header_ns]
        if eligible:
            return max(reversed(eligible), key=lambda r: (r[1], r[0])), "accepted"
        if not self.rows:
            return None, "no_recent_bag_record"
        if all(r[1] > stamp_ns for r in self.rows):
            return None, "all_recent_headers_future"
        return None, "no_eligible_prior_header"
