#include "flow.hpp"
#include "timeline.hpp"
#include "widget.hpp"

#include <iostream>

int main() {
	std::cout << demo::run_demo() << demo::flow_report() << ' ' << demo::flow_total() << ' ' << demo::timeline::second() << '\n';
	return 0;
}
