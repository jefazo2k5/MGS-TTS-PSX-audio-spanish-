// The European edition's timing at 60 Hz (see pal_timing.h).
#pragma once
#include "ctx.h"
#include <algorithm>
#include <iterator>

namespace rt {
namespace pal60 {
inline bool isMem1(u32 p) { return p>=0x80000000u && p<0x81800000u; }

// stream player fields (as in cut60_route.cpp)
constexpr u32 kPlayerSize = 0x2610u, kPlayerHead = 0x25E8u, kPlayerNode = 0x25ECu;
constexpr s32 kTicksPer60th = 5;    // the streams' clock: 300 Hz
constexpr s32 kTicksPerPacket = 6;  // ... 50 packets a second on the disc
constexpr s32 kMaxJump = 30;        // (half a second: another stream, or the player moved in it)

inline struct Clock {
    u32 owner = 0, node = 0;
    s32 given = 0;      // 60ths handed out, on the stream's clock
    u32 count = 0;      // this tick's, less one
    s32 packets = 0;    // the disc's packets up to the one shown
    u32 discCount = 0;  // this tick's, less one
} s_demo;

struct SceneFrame {
    u8 at60, entry;
};

template <size_t N>
inline u32 sceneFrame(const SceneFrame (&frames)[N], u32 frame) {
    const auto it =
        std::find_if(std::begin(frames), std::end(frames), [=](const SceneFrame& f) { return f.at60 == frame; });
    return it == std::end(frames) ? 0xFFFFu : it->entry;
}

inline void demoTickNext(u32 owner) {
    if (!isMem1(owner) || !isMem1(owner + kPlayerSize)) return;
    const u32 head = rd32(owner + kPlayerHead), node = rd32(owner + kPlayerNode);
    const bool shown = isMem1(head - 8);
    const s32 pts = shown ? s32(rd32(head - 8)) : 0;
    const s32 now = pts / kTicksPer60th, packets = pts / kTicksPerPacket;
    const s32 behind = now - s_demo.given;
    if (!shown || owner != s_demo.owner || node != s_demo.node || behind < 0 || behind > kMaxJump) {
        s_demo = {owner, node, now, 0, packets, 0};
        return;
    }
    // Five packets make six 60ths: one is kept back so that each tick gets one, not two and then none
    const s32 step = behind <= 2 ? std::min(behind, 1) : behind - 1;
    s_demo.given += step;
    s_demo.count = u32(step - 1);
    s_demo.discCount = u32(packets - s_demo.packets - 1);
    s_demo.packets = packets;
}

inline u32 demoCount60(u32 packets) {
    const u32 owner = rd32(0x805A3000u);
    return owner && owner == s_demo.owner ? s_demo.count : packets;
}


inline u32 palSceneFrameA(u32 frame) {
    static constexpr SceneFrame kFrames[] = {{0, 0}, {5, 4}, {27, 22}, {32, 26}, {36, 30}, {40, 33}, {49, 41}};
    return sceneFrame(kFrames, frame);
}

inline u32 palSceneFrameB(u32 frame) {
    static constexpr SceneFrame kFrames[] = {{0, 0},   {9, 7},   {21, 17}, {24, 20}, {26, 21}, {34, 28},
                                             {39, 32}, {46, 38}, {49, 41}, {51, 42}, {54, 45}};
    return sceneFrame(kFrames, frame);
}

inline u32 palSceneFrameC(u32 frame) {
    static constexpr SceneFrame kFrames[] = {{0, 0}, {2, 1}, {10, 8}, {18, 15}, {20, 16}, {28, 23}, {30, 25}, {34, 28}};
    return sceneFrame(kFrames, frame);
}

} }  // namespace rt::pal60
