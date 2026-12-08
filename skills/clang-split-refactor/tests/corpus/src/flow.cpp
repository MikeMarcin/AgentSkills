#include <flow.hpp>

#include <string>

namespace demo {
	namespace flow_math {
		int clamp_level(int value);
	}

	namespace {
		// Picks the to_string overload for its argument.
		std::string push_diagnostic(Reason reason) {
			return "diag:" + to_string(reason);
		}

		// Shared by both entry points.
		int weight(int value) {
			return flow_math::clamp_level(value) * 2;
		}

		// A dependent call: every to_string overload is a candidate.
		template <typename T>
		std::string label_of(T value) {
			return to_string(value);
		}

		int tally_calls = 0;

		struct Tally {
			int sum = 0;

			void add(int value) {
				sum += value;
				++tally_calls;
			}
		};
	}

	std::string to_string(Reason value) {
		return value == Reason::Low ? "low" : "high";
	}

	std::string to_string(Kind value) {
		return value == Kind::Plain ? "plain" : "fancy";
	}

	namespace flow_math {
		int clamp_level(int value) {
			return value < 0 ? 0 : value;
		}
	}

	std::string flow_report() {
		return push_diagnostic(Reason::High) + ' ' + label_of(Kind::Fancy) + ' ' + std::to_string(weight(3));
	}

	int flow_total() {
		auto twice_weight = [](auto value) { return weight(value) * 2; };
		Tally tally;
		tally.add(weight(1));
		tally.add(twice_weight(2));
		return tally.sum + tally_calls + meter_sum(Meter{});
	}
}
