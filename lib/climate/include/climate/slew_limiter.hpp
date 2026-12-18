// Portable control code: no RTOS or hardware headers, so it also runs on the host.
#pragma once

#include <algorithm>

#include "climate/types.hpp"

namespace climate {

// Limits how far an actuator command can move in one control step.
class SlewLimiter {
public:
    constexpr explicit SlewLimiter(Permille max_step, Permille initial = Permille{0})
        : max_step_{max_step}, output_{initial} {}

    constexpr Permille step(Permille target) {
        const int change =
            std::clamp(target.value() - output_.value(), -max_step_.value(), max_step_.value());
        output_ = Permille{output_.value() + change};
        return output_;
    }

private:
    Permille max_step_;
    Permille output_;
};

}  // namespace climate
