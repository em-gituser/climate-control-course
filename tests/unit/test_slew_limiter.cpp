#include <gtest/gtest.h>

#include "climate/slew_limiter.hpp"

using climate::Permille;
using climate::SlewLimiter;

TEST(Permille, ClampsToActuatorRange) {
    EXPECT_EQ(Permille{-5}.value(), 0);
    EXPECT_EQ(Permille{1500}.value(), 1000);
}

TEST(SlewLimiter, MovesAtMostOneStepTowardsTheTarget) {
    SlewLimiter limiter{Permille{10}};
    EXPECT_EQ(limiter.step(Permille{600}).value(), 10);
    EXPECT_EQ(limiter.step(Permille{600}).value(), 20);
}

TEST(SlewLimiter, StopsExactlyAtTheTarget) {
    SlewLimiter limiter{Permille{100}};
    limiter.step(Permille{150});
    EXPECT_EQ(limiter.step(Permille{150}).value(), 150);
    EXPECT_EQ(limiter.step(Permille{150}).value(), 150);
}

TEST(SlewLimiter, LimitsDownwardMovesToo) {
    SlewLimiter limiter{Permille{100}, Permille{500}};
    EXPECT_EQ(limiter.step(Permille{0}).value(), 400);
}
