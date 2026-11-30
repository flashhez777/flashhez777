/*
 * FLASH NVIDIA Adaptive Scaling bridge.
 * Uses the supported NvAPI_DISP_GetDisplayConfig / SetDisplayConfig path API.
 * The NVIDIA SDK import library and driver runtime are supplied separately.
 */
#define _CRT_SECURE_NO_WARNINGS
#include <windows.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include "nvapi.h"

struct DisplayConfig {
    NvU32 count = 0;
    std::vector<NV_DISPLAYCONFIG_PATH_INFO> paths;
};

static const char *scaling_name(NV_SCALING value) {
    switch (value) {
        case NV_SCALING_DEFAULT: return nullptr;
        case NV_SCALING_GPU_SCALING_TO_CLOSEST: return "balanced";
        case NV_SCALING_GPU_SCALING_TO_NATIVE: return "stretched";
        case NV_SCALING_GPU_SCANOUT_TO_NATIVE: return "centered";
        case NV_SCALING_GPU_SCALING_TO_ASPECT_SCANOUT_TO_NATIVE: return "aspect_ratio";
        case NV_SCALING_GPU_SCALING_TO_ASPECT_SCANOUT_TO_CLOSEST: return "aspect_ratio_balanced";
        case NV_SCALING_GPU_SCANOUT_TO_CLOSEST: return "centered_balanced";
        case NV_SCALING_GPU_INTEGER_ASPECT_SCALING: return "integer_scaling";
        default: return nullptr;
    }
}

static bool parse_scaling(const char *text, NV_SCALING *value) {
    if (!text || !value) return false;
    if (std::strcmp(text, "default") == 0) *value = NV_SCALING_DEFAULT;
    else if (std::strcmp(text, "stretched") == 0 || std::strcmp(text, "no_aspect_ratio") == 0)
        *value = NV_SCALING_GPU_SCALING_TO_NATIVE;
    else if (std::strcmp(text, "aspect_ratio") == 0)
        *value = NV_SCALING_GPU_SCALING_TO_ASPECT_SCANOUT_TO_NATIVE;
    else if (std::strcmp(text, "centered") == 0)
        *value = NV_SCALING_GPU_SCANOUT_TO_NATIVE;
    else if (std::strcmp(text, "balanced") == 0)
        *value = NV_SCALING_GPU_SCALING_TO_CLOSEST;
    else if (std::strcmp(text, "aspect_ratio_balanced") == 0)
        *value = NV_SCALING_GPU_SCALING_TO_ASPECT_SCANOUT_TO_CLOSEST;
    else if (std::strcmp(text, "centered_balanced") == 0)
        *value = NV_SCALING_GPU_SCANOUT_TO_CLOSEST;
    else if (std::strcmp(text, "integer_scaling") == 0)
        *value = NV_SCALING_GPU_INTEGER_ASPECT_SCALING;
    else
        return false;
    return true;
}

static void release_config(DisplayConfig &config) {
    for (auto &path : config.paths) {
        if (path.targetInfo) {
            for (NvU32 i = 0; i < path.targetInfoCount; ++i) {
                if (path.targetInfo[i].details) {
                    std::free(path.targetInfo[i].details);
                    path.targetInfo[i].details = nullptr;
                }
            }
            std::free(path.targetInfo);
            path.targetInfo = nullptr;
        }
        if (path.sourceModeInfo) {
            std::free(path.sourceModeInfo);
            path.sourceModeInfo = nullptr;
        }
    }
    config.paths.clear();
    config.count = 0;
}

/* Retrieve the current complete path/topology using NVIDIA's documented
 * count -> path metadata -> target detail sequence. */
static NvAPI_Status get_display_config(DisplayConfig &config) {
    NvAPI_Status status;
    NvU32 count = 0;
    status = NvAPI_DISP_GetDisplayConfig(&count, nullptr);
    if (status != NVAPI_OK || count == 0) return status;

    config.paths.resize(count);
    config.count = count;
    std::memset(config.paths.data(), 0, count * sizeof(NV_DISPLAYCONFIG_PATH_INFO));
    for (NvU32 i = 0; i < count; ++i)
        config.paths[i].version = NV_DISPLAYCONFIG_PATH_INFO_VER;

    status = NvAPI_DISP_GetDisplayConfig(&count, config.paths.data());
    if (status != NVAPI_OK) {
        release_config(config);
        return status;
    }
    config.count = count;

    for (NvU32 i = 0; i < count; ++i) {
        auto &path = config.paths[i];
        path.sourceModeInfo = static_cast<NV_DISPLAYCONFIG_SOURCE_MODE_INFO *>(
            std::calloc(1, sizeof(NV_DISPLAYCONFIG_SOURCE_MODE_INFO)));
        if (!path.sourceModeInfo) {
            release_config(config);
            return NVAPI_OUT_OF_MEMORY;
        }
        if (path.targetInfoCount == 0) continue;
        path.targetInfo = static_cast<NV_DISPLAYCONFIG_PATH_TARGET_INFO *>(
            std::calloc(path.targetInfoCount, sizeof(NV_DISPLAYCONFIG_PATH_TARGET_INFO)));
        if (!path.targetInfo) {
            release_config(config);
            return NVAPI_OUT_OF_MEMORY;
        }
        for (NvU32 j = 0; j < path.targetInfoCount; ++j) {
            path.targetInfo[j].details = static_cast<NV_DISPLAYCONFIG_PATH_ADVANCED_TARGET_INFO *>(
                std::calloc(1, sizeof(NV_DISPLAYCONFIG_PATH_ADVANCED_TARGET_INFO)));
            if (!path.targetInfo[j].details) {
                release_config(config);
                return NVAPI_OUT_OF_MEMORY;
            }
            path.targetInfo[j].details->version = NV_DISPLAYCONFIG_PATH_ADVANCED_TARGET_INFO_VER;
        }
    }

    status = NvAPI_DISP_GetDisplayConfig(&count, config.paths.data());
    if (status != NVAPI_OK) release_config(config);
    config.count = count;
    return status;
}

