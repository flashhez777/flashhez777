cmake_minimum_required(VERSION 3.20)
project(FLASH_AMD_Scaling C)

if(NOT WIN32)
  message(FATAL_ERROR "The AMD ADLX scaling provider is supported on Windows only.")
endif()

set(ADLX_SDK_ROOT "" CACHE PATH "Path to the extracted official AMD ADLX SDK root")
if(NOT EXISTS "${ADLX_SDK_ROOT}/SDK/Include/ADLX.h")
  message(FATAL_ERROR "Set ADLX_SDK_ROOT to the extracted AMD ADLX SDK root.")
endif()

add_executable(flash-amd-scaling
  flash_amd_scaling.c
  "${ADLX_SDK_ROOT}/SDK/ADLXHelper/Windows/C/ADLXHelper.c"
  "${ADLX_SDK_ROOT}/SDK/Platform/Windows/WinAPIs.c"
)
target_include_directories(flash-amd-scaling PRIVATE
  "${ADLX_SDK_ROOT}/SDK/Include"
  "${ADLX_SDK_ROOT}/SDK/ADLXHelper/Windows/C"
  "${ADLX_SDK_ROOT}/SDK/Platform/Windows"
)
target_compile_definitions(flash-amd-scaling PRIVATE UNICODE _UNICODE)
set_target_properties(flash-amd-scaling PROPERTIES C_STANDARD 11 C_STANDARD_REQUIRED YES)
if(MSVC)
  target_compile_options(flash-amd-scaling PRIVATE /W4 /utf-8)
endif()
