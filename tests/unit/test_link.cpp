#include <gtest/gtest.h>

#include "climate/link.hpp"

using climate::parse_sensor_line;

TEST(Link, ParsesASensorFrame) {
    const auto frame = parse_sensor_line("$S,7,-1500,612,2400,18250");
    ASSERT_TRUE(frame.has_value());
    EXPECT_EQ(frame->step, 7U);
    EXPECT_EQ(frame->readings.temp_mc, -1500);
    EXPECT_EQ(frame->readings.rh_permille, 612);
    EXPECT_EQ(frame->readings.co2_ppm, 2400);
    EXPECT_EQ(frame->readings.nh3_ppb, 18250);
}

TEST(Link, RejectsDamagedFrames) {
    for (const char* line : {"", "$S,", "$A,1,2,3,4,5", "$S,1,2,3,4", "$S,1,2,3,4,5,6",
                             "$S,1,2,x,4,5", "$S,-1,2,3,4,5", "$S,1,2,3,4,5 "}) {
        EXPECT_FALSE(parse_sensor_line(line).has_value()) << line;
    }
}
