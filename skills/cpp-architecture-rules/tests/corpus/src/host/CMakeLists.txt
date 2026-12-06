add_library(demo_host STATIC src/process_runner.cpp)
target_link_libraries(
    demo_host
    PRIVATE
        demo_core
        Qt6::Core
)
