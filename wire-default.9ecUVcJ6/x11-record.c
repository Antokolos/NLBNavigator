/* Read-only X11 protocol observation on the run's isolated display. */
#include <X11/Xlib.h>
#include <X11/Xproto.h>
#include <X11/extensions/record.h>
#include <errno.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static uint32_t xid(const unsigned char *data, int swap)
{
    uint32_t value;
    memcpy(&value, data, sizeof(value));
    return swap ? __builtin_bswap32(value) : value;
}

static void received(XPointer closure, XRecordInterceptData *event)
{
    (void)closure;
    if (event->category == XRecordStartOfData) {
        puts("READY");
    } else if (event->data_len >= 2) {
        unsigned int type = event->data[0] & 127;
        if (event->category == XRecordFromClient
            && (type == X_CreateWindow || type == X_MapWindow || type == X_MapSubwindows
                || type == X_UnmapWindow || type == X_ConfigureWindow)) {
            printf("request opcode=%u client=0x%lx seq=%lu server_ms=%lu window=0x%x\n", type, event->id_base,
                event->client_seq, event->server_time, xid(event->data + 4, event->client_swapped));
        } else if (event->category == XRecordFromServer && event->data_len >= 3
                   && (type == MapNotify || type == MapRequest || type == UnmapNotify || type == DestroyNotify)) {
            printf("delivered type=%u recipient=0x%lx seq=%lu server_ms=%lu event=0x%x window=0x%x\n",
                type, event->id_base, event->client_seq, event->server_time,
                xid(event->data + 4, event->client_swapped), xid(event->data + 8, event->client_swapped));
        }
    }
    fflush(stdout);
    XRecordFreeData(event);
}

int main(int argc, char **argv)
{
    if (argc != 2 || (pid_t)strtol(argv[1], NULL, 10) != getppid()) return 2;
    pid_t parent = getppid();
    Display *control = XOpenDisplay(NULL);
    Display *events = XOpenDisplay(NULL);
    int major = 0, minor = 0;
    if (!control || !events || !XRecordQueryVersion(control, &major, &minor)) return 3;
    XRecordRange *range = XRecordAllocRange();
    if (!range) return 4;
    range->core_requests.first = X_CreateWindow;
    range->core_requests.last = X_ConfigureWindow;
    range->delivered_events.first = DestroyNotify;
    range->delivered_events.last = MapRequest;
    XRecordClientSpec clients = XRecordAllClients;
    XRecordContext context = XRecordCreateContext(control, XRecordFromServerTime | XRecordFromClientSequence,
                                                   &clients, 1, &range, 1);
    if (!context) return 5;
    XSync(control, False);
    if (!XRecordEnableContextAsync(events, context, received, NULL)) return 6;
    XFlush(events);
    struct pollfd descriptor = {ConnectionNumber(events), POLLIN, 0};
    while (getppid() == parent) {
        int status = poll(&descriptor, 1, 150);
        if (status < 0 && errno != EINTR) break;
        if (status > 0 && descriptor.revents & POLLIN) XRecordProcessReplies(events);
        if (descriptor.revents & (POLLHUP | POLLERR | POLLNVAL)) break;
    }
    return 0;
}
