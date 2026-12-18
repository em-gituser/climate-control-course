// C interface so that Python (ctypes) can drive the model. Units match the serial link.
#include <cmath>

#include "barn/barn.hpp"

extern "C" {

barn::Barn* barn_create() { return new barn::Barn{}; }

void barn_destroy(barn::Barn* model) { delete model; }

// Commands are in permille of full scale.
void barn_step(barn::Barn* model, int heater, int fan, int cooling, double dt_s) {
    model->step({heater / 1000.0, fan / 1000.0, cooling / 1000.0}, dt_s);
}

// Disturbances. rh is 0 to 1, leak is grams of water per second.
void barn_weather(barn::Barn* model, double temp_c, double rh, double leak_g_s) {
    model->set_weather({temp_c, rh});
    model->set_water_leak(leak_g_s / 1000.0);
}

// Fills temp_mc, rh_permille, co2_ppm, nh3_ppb: whole numbers, as a sensor would report them.
void barn_read(const barn::Barn* model, int* out) {
    const barn::State& s = model->state();
    out[0] = static_cast<int>(std::lround(s.temp_c * 1000.0));
    out[1] =
        static_cast<int>(std::lround(barn::relative_humidity(s.temp_c, s.humidity_ratio) * 1000.0));
    out[2] = static_cast<int>(std::lround(s.co2_ppm));
    out[3] = static_cast<int>(std::lround(s.nh3_ppm * 1000.0));
}

}  // extern "C"
