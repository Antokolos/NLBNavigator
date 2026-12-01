#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    FILE *source = fopen(argv[1], "rb");
    if (!source) return 3;
    unsigned w, h, max;
    if (fscanf(source, "P6 %u %u %u", &w, &h, &max) != 3 ||
        fgetc(source) != '\n' || w != 1920 || h != 1080 || max != 255)
        return 4;
    Display *display = XOpenDisplay(NULL);
    if (!display) return 5;
    int screen = DefaultScreen(display);
    Window root = RootWindow(display, screen);
    int depth = DefaultDepth(display, screen);
    Visual *visual = DefaultVisual(display, screen);
    if (DisplayWidth(display, screen) != (int)w ||
        DisplayHeight(display, screen) != (int)h || depth != 24 ||
        visual->red_mask != 0xff0000 || visual->green_mask != 0x00ff00 ||
        visual->blue_mask != 0x0000ff)
        return 6;
    XImage *image = XCreateImage(display, visual, depth, ZPixmap, 0, NULL, w, h, 32, 0);
    if (!image) return 7;
    image->data = calloc(h, (size_t)image->bytes_per_line);
    if (!image->data) return 8;
    for (unsigned y = 0; y < h; ++y)
        for (unsigned x = 0; x < w; ++x) {
            unsigned char rgb[3];
            if (fread(rgb, 1, 3, source) != 3) return 9;
            XPutPixel(image, (int)x, (int)y,
                      ((unsigned long)rgb[0] << 16) | ((unsigned long)rgb[1] << 8) | rgb[2]);
        }
    fclose(source);
    Pixmap background = XCreatePixmap(display, root, w, h, (unsigned)depth);
    GC gc = XCreateGC(display, background, 0, NULL);
    XPutImage(display, background, gc, image, 0, 0, 0, 0, w, h);
    XSetWindowBackgroundPixmap(display, root, background);
    XClearWindow(display, root);
    XSync(display, False);
    XFreeGC(display, gc);
    XDestroyImage(image);
    XSetCloseDownMode(display, RetainPermanent);
    XCloseDisplay(display);
    return 0;
}
