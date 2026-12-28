#pragma once
#include "gc_state_snapshot.h"
#include "cuervos_resource.generated.h"

namespace gcstate22 {
enum class ResourceStatus { Verified, WrongPacked, InvalidExtent, Unavailable, Different };
struct ResourceProof { ResourceStatus status; unsigned matched = 0; };
template<class Reader>
ResourceProof verify_crow_resource(U packed, U buffer, U resource, Reader&& reader) {
    if (packed != 0x0103a3afu) return {ResourceStatus::WrongPacked};
    const U offset = (packed & 0x00ffffffu) * 16u;
    const U displacement = offset & 0x7ffu;
    const U allocated = ((packed >> 24) + 1u) * 8192u;
    if (buffer > 0xffffffffu - allocated || resource != buffer + displacement ||
        !readable_address(buffer) || !readable_address(buffer + allocated - 1) ||
        crow_resource_bytes.size() > allocated - displacement)
        return {ResourceStatus::InvalidExtent};
    for (unsigned n = 0; n < crow_resource_bytes.size(); ++n) {
        auto b = reader(resource+n);
        if (!b) return {ResourceStatus::Unavailable,n};
        if (*b != crow_resource_bytes[n]) return {ResourceStatus::Different,n};
    }
    return {ResourceStatus::Verified,unsigned(crow_resource_bytes.size())};
}
}
