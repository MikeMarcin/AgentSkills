add_library(demo_core STATIC src/clock.cpp)
target_include_directories(demo_core PUBLIC include)
# The functional core links nothing from the host: target_link_libraries(demo_core Qt6::Core)
target_link_libraries(demo_core PUBLIC demo_options)
