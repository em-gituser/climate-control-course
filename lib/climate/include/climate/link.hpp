// Serial protocol between the controller and the plant. One text line per message.
//   controller to plant:  $A,<step>,<heater>,<fan>,<cooling>,<mode>
//   plant to controller:  $S,<step>,<temp_mc>,<rh_permille>,<co2_ppm>,<nh3_ppb>
#pragma once

#include <array>
#include <charconv>
#include <cstddef>
#include <optional>
#include <string_view>
#include <system_error>

#include "climate/types.hpp"

namespace climate {

struct SensorFrame {
    unsigned step;  // the command step this reading answers
    SensorReadings readings;
};

// Returns nothing for any line that is not a complete, well-formed sensor frame.
inline std::optional<SensorFrame> parse_sensor_line(std::string_view line) {
    constexpr std::string_view kPrefix = "$S,";
    if (!line.starts_with(kPrefix)) {
        return std::nullopt;
    }
    line.remove_prefix(kPrefix.size());

    std::array<int, 5> field{};
    const char* at = line.data();
    const char* const end = line.data() + line.size();
    for (std::size_t i = 0; i < field.size(); ++i) {
        if (i > 0) {
            if (at == end || *at != ',') {
                return std::nullopt;
            }
            ++at;
        }
        const auto [next, error] = std::from_chars(at, end, field[i]);
        if (error != std::errc{}) {
            return std::nullopt;
        }
        at = next;
    }
    if (at != end || field[0] < 0) {
        return std::nullopt;
    }
    return SensorFrame{static_cast<unsigned>(field[0]), {field[1], field[2], field[3], field[4]}};
}

}  // namespace climate
