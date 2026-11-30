cmake_minimum_required(VERSION 3.20)
project(FLASH_Intel_Scaling CXX)

if(NOT WIN32)
  message(FATAL_ERROR "Intel IGCL display scaling is supported on Windows only.")
endif()

set(IGCL_SDK_ROOT "" CACHE PATH "Path to the extracted Intel Graphics Control Library source/SDK root")
if(NOT EXISTS "${IGCL_SDK_ROOT}/include/igcl_api.h" OR NOT EXISTS "${IGCL_SDK_ROOT}/Source/cApiWrapper.cpp")
  message(FATAL_ERROR "Set IGCL_SDK_ROOT to the Intel drivers.gpu.control-library repository root.")
endif()

add_executable(flash-intel-scaling
  flash_intel_scaling.cpp
  "${IGCL_SDK_ROOT}/Source/cApiWrapper.cpp"
)
target_include_directories(flash-intel-scaling PRIVATE "${IGCL_SDK_ROOT}/include")
target_compile_features(flash-intel-scaling PRIVATE cxx_std_17)
if(MSVC)
  target_compile_options(flash-intel-scaling PRIVATE /W4 /utf-8)
endif()
