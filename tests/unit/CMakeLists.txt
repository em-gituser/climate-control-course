cmake_minimum_required(VERSION 3.20)
project(climate_unit_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(GTest REQUIRED)
enable_testing()

add_subdirectory(../../plant barn)

# The same ETL sources the firmware uses, fetched into the west workspace by the dev container
set(ETL_INCLUDE $ENV{ZEPHYR_BASE}/../modules/lib/etl/include)
if(NOT EXISTS ${ETL_INCLUDE}/etl/expected.h)
  message(FATAL_ERROR "ETL not found: rebuild the dev container")
endif()

add_executable(unit_tests test_slew_limiter.cpp test_link.cpp test_controller.cpp test_barn.cpp)
target_include_directories(unit_tests PRIVATE ../../lib/climate/include)
target_include_directories(unit_tests SYSTEM PRIVATE ${ETL_INCLUDE})
target_compile_options(unit_tests PRIVATE -Wall -Wextra -Werror
                       -fsanitize=address,undefined -fno-sanitize-recover=all)
target_link_options(unit_tests PRIVATE -fsanitize=address,undefined)
target_link_libraries(unit_tests PRIVATE barn GTest::gtest_main)

include(GoogleTest)
gtest_discover_tests(unit_tests)
