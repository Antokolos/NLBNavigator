/* Диагностика вызовов SDL2 в собственном тестовом процессе. */
#define _GNU_SOURCE
#include <SDL.h>
#include <SDL_syswm.h>
#include <dlfcn.h>
#include <link.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define NEXT(name) __typeof__(&name) original = dlsym(RTLD_NEXT, #name)

static void point(const char *function, const char *position)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    fprintf(stderr, "SDL2-PROBE %lld.%03ld pid=%ld %s %s\n",
            (long long)ts.tv_sec, ts.tv_nsec / 1000000, (long)getpid(), function, position);
}

static int libraries(struct dl_phdr_info *info, size_t size, void *data)
{
    (void)size;
    (void)data;
    const char *path = info->dlpi_name;
    if (strstr(path, "libSDL2") || strstr(path, "libGL") || strstr(path, "libEGL") ||
        strstr(path, "libgallium") || strstr(path, "_dri.so") || strstr(path, "libX11") ||
        strstr(path, "libxcb") || strstr(path, "libLLVM") || strstr(path, "libgbm"))
        fprintf(stderr, "SDL2-LIB %s\n", path);
    return 0;
}

int SDL_Init(Uint32 flags)
{
    NEXT(SDL_Init);
    point(__func__, "enter");
    int result = original(flags);
    point(__func__, "leave");
    SDL_version version;
    SDL_GetVersion(&version);
    fprintf(stderr, "SDL2-INIT rc=%d flags=0x%x version=%u.%u.%u driver=%s\n", result, flags,
            version.major, version.minor, version.patch,
            SDL_GetCurrentVideoDriver() ? SDL_GetCurrentVideoDriver() : "-");
    return result;
}

SDL_Window *SDL_CreateWindow(const char *title, int x, int y, int w, int h, Uint32 flags)
{
    NEXT(SDL_CreateWindow);
    fprintf(stderr, "SDL2-WINDOW flags=0x%x x=%d y=%d w=%d h=%d\n", flags, x, y, w, h);
    point(__func__, "enter");
    SDL_Window *window = original(title, x, y, w, h, flags);
    point(__func__, "leave");
    if (window) {
        SDL_SysWMinfo info;
        SDL_VERSION(&info.version);
        if (SDL_GetWindowWMInfo(window, &info) && info.subsystem == SDL_SYSWM_X11)
            fprintf(stderr, "SDL2-WINDOW xid=0x%lx\n", info.info.x11.window);
    } else {
        fprintf(stderr, "SDL2-WINDOW error=%s\n", SDL_GetError());
    }
    dl_iterate_phdr(libraries, NULL);
    return window;
}

int SDL_SetWindowDisplayMode(SDL_Window *window, const SDL_DisplayMode *mode)
{
    NEXT(SDL_SetWindowDisplayMode);
    point(__func__, "enter");
    int result = original(window, mode);
    point(__func__, "leave");
    return result;
}

SDL_Renderer *SDL_CreateRenderer(SDL_Window *window, int index, Uint32 flags)
{
    NEXT(SDL_CreateRenderer);
    const char *hint = SDL_GetHint(SDL_HINT_RENDER_DRIVER);
    fprintf(stderr, "SDL2-RENDER requested_flags=0x%x hint=%s\n", flags, hint ? hint : "-");
    point(__func__, "enter");
    SDL_Renderer *renderer = original(window, index, flags);
    point(__func__, "leave");
    SDL_RendererInfo info;
    if (renderer && SDL_GetRendererInfo(renderer, &info) == 0)
        fprintf(stderr, "SDL2-RENDER actual=%s flags=0x%x\n", info.name, info.flags);
    else if (!renderer)
        fprintf(stderr, "SDL2-RENDER error=%s\n", SDL_GetError());
    dl_iterate_phdr(libraries, NULL);
    return renderer;
}

void SDL_RenderPresent(SDL_Renderer *renderer)
{
    NEXT(SDL_RenderPresent);
    static unsigned samples;
    const int observe = samples < 3;
    if (observe) {
        ++samples;
        point(__func__, "enter");
    }
    original(renderer);
    if (observe)
        point(__func__, "leave");
}

int SDL_WaitEventTimeout(SDL_Event *event, int timeout)
{
    NEXT(SDL_WaitEventTimeout);
    static unsigned samples;
    const int observe = samples < 3;
    if (observe) {
        ++samples;
        point(__func__, "enter");
    }
    int result = original(event, timeout);
    if (observe) {
        point(__func__, "leave");
        if (result && event)
            fprintf(stderr, "SDL2-EVENT type=0x%x\n", event->type);
    }
    return result;
}
