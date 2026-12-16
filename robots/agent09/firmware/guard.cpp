// Host-only command guard prototype. No GPIO, motor driver or safety certification.
#include <cassert>
#include <cmath>
#include <cstdint>
struct Guard {
    enum State { DISARMED, ARMED, FAULT } state=DISARMED;
    uint64_t last=0;
    double left=0,right=0;
    void stop(State s){left=right=0;state=s;}
    bool reset(bool local,bool healthy){if(!local||!healthy)return false;stop(DISARMED);return true;}
    bool arm(uint64_t now,bool local,bool healthy){if(state!=DISARMED||!local||!healthy)return false;last=now;stop(ARMED);return true;}
    void tick(uint64_t now,bool healthy){if(!healthy||(state==ARMED&&(now<last||now-last>=200)))stop(FAULT);}
    bool command(uint64_t now,double l,double r,bool healthy){
        tick(now,healthy);if(state!=ARMED)return false;
        if(!std::isfinite(l)||!std::isfinite(r)||std::abs(l)>.2||std::abs(r)>.2){stop(FAULT);return false;}
        last=now;left=l;right=r;return true;
    }
};
int main(){
    Guard g; assert(!g.command(0,.1,.1,true)); assert(!g.arm(0,false,true));
    assert(g.arm(0,true,true)); assert(g.command(100,.1,-.1,true));
    g.tick(300,true);assert(g.state==Guard::FAULT&&g.left==0&&g.right==0);
    assert(!g.arm(301,true,true));assert(!g.reset(false,true));assert(g.reset(true,true));
    assert(g.arm(302,true,true));assert(!g.command(303,NAN,0,true));assert(g.state==Guard::FAULT);
    assert(g.reset(true,true));assert(g.arm(400,true,true));assert(!g.command(401,.201,0,true));
    assert(g.reset(true,true));assert(g.arm(500,true,true));g.tick(499,true);assert(g.state==Guard::FAULT);
    assert(g.reset(true,true));assert(g.arm(600,true,true));g.tick(601,false);assert(g.state==Guard::FAULT&&g.left==0);
}
