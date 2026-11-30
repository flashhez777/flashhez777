/*
 * FLASH Intel Adaptive Scaling bridge.
 * Uses the official Intel Graphics Control Library (IGCL) wrapper and headers.
 * ControlLib.dll is supplied with supported Intel graphics drivers.
 */
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#include "igcl_api.h"

static const char *mode_name(ctl_scaling_type_flags_t value) {
    if (value & CTL_SCALING_TYPE_FLAG_ASPECT_RATIO_CENTERED_MAX) return "aspect_ratio";
    if (value & CTL_SCALING_TYPE_FLAG_STRETCHED) return "stretched";
    if (value & CTL_SCALING_TYPE_FLAG_CENTERED) return "centered";
    if (value & CTL_SCALING_TYPE_FLAG_IDENTITY) return "identity";
    return "unknown";
}

static bool parse_mode(const char *value, ctl_scaling_type_flags_t *mode) {
    if (!value || !mode) return false;
    if (std::strcmp(value, "aspect_ratio") == 0) *mode = CTL_SCALING_TYPE_FLAG_ASPECT_RATIO_CENTERED_MAX;
    else if (std::strcmp(value, "stretched") == 0 || std::strcmp(value, "no_aspect_ratio") == 0) *mode = CTL_SCALING_TYPE_FLAG_STRETCHED;
    else if (std::strcmp(value, "centered") == 0) *mode = CTL_SCALING_TYPE_FLAG_CENTERED;
    else if (std::strcmp(value, "identity") == 0) *mode = CTL_SCALING_TYPE_FLAG_IDENTITY;
    else return false;
    return true;
}

static bool enumerate_outputs(ctl_api_handle_t api, std::vector<ctl_display_output_handle_t> &outputs) {
    uint32_t adapter_count = 0;
    ctl_result_t result = ctlEnumerateDevices(api, &adapter_count, nullptr);
    if (result != CTL_RESULT_SUCCESS || adapter_count == 0) return false;

    std::vector<ctl_device_adapter_handle_t> adapters(adapter_count);
    result = ctlEnumerateDevices(api, &adapter_count, adapters.data());
    if (result != CTL_RESULT_SUCCESS) return false;

    for (auto adapter : adapters) {
        uint32_t display_count = 0;
        result = ctlEnumerateDisplayOutputs(adapter, &display_count, nullptr);
        if (result != CTL_RESULT_SUCCESS || display_count == 0) continue;
        std::vector<ctl_display_output_handle_t> local(display_count);
        result = ctlEnumerateDisplayOutputs(adapter, &display_count, local.data());
        if (result != CTL_RESULT_SUCCESS) continue;
        outputs.insert(outputs.end(), local.begin(), local.end());
    }
    return !outputs.empty();
}

