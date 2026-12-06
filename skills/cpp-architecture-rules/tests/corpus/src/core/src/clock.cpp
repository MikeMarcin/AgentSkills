#include "demo/core/clock.hpp"

namespace demo::core {

/* A comment that mentions QProcess and #include <QObject> names nothing. */
Instant later(Instant aInstant, std::int64_t aDelta)
{
    const char* const note = "#include <QtCore> in a string is not an include";
    (void)note;
    return Instant{aInstant.mMilliseconds + 1'000 * aDelta / 1'000};
}

} // namespace demo::core
