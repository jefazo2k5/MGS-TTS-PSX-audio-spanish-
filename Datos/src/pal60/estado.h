#pragma once
#include <chrono>
#include <mutex>
#include <cstdlib>

namespace rt::fin {
using Time = long long;
inline Time now() {
    return std::chrono::duration_cast<std::chrono::milliseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count();
}
struct Screen {
    unsigned actor=0, state=0, choice=0;
    Time start=0, changed=0, confirmed=0, holdUntil=0, updated=0;
};
inline std::mutex guard;
inline Screen live;
inline void reset() { std::lock_guard lock(guard); live={}; }
inline Screen snapshot() { std::lock_guard lock(guard); return live; }
inline void update(unsigned a, unsigned state, unsigned choice, Time t) {
    std::lock_guard lock(guard);
    if (a!=live.actor || state<live.state) live={a,0,0,t,t};
    if (state>=2 && live.state<2) live.confirmed=t;
    if (choice!=live.choice || state!=live.state) live.changed=t;
    live.state=state;
    live.choice=choice;
    live.updated=t;
}
inline void release(unsigned actor, Time t) {
    std::lock_guard lock(guard);
    if (actor!=live.actor) return;
    bool hold=live.state>=2;
    live={};
    if (hold) live.holdUntil=t+300;
}
}
