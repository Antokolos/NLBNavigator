#include <lauxlib.h>
#include <lualib.h>
#include <stdio.h>

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    lua_State *state = luaL_newstate();
    if (!state) return 3;
    luaL_openlibs(state);
    lua_createtable(state, argc - 2, 1);
    for (int i = 1; i < argc; ++i) {
        lua_pushstring(state, argv[i]);
        lua_rawseti(state, -2, i - 1);
    }
    lua_setglobal(state, "arg");
    int code = luaL_dofile(state, argv[1]);
    if (code) fprintf(stderr, "%s\n", lua_tostring(state, -1));
    lua_close(state);
    return code ? 1 : 0;
}