int main(int argc, char **argv) {
    uint32_t display_index = 0;
    const char *mode_arg = nullptr;
    const char *operation = "apply";
    bool requested_enabled = true;
    ctl_scaling_type_flags_t requested = CTL_SCALING_TYPE_FLAG_ASPECT_RATIO_CENTERED_MAX;

    for (int i = 1; i < argc; ++i) {
        if (std::strcmp(argv[i], "--display-index") == 0 && i + 1 < argc) display_index = static_cast<uint32_t>(std::strtoul(argv[++i], nullptr, 10));
        else if (std::strcmp(argv[i], "--mode") == 0 && i + 1 < argc) mode_arg = argv[++i];
        else if (std::strcmp(argv[i], "--operation") == 0 && i + 1 < argc) operation = argv[++i];
        else if (std::strcmp(argv[i], "--enabled") == 0 && i + 1 < argc) {
            const char *value = argv[++i];
            if (std::strcmp(value, "true") == 0 || std::strcmp(value, "1") == 0) requested_enabled = true;
            else if (std::strcmp(value, "false") == 0 || std::strcmp(value, "0") == 0) requested_enabled = false;
            else { std::fprintf(stderr, "--enabled expects true or false.\\n"); return 2; }
        }
        else {
            std::fprintf(stderr, "Usage: flash-intel-scaling.exe --operation apply|restore --display-index N --mode aspect_ratio|stretched|no_aspect_ratio|centered|identity\n");
            return 2;
        }
    }
    if (std::strcmp(operation, "apply") != 0 && std::strcmp(operation, "restore") != 0) {
        std::fprintf(stderr, "Unsupported operation.\n");
        return 2;
    }
    if (!parse_mode(mode_arg ? mode_arg : "aspect_ratio", &requested)) {
        std::fprintf(stderr, "Unsupported Intel scaling mode.\n");
        return 2;
    }

    ctl_init_args_t init{};
    init.Size = sizeof(init);
    init.Version = 0;
    init.AppVersion = CTL_MAKE_VERSION(CTL_IMPL_MAJOR_VERSION, CTL_IMPL_MINOR_VERSION);
    init.flags = 0;
    std::memset(&init.ApplicationUID, 0, sizeof(init.ApplicationUID));

    ctl_api_handle_t api = nullptr;
    ctl_result_t result = ctlInit(&init, &api);
    if (result != CTL_RESULT_SUCCESS || !api) {
        std::fprintf(stderr, "Intel IGCL initialization failed: 0x%X\n", static_cast<unsigned>(result));
        return 2;
    }

    int exit_code = 2;
    std::vector<ctl_display_output_handle_t> outputs;
    if (!enumerate_outputs(api, outputs)) {
        std::fprintf(stderr, "Intel IGCL found no controllable display outputs.\n");
        goto cleanup;
    }
    if (display_index >= outputs.size()) {
        std::fprintf(stderr, "Display index %u is out of range; %zu display(s) detected.\n", display_index, outputs.size());
        goto cleanup;
    }

    {
        ctl_display_output_handle_t output = outputs[display_index];
        ctl_scaling_caps_t caps{};
        caps.Size = sizeof(caps);
        caps.Version = 0;
        result = ctlGetSupportedScalingCapability(output, &caps);
        if (result != CTL_RESULT_SUCCESS) {
            std::fprintf(stderr, "Intel IGCL could not query scaling capabilities: 0x%X\n", static_cast<unsigned>(result));
            goto cleanup;
        }
        if ((caps.SupportedScaling & requested) == 0) {
            std::fprintf(stderr, "Requested Intel scaling mode is not supported by this display/driver.\n");
            goto cleanup;
        }

        ctl_scaling_settings_t previous{};
        previous.Size = sizeof(previous);
        previous.Version = 0;
        result = ctlGetCurrentScaling(output, &previous);
        if (result != CTL_RESULT_SUCCESS || std::strcmp(mode_name(previous.ScalingType), "unknown") == 0) {
            std::fprintf(stderr, "Intel IGCL could not read current scaling: 0x%X\n", static_cast<unsigned>(result));
            goto cleanup;
        }

        ctl_scaling_settings_t desired{};
        desired.Size = sizeof(desired);
        desired.Version = 0;
        desired.Enable = requested_enabled;
        desired.ScalingType = requested;
        desired.HardwareModeSet = false; /* Prefer a virtual modeset; the driver may still require a hardware modeset. */
        result = ctlSetCurrentScaling(output, &desired);
        if (result != CTL_RESULT_SUCCESS) {
            std::fprintf(stderr, "Intel IGCL failed to set scaling: 0x%X\n", static_cast<unsigned>(result));
            goto cleanup;
        }

        ctl_scaling_settings_t verified{};
        verified.Size = sizeof(verified);
        verified.Version = 0;
        result = ctlGetCurrentScaling(output, &verified);
        if (result != CTL_RESULT_SUCCESS || verified.ScalingType != requested || verified.Enable != requested_enabled) {
            ctl_scaling_settings_t rollback = previous;
            rollback.Size = sizeof(rollback);
            rollback.Version = 0;
            ctl_result_t rollback_result = ctlSetCurrentScaling(output, &rollback);
            ctl_scaling_settings_t restored{};
            restored.Size = sizeof(restored);
            restored.Version = 0;
            if (rollback_result == CTL_RESULT_SUCCESS)
                rollback_result = ctlGetCurrentScaling(output, &restored);
            const bool rollback_ok = rollback_result == CTL_RESULT_SUCCESS &&
                restored.ScalingType == previous.ScalingType && restored.Enable == previous.Enable;
            std::fprintf(stderr, "Intel scaling read-back failed; rollback %s. Provider result: 0x%X\\n",
                rollback_ok ? "succeeded" : "failed", static_cast<unsigned>(result));
            goto cleanup;
        }

        std::printf("{\"success\":true,\"provider\":\"intel-igcl\",\"display_index\":%u,\"previous_mode\":\"%s\",\"previous_enabled\":%s,\"applied_mode\":\"%s\",\"applied_enabled\":%s,\"hardware_modeset_requested\":false}\n",
            display_index, mode_name(previous.ScalingType), previous.Enable ? "true" : "false",
            mode_name(verified.ScalingType), verified.Enable ? "true" : "false");
        exit_code = 0;
    }

cleanup:
    ctlClose(api);
    return exit_code;
}
