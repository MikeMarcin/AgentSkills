#include "quota.hpp"

// Compiles as C++20. Enforced precondition fails during constant evaluation.
constexpr int invalid = slots(-2);
