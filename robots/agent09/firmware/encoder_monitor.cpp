// Host-only encoder counter monitor. No MCU timer, GPIO or actuator interface.
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <random>

class EncoderMonitor {
public:
    enum class Status { uninitialized, ready, valid, fault };
    struct Sample { Status status; int64_t delta; double rpm; };
    static constexpr uint64_t max_interval_ms = 100;
    static constexpr uint64_t counts_per_rev = 6533;
    // Provisional diagnostic cap, not a physical speed limit. 150 rpm.
    static constexpr uint64_t max_rpm = 150;

    bool reset(uint64_t ms, uint32_t count, bool local, bool healthy) {
        if (!local || !healthy || ms < clock_ms_) {
            state_ = Status::fault; return false;
        }
        clock_ms_ = last_ms_ = ms; last_count_ = count; state_ = Status::ready; return true;
    }
    Sample update(uint64_t ms, uint32_t count, bool healthy) {
        if (!healthy || state_ == Status::uninitialized || state_ == Status::fault ||
            ms < clock_ms_ || ms <= last_ms_ || ms-last_ms_ > max_interval_ms) return fail();
        const uint64_t dt = ms-last_ms_;
        // Unsigned modulo subtraction; exactly half range has ambiguous direction.
        const uint32_t raw = count-last_count_;
        constexpr uint64_t modulus = uint64_t{1} << 32;
        if (raw == modulus/2) return fail();
        const int64_t delta = raw < modulus/2 ? int64_t(raw) : int64_t(raw)-int64_t(modulus);
        const uint64_t magnitude = static_cast<uint64_t>(delta < 0 ? -delta : delta);
        // ceil(max expected counts) + one count for quantization uncertainty.
        const uint64_t cap = (max_rpm*counts_per_rev*dt + 59999)/60000 + 1;
        if (magnitude > cap) return fail();
        last_count_ = count; clock_ms_ = last_ms_ = ms; state_ = Status::valid;
        return {state_, delta, double(delta)*60000.0/(double(counts_per_rev)*double(dt))};
    }
    Status tick(uint64_t ms, bool healthy) {
        if (!healthy || state_ == Status::uninitialized || state_ == Status::fault ||
            ms < clock_ms_ || ms-last_ms_ > max_interval_ms) return fail().status;
        clock_ms_ = ms; return state_;
    }
    Status state() const { return state_; }
private:
    Status state_ = Status::uninitialized;
    uint64_t last_ms_ = 0, clock_ms_ = 0;
    uint32_t last_count_ = 0;
    Sample fail() { state_ = Status::fault; return {state_,0,0}; }
};

int main() {
    using E = EncoderMonitor; using S = E::Status;
    unsigned checks = 0;
    auto check = [&](bool ok) { ++checks; if (!ok) { std::cerr << "failed check " << checks << '\n'; std::abort(); } };
    auto ready = [](uint32_t count = 0) { E e; if (!e.reset(100,count,true,true)) std::abort(); return e; };
    auto invalid = [&](E::Sample s) { check(s.status == S::fault && s.delta == 0 && s.rpm == 0); };
    E e;
    invalid(e.update(0,0,true));
    check(!e.reset(1,0,false,true));
    check(e.reset(1,0,true,true));
    auto a = ready(); auto s = a.update(110,100,true);
    check(s.status == S::valid && s.delta == 100);
    check(std::abs(s.rpm - 100.0*60000/(6533*10)) < 1e-10);
    auto b = ready(0xfffffff0u); check(b.update(110,0x10u,true).delta == 32);
    auto c = ready(0x10u); check(c.update(110,0xfffffff0u,true).delta == -32);
    auto d = ready(); invalid(d.update(110,0x80000000u,true));
    invalid(d.update(111,1,true)); check(!d.reset(99,0,true,true));
    check(d.reset(112,0,true,true)); check(d.update(113,0,true).status == S::valid);
    auto f = ready(); invalid(f.update(100,0,true));
    auto g = ready(); invalid(g.update(99,0,true));
    auto h = ready(); invalid(h.update(201,0,true));
    auto i = ready(); invalid(i.update(110,0,false));
    auto j = ready(); check(j.update(200,1635,true).status == S::valid);
    auto k = ready(); invalid(k.update(200,1636,true));
    auto l = ready(); check(l.update(101,18,true).status == S::valid);
    auto m = ready(); invalid(m.update(101,19,true));
    auto n = ready(); check(n.tick(200,true)==S::ready);
    check(n.tick(201,true)==S::fault); invalid(n.update(202,0,true));
    auto o = ready(); check(o.tick(101,false)==S::fault);
    auto q = ready(); check(q.tick(99,true)==S::fault);
    auto r = ready(); check(r.tick(150,true)==S::ready); check(r.tick(149,true)==S::fault);
    auto t = ready(); check(t.tick(150,true)==S::ready); invalid(t.update(149,0,true));
    check(!t.reset(149,0,true,true)); check(t.reset(150,0,true,true));
    // Deterministic generated tests exercise arbitrary starting counter and signed deltas.
    std::mt19937 rng(9042);
    std::uniform_int_distribution<int> delta_dist(-100,100);
    for (int n=0;n<10000;++n) {
        const uint32_t start = rng(); const int delta = delta_dist(rng);
        auto x = ready(start); const auto result=x.update(110,start+static_cast<uint32_t>(delta),true);
        check(result.status==S::valid && result.delta==delta &&
              std::abs(result.rpm-double(delta)*60000/(6533*10))<1e-10);
    }
    std::cout << checks << " encoder host checks passed\n";
}
