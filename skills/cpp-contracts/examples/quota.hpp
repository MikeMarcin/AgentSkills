#pragma once

constexpr int slots(int capacity)
    //% pre(capacity >= 0)
{
    return capacity / 2;
}

// A request beyond capacity is valid. Leave the balance alone on refusal.
bool reserve(int& available, int requested)
    //% pre(available >= 0 &&
    //%     requested >= 0)
    /*% post(ok : !ok || available >= 0) */;
