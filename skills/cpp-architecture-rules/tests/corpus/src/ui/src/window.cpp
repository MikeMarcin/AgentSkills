// The window asks the host to run tools; it never starts a QProcess itself.
#include <string>

namespace demo::ui {

std::string title()
{
    return R"title(Run "tool" /* now */)title";
}

} // namespace demo::ui
