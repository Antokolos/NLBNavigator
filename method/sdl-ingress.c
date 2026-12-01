#define _POSIX_C_SOURCE 200809L
#include <SDL2/SDL.h>
#include <dlfcn.h>
#include <stdio.h>
#include <time.h>

static void log_button(const char *origin, const SDL_Event *event) {
    if (event == NULL || (event->type != SDL_MOUSEBUTTONDOWN &&
                          event->type != SDL_MOUSEBUTTONUP))
        return;
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    fprintf(stderr,
            "SDL_INGRESS %lld%09ld %s type=%u ts=%u button=%u window=%u x=%d y=%d\n",
            (long long)now.tv_sec, now.tv_nsec, origin, event->type,
            event->button.timestamp, event->button.button, event->button.windowID,
            event->button.x, event->button.y);
}

int SDL_WaitEvent(SDL_Event *event) {
    static int (*original)(SDL_Event *);
    if (!original) original = dlsym(RTLD_NEXT, "SDL_WaitEvent");
    int count = original(event);
    if (count > 0) log_button("WaitEvent", event);
    return count;
}

int SDL_PollEvent(SDL_Event *event) {
    static int (*original)(SDL_Event *);
    if (!original) original = dlsym(RTLD_NEXT, "SDL_PollEvent");
    int count = original(event);
    if (count > 0) log_button("PollEvent", event);
    return count;
}

int SDL_PeepEvents(SDL_Event *events, int requested, SDL_eventaction action,
                   Uint32 min, Uint32 max) {
    static int (*original)(SDL_Event *, int, SDL_eventaction, Uint32, Uint32);
    if (!original) original = dlsym(RTLD_NEXT, "SDL_PeepEvents");
    int count = original(events, requested, action, min, max);
    if (action == SDL_GETEVENT && events && min == SDL_MOUSEBUTTONDOWN && max == min)
        for (int i = 0; i < count; ++i) log_button("PeepEvents(GET_MOUSE_DOWN)", &events[i]);
    return count;
}
