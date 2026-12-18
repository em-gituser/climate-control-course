cmake_minimum_required(VERSION 3.20)
project(barn LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(barn SHARED src/barn.cpp src/barn_c.cpp)
target_include_directories(barn PUBLIC include)
target_compile_options(barn PRIVATE -O2 -Wall -Wextra -Werror)
