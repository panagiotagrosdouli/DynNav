// Host-only protocol model; no GPIO, transport authentication or safety rating.
#include <cstdlib>
#include <cmath>
#include <cstdint>
#include <iostream>

struct Frame {
    uint64_t session, sequence, issued_ms;
    double left, right;
    bool integrity_ok; // supplied by transport; no CRC/authentication implemented
};
class Guard {
public:
    enum class State { disarmed, armed, fault };
    static constexpr uint64_t timeout_ms=200, max_age_ms=100;
    State state() const { return state_; }
    double left() const { return left_; }
    double right() const { return right_; }
    bool reset(uint64_t now, bool local, bool healthy) {
        if (!local || !healthy || now<clock_) { stop(State::fault); return false; }
        clock_=now; stop(State::disarmed); return true;
    }
    bool arm(uint64_t now, uint64_t session, bool local, bool healthy) {
        tick(now,healthy);
        if(state_!=State::disarmed || !local || !healthy || session<=session_) return false;
        session_=session; sequence_=0; armed_at_=last_=issued_=now;
        stop(State::armed); return true;
    }
    void tick(uint64_t now,bool healthy) {
        if(now<clock_ || !healthy) { stop(State::fault); return; }
        clock_=now;
        if(state_==State::armed && (now-last_>=timeout_ms || now-issued_>=timeout_ms)) stop(State::fault);
    }
    bool accept(uint64_t now,const Frame& f,bool healthy) {
        tick(now,healthy);
        if(state_!=State::armed) return false;
        if(!f.integrity_ok || f.session!=session_ || f.sequence<=sequence_ ||
           f.issued_ms<armed_at_ || f.issued_ms<issued_ || f.issued_ms>now || now-f.issued_ms>=max_age_ms ||
           !std::isfinite(f.left) || !std::isfinite(f.right) ||
           std::abs(f.left)>.2 || std::abs(f.right)>.2) {
            stop(State::fault); return false;
        }
        sequence_=f.sequence; last_=now; issued_=f.issued_ms; left_=f.left; right_=f.right; return true;
    }
private:
    State state_=State::disarmed;
    uint64_t clock_=0, session_=0, sequence_=0, armed_at_=0, last_=0, issued_=0;
    double left_=0,right_=0;
    void stop(State s) { left_=right_=0; state_=s; }
};

int main() {
    using S=Guard::State;
    unsigned cases=0;
    auto check=[&](bool ok){ ++cases; if(!ok){std::cerr<<"failed case "<<cases<<'\n'; std::abort();} };
    auto zero=[](const Guard& g){return g.left()==0 && g.right()==0;};
    auto armed=[](){Guard g; if(!g.arm(100,1,true,true)) std::abort(); return g;};
    auto fault=[&](Frame f,uint64_t now=150){auto g=armed(); check(!g.accept(now,f,true)&&g.state()==S::fault&&zero(g));};
    Guard g;
    check(g.state()==S::disarmed&&zero(g));
    check(!g.accept(0,{1,1,0,.1,.1,true},true));
    check(!g.arm(100,1,false,true));
    check(g.arm(100,1,true,true));
    check(g.accept(150,{1,1,100,.2,-.2,true},true));
    check(!g.accept(151,{1,1,151,.1,.1,true},true)&&g.state()==S::fault&&zero(g));
    check(!g.arm(152,2,true,true));
    check(!g.reset(152,false,true));
    check(g.reset(152,true,true));
    check(!g.arm(153,1,true,true));
    check(g.arm(153,2,true,true));
    check(!g.accept(154,{1,2,154,.1,.1,true},true)&&g.state()==S::fault&&zero(g));
    fault({1,1,100,.1,.1,false});
    fault({1,0,100,.1,.1,true});
    fault({1,1,99,.1,.1,true});
    fault({1,1,151,.1,.1,true});
    fault({1,1,100,.1,.1,true},200);
    fault({1,1,100,NAN,.1,true});
    fault({1,1,100,.1,INFINITY,true});
    fault({1,1,100,.201,.1,true});
    auto a=armed(); check(a.accept(199,{1,1,100,.1,.1,true},true));
    a.tick(299,true); check(a.state()==S::armed);
    a.tick(300,true); check(a.state()==S::fault&&zero(a));
    auto b=armed(); b.tick(150,true); b.tick(149,true); check(b.state()==S::fault&&zero(b));
    check(!b.reset(149,true,true));
    check(b.reset(150,true,true));
    auto c=armed(); c.tick(101,false); check(c.state()==S::fault&&zero(c));
    auto d=armed(); check(d.accept(150,{1,5,150,.1,.1,true},true));
    check(!d.accept(151,{1,4,151,.1,.1,true},true)&&d.state()==S::fault&&zero(d));
    auto e=armed(); check(!e.accept(300,{1,1,300,.1,.1,true},true)&&e.state()==S::fault&&zero(e));
    auto h=armed(); check(h.accept(150,{1,1,145,.1,.1,true},true));
    check(!h.accept(151,{1,2,144,.1,.1,true},true)&&h.state()==S::fault&&zero(h));
    std::cout<<cases<<" host checks passed\n";
}
