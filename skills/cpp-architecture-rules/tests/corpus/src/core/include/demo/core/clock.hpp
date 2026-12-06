#pragma once

#include <cstdint>

namespace demo::core {

// The core never reads a clock; callers pass the time in.
struct Instant
{
    std::int64_t mMilliseconds = 0;
};

Instant later(Instant aInstant, std::int64_t aDelta);

} // namespace demo::core
