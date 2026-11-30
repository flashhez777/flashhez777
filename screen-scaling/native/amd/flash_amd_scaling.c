/*
 * FLASH AMD Adaptive Scaling bridge.
 * Build against the official AMD ADLX SDK. The driver-provided ADLX runtime is
 * loaded by ADLXHelper; this program does not bundle proprietary driver files.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

#include "ADLXHelper.h"
#include "IDisplaySettings.h"
#include "IDisplays.h"
#include "ISystem.h"

static const char *mode_name(ADLX_SCALE_MODE mode) {
    switch (mode) {
        case PRESERVE_ASPECT_RATIO: return "aspect_ratio";
        case FULL_PANEL: return "stretched";
        case CENTERED: return "centered";
        default: return "unknown";
    }
}

static int parse_mode(const char *value, ADLX_SCALE_MODE *mode) {
    if (!value || !mode) return 0;
    if (strcmp(value, "aspect_ratio") == 0) *mode = PRESERVE_ASPECT_RATIO;
    else if (strcmp(value, "stretched") == 0 || strcmp(value, "no_aspect_ratio") == 0) *mode = FULL_PANEL;
    else if (strcmp(value, "centered") == 0) *mode = CENTERED;
    else return 0;
    return 1;
}

static void release_interfaces(
    IADLXDisplayScalingMode *scaling,
    IADLXDisplay *display,
    IADLXDisplayList *list,
    IADLXDisplayServices *services
) {
    if (scaling) scaling->pVtbl->Release(scaling);
    if (display) display->pVtbl->Release(display);
    if (list) list->pVtbl->Release(list);
    if (services) services->pVtbl->Release(services);
}

int main(int argc, char **argv) {
    unsigned long display_index = 0;
    ADLX_SCALE_MODE requested = PRESERVE_ASPECT_RATIO;
    IADLXDisplayServices *services = NULL;
    IADLXDisplayList *displays = NULL;
    IADLXDisplay *display = NULL;
    IADLXDisplayScalingMode *scaling = NULL;
    IADLXSystem *system = NULL;
    ADLX_SCALE_MODE previous = PRESERVE_ASPECT_RATIO;
    ADLX_SCALE_MODE applied = PRESERVE_ASPECT_RATIO;
    adlx_bool supported = false;
    ADLX_RESULT result;
    adlx_uint count = 0;
    int i, exit_code = 2;
    const char *mode_arg = NULL;
    const char *operation = "apply";


    for (i = 1; i < argc; ++i) {
        if (strcmp(argv[i], "--display-index") == 0 && i + 1 < argc) display_index = strtoul(argv[++i], NULL, 10);
        else if (strcmp(argv[i], "--mode") == 0 && i + 1 < argc) mode_arg = argv[++i];
        else if (strcmp(argv[i], "--operation") == 0 && i + 1 < argc) operation = argv[++i];
        else {
            fprintf(stderr, "Usage: flash-amd-scaling.exe --operation apply|restore --display-index N --mode aspect_ratio|stretched|no_aspect_ratio|centered\n");
            return 2;
        }
    }
    if (strcmp(operation, "apply") != 0 && strcmp(operation, "restore") != 0) {
        fprintf(stderr, "Unsupported operation.\n");
        return 2;
    }
    if (!parse_mode(mode_arg ? mode_arg : "aspect_ratio", &requested)) {
        fprintf(stderr, "Unsupported AMD scaling mode.\n");
        return 2;
    }

    result = ADLXHelper_Initialize();
    if (!ADLX_SUCCEEDED(result)) {
        fprintf(stderr, "ADLX initialization failed: %d\n", (int)result);
        return 2;
    }

    system = ADLXHelper_GetSystemServices();
    if (!system) {
        fprintf(stderr, "ADLX system services are unavailable.\n");
        goto cleanup;
    }
    result = system->pVtbl->GetDisplaysServices(system, &services);
    if (!ADLX_SUCCEEDED(result) || !services) {
        fprintf(stderr, "ADLX display service failed: %d\n", (int)result);
        goto cleanup;
    }
    result = services->pVtbl->GetDisplays(services, &displays);
    if (!ADLX_SUCCEEDED(result) || !displays) {
        fprintf(stderr, "ADLX display enumeration failed: %d\n", (int)result);
        goto cleanup;
    }
    count = displays->pVtbl->Size(displays);
    if (display_index >= (unsigned long)count) {
        fprintf(stderr, "Display index %lu is out of range; %u display(s) detected.\n", display_index, (unsigned)count);
        goto cleanup;
    }
    result = displays->pVtbl->At_DisplayList(displays, (adlx_uint)display_index, &display);
    if (!ADLX_SUCCEEDED(result) || !display) {
        fprintf(stderr, "ADLX could not open display index %lu: %d\n", display_index, (int)result);
        goto cleanup;
    }

    result = services->pVtbl->GetScalingMode(services, display, &scaling);
    if (!ADLX_SUCCEEDED(result) || !scaling) {
        fprintf(stderr, "ADLX scaling interface is unavailable: %d\n", (int)result);
        goto cleanup;
    }
    result = scaling->pVtbl->IsSupported(scaling, &supported);
    if (!ADLX_SUCCEEDED(result) || !supported) {
        fprintf(stderr, "This AMD display/driver does not support ADLX display scaling.\n");
        goto cleanup;
    }
    result = scaling->pVtbl->GetMode(scaling, &previous);
    if (!ADLX_SUCCEEDED(result) || strcmp(mode_name(previous), "unknown") == 0) {
        fprintf(stderr, "Could not read the previous AMD scaling mode: %d\n", (int)result);
        goto cleanup;
    }
    result = scaling->pVtbl->SetMode(scaling, requested);
    if (!ADLX_SUCCEEDED(result)) {
        fprintf(stderr, "AMD driver rejected requested scaling mode: %d\n", (int)result);
        goto cleanup;
    }
    result = scaling->pVtbl->GetMode(scaling, &applied);
    if (!ADLX_SUCCEEDED(result) || applied != requested) {
        ADLX_RESULT rollback_result = scaling->pVtbl->SetMode(scaling, previous);
        ADLX_SCALE_MODE restored = PRESERVE_ASPECT_RATIO;
        if (ADLX_SUCCEEDED(rollback_result))
            rollback_result = scaling->pVtbl->GetMode(scaling, &restored);
        fprintf(stderr, "AMD scaling read-back failed; rollback %s. Provider result: %d\\n",
            ADLX_SUCCEEDED(rollback_result) && restored == previous ? "succeeded" : "failed",
            (int)result);
        goto cleanup;
    }

    printf("{\"success\":true,\"provider\":\"amd-adlx\",\"display_index\":%lu,\"previous_mode\":\"%s\",\"applied_mode\":\"%s\"}\n",
        display_index, mode_name(previous), mode_name(applied));
    exit_code = 0;

cleanup:
    release_interfaces(scaling, display, displays, services);
    ADLXHelper_Terminate();
    return exit_code;
}
