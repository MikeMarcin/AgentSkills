#include "quota.hpp"
#include <cstdio>

int main(int argc, char**)
{
    int remaining = 4;
    if (argc > 1)
        return reserve(remaining, -1) ? 0 : 1;

    if (reserve(remaining, 5) || remaining != 4)
        return 1;
    if (!reserve(remaining, 4) || remaining != 0)
        return 1;
    std::puts("quota cases passed");
}
