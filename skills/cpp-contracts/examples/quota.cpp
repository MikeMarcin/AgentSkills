#include "quota.hpp"

bool reserve(int& available, int requested)
{
    if (requested > available)
        return false;

    available -= requested;
    //% contract_assert(available >= 0);
    return true;
}
