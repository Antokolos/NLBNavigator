/* Наблюдение очередей Openbox 3.6.1. X11-вызовы передаются без подмены. */
#define _GNU_SOURCE
#include <X11/Xlib.h>
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

#define NEXT(name) __typeof__(&name) original = dlsym(RTLD_NEXT, #name)

typedef void (*queue_callback)(const XEvent *, void *);
static queue_callback event_process;
static void *event_data;
static Window queued_window, dispatch_window, frame_window;
static unsigned pending_samples;
static int in_main_loop;

static void report(const char *stage, Window window, unsigned long serial, int value)
{
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    fprintf(stderr, "WM-OBS %lld.%06ld %s xid=0x%lx serial=%lu value=%d loop=%d\n",
            (long long)now.tv_sec, now.tv_nsec / 1000, stage, window, serial, value, in_main_loop);
}

static void observe_dispatch(const XEvent *event, void *data)
{
    if (event->type == MapRequest) {
        dispatch_window = event->xmaprequest.window;
        /* Наблюдение одного последнего XID дополняет явные записи всех MapRequest. */
        if (queued_window == dispatch_window)
            queued_window = None;
        report("MapRequest-dispatch-enter", dispatch_window, event->xany.serial, 0);
        event_process(event, data);
        report("MapRequest-dispatch-leave", dispatch_window, event->xany.serial, 0);
        dispatch_window = frame_window = None;
    } else {
        event_process(event, data);
    }
}

void xqueue_add_callback(queue_callback callback, void *data)
{
    NEXT(xqueue_add_callback);
    Dl_info caller;
    if (dladdr(__builtin_return_address(0), &caller) && caller.dli_sname &&
        strcmp(caller.dli_sname, "event_startup") == 0) {
        event_process = callback;
        event_data = data;
        callback = observe_dispatch;
        report("event-process-hook", None, 0, 0);
    }
    original(callback, data);
}

void xqueue_remove_callback(queue_callback callback, void *data)
{
    NEXT(xqueue_remove_callback);
    original(callback == event_process && data == event_data ? observe_dispatch : callback, data);
}

void xqueue_listen(void)
{
    NEXT(xqueue_listen);
    report("xqueue-listen", None, 0, 0);
    original();
}

void g_main_loop_run(void *loop)
{
    NEXT(g_main_loop_run);
    in_main_loop = 1;
    report("main-loop-enter", None, 0, 0);
    original(loop);
    in_main_loop = 0;
    report("main-loop-leave", None, 0, 0);
}

int XNextEvent(Display *display, XEvent *event)
{
    NEXT(XNextEvent);
    int result = original(display, event);
    if (result == 0 && event->type == MapRequest) {
        queued_window = event->xmaprequest.window;
        pending_samples = 0;
        report("MapRequest-read-from-Xlib", queued_window, event->xany.serial, 0);
    }
    return result;
}

int XPending(Display *display)
{
    NEXT(XPending);
    int result = original(display);
    if (queued_window != None && pending_samples < 8) {
        ++pending_samples;
        report("XPending-before-dispatch", queued_window, 0, result);
    }
    return result;
}

int XSync(Display *display, Bool discard)
{
    NEXT(XSync);
    if (discard)
        report("XSync-discard", queued_window, 0, discard);
    return original(display, discard);
}

int XReparentWindow(Display *display, Window window, Window parent, int x, int y)
{
    NEXT(XReparentWindow);
    if (dispatch_window != None && window == dispatch_window) {
        frame_window = parent;
        report("XReparentWindow-client", window, parent, 0);
    }
    return original(display, window, parent, x, y);
}

int XMapWindow(Display *display, Window window)
{
    NEXT(XMapWindow);
    if (dispatch_window != None && (window == dispatch_window || window == frame_window))
        report("XMapWindow-from-WM", window, dispatch_window, 0);
    return original(display, window);
}