static NV_DISPLAYCONFIG_PATH_ADVANCED_TARGET_INFO *find_target(
    DisplayConfig &config, NvU32 display_index, NvU32 *display_id_out = nullptr
) {
    NvU32 index = 0;
    for (auto &path : config.paths) {
        for (NvU32 i = 0; i < path.targetInfoCount; ++i, ++index) {
            if (index != display_index) continue;
            if (display_id_out) *display_id_out = path.targetInfo[i].displayId;
            return path.targetInfo[i].details;
        }
    }
    return nullptr;
}

static bool query_scaling(NvU32 display_index, NV_SCALING *mode, NvU32 *display_id) {
    DisplayConfig config;
    NvAPI_Status status = get_display_config(config);
    if (status != NVAPI_OK) return false;
    auto *details = find_target(config, display_index, display_id);
    const bool success = details && scaling_name(details->scaling) != nullptr;
    if (success) *mode = details->scaling;
    release_config(config);
    return success;
}

static bool set_target_scaling(NvU32 display_index, NV_SCALING mode) {
    DisplayConfig config;
    NvAPI_Status status = get_display_config(config);
    if (status != NVAPI_OK) return false;
    auto *details = find_target(config, display_index);
    if (!details) {
        release_config(config);
        return false;
    }
    details->scaling = mode;
    status = NvAPI_DISP_SetDisplayConfig(config.count, config.paths.data(), 0);
    release_config(config);
    return status == NVAPI_OK;
}

int main(int argc, char **argv) {
    NvU32 display_index = 0;
    const char *mode_arg = nullptr;
    const char *operation = "apply";
    NV_SCALING requested = NV_SCALING_GPU_SCALING_TO_ASPECT_SCANOUT_TO_NATIVE;
    NvAPI_Status status = NvAPI_Initialize();
    if (status != NVAPI_OK) {
        std::fprintf(stderr, "NvAPI_Initialize failed: 0x%X\n", status);
        return 2;
    }

    int exit_code = 2;
    for (int i = 1; i < argc; ++i) {
        if (std::strcmp(argv[i], "--display-index") == 0 && i + 1 < argc)
            display_index = static_cast<NvU32>(std::strtoul(argv[++i], nullptr, 10));
        else if (std::strcmp(argv[i], "--mode") == 0 && i + 1 < argc)
            mode_arg = argv[++i];
        else if (std::strcmp(argv[i], "--operation") == 0 && i + 1 < argc)
            operation = argv[++i];
        else {
            std::fprintf(stderr, "Usage: flash-nvidia-scaling.exe --operation apply|restore --display-index N --mode aspect_ratio|stretched|no_aspect_ratio|centered\n");
            goto cleanup;
        }
    }
    if ((std::strcmp(operation, "apply") != 0 && std::strcmp(operation, "restore") != 0) ||
        !parse_scaling(mode_arg ? mode_arg : "aspect_ratio", &requested)) {
        std::fprintf(stderr, "Invalid operation or NVIDIA scaling mode.\n");
        goto cleanup;
    }

    {
        DisplayConfig config;
        status = get_display_config(config);
        if (status != NVAPI_OK) {
            std::fprintf(stderr, "NvAPI_DISP_GetDisplayConfig failed: 0x%X\n", status);
            release_config(config);
            goto cleanup;
        }
        NvU32 display_id = 0;
        auto *details = find_target(config, display_index, &display_id);
        if (!details) {
            std::fprintf(stderr, "NVIDIA display index %u is out of range or has no advanced target data.\n", display_index);
            release_config(config);
            goto cleanup;
        }
        const NV_SCALING previous = details->scaling;
        const char *previous_name = scaling_name(previous);
        if (!previous_name) {
            std::fprintf(stderr, "Previous NVIDIA scaling mode cannot be represented safely; refusing to change it.\n");
            release_config(config);
            goto cleanup;
        }

        details->scaling = requested;
        status = NvAPI_DISP_SetDisplayConfig(config.count, config.paths.data(), 0);
        release_config(config);
        if (status != NVAPI_OK) {
            std::fprintf(stderr, "NvAPI_DISP_SetDisplayConfig failed: 0x%X\n", status);
            goto cleanup;
        }

        NV_SCALING verified = NV_SCALING_DEFAULT;
        NvU32 verified_display_id = 0;
        if (!query_scaling(display_index, &verified, &verified_display_id) ||
            verified != requested || verified_display_id != display_id) {
            const bool rolled_back = set_target_scaling(display_index, previous);
            std::fprintf(stderr, "NVIDIA display scaling read-back verification failed; rollback %s.\n",
                rolled_back ? "succeeded" : "failed");
            goto cleanup;
        }
        std::printf("{\"success\":true,\"provider\":\"nvidia-nvapi\",\"display_index\":%u,\"display_id\":%u,\"previous_mode\":\"%s\",\"applied_mode\":\"%s\"}\n",
            display_index, display_id, previous_name, scaling_name(verified));
        exit_code = 0;
    }

cleanup:
    NvAPI_Unload();
    return exit_code;
}
