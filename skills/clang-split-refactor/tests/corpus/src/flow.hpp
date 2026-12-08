#ifndef DEMO_FLOW_HPP
#define DEMO_FLOW_HPP
#include <string>
namespace demo {
	enum class Reason { Low, High };
	enum class Kind { Plain, Fancy };

	std::string to_string(Reason value);
	std::string to_string(Kind value);
	std::string flow_report();
	int flow_total();

	struct Meter {
		int level = 2;

		// Bodies in the header can move to flow.ipp and stay inline.
		int doubled() const {
			return level * 2;
		}

		int tripled() const;

		constexpr int base() const {
			return 1;
		}
	};

	inline int Meter::tripled() const {
		return level * 3;
	}

	[[nodiscard]] inline int meter_sum(const Meter& meter) {
		return meter.doubled() + meter.tripled() + meter.base();
	}
}
#endif
