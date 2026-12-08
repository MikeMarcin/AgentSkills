#include "timeline.hpp"

namespace {
	// Helpers reach the public namespace through a using-directive.
	using namespace demo::timeline;

	int scaled(int value) {
		return value * factor;
	}
}

namespace demo::timeline {
	int first() {
		return scaled(1);
	}

	int second() {
		return first() + 1;
	}
}
