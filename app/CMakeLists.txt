cmake_minimum_required(VERSION 3.20.0)

find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(climate_node LANGUAGES C CXX)

target_sources(app PRIVATE src/main.cpp)
target_include_directories(app PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/../lib/climate/include)
# Zephyr's static initialiser macros omit fields, which C++ -Wextra reports
target_compile_options(app PRIVATE -Wall -Wextra -Werror -Wno-missing-field-initializers)
