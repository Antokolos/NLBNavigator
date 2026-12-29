-- Run against a fresh directory using the LuaJIT trace harness.
local adapter, directory = arg[1], arg[2]
local primary_path = directory .. "/trace.tsv"
local sidecar_path = directory .. "/transitions.jsonl"
local open, getenv = io.open, os.getenv
local failed_writes, later_writes, scene_returned = 0, 0, false

os.getenv = function(name)
    if name == "NLB_TEST_TRACE" then return primary_path end
    if name == "NLB_TEST_INSTEAD_PAGE10_TRANSITIONS" then return sidecar_path end
    return getenv(name)
end

io.open = function(path, mode)
    local file, err = open(path, mode)
    if not file or path ~= primary_path or mode ~= "a" then return file, err end
    return {
        close = function() return file:close() end,
        write = function(_, line)
            if failed_writes == 0 and line:match("^1\tfmt\tclick\t") then
                failed_writes = failed_writes + 1
                return nil, "injected one-shot primary formatter write failure"
            end
            if failed_writes > 0 then later_writes = later_writes + 1 end
            return file:write(line)
        end,
    }
end

local page10_key = "v_e40f707a_3934_43b4_b302_9ea6b4461531"
local bar_key = "v_34e50ebc_ea2b_4714_81a1_ae8fca22c399"
local page10 = {key_name = page10_key}
local bar = {key_name = bar_key, enter = function() return true end}
_G[page10_key], _G[bar_key] = page10, bar
local room = page10
here = function() return room end
stead = {
    here = here,
    deref = function(object) return object.key_name end,
    ref = function(object) return object end,
    call = function(object, method) return object[method](object) end,
    go = function(_, destination)
        room = destination
        return stead.call(destination, "enter")
    end,
}
nlb = {
    curloc = here,
    nlbwalk = function(_, _, destination) return stead.go({}, destination) end,
}
iface = {
    fmt = function() return "formatted snapshot" end,
    cmd = function(self, command)
        if command == "click true,1,960,540" then
            nlb:nlbwalk(page10, bar, false)
            self:fmt("click")
            scene_returned = true
        else
            self:fmt(command)
        end
        return "scene"
    end,
}

dofile(adapter)
local click_ok, click_error = pcall(iface.cmd, iface, "click true,1,960,540")
local redraw_ok, redraw_error = pcall(iface.cmd, iface, "way")
local function read(path)
    local file = assert(open(path, "rb"))
    local data = assert(file:read("*a"))
    assert(file:close())
    return data
end
local trace = read(primary_path)
local sidecar = read(sidecar_path)
print(("click_ok=%s, error=%s, scene_returned=%s"):format(
    tostring(click_ok), tostring(click_error), tostring(scene_returned)))
print(("redraw_ok=%s, error=%s, failed_writes=%d, later_writes=%d"):format(
    tostring(redraw_ok), tostring(redraw_error), failed_writes, later_writes))
assert(failed_writes == 1, "fault injection missed the associated primary formatter")
assert(sidecar:find('"edge_id":"return:e40f707a-3934-43b4-b302-9ea6b4461531"', 1, true),
    "the sidecar did not record the confirmed module return")
assert(sidecar:find('"trace_seq":1,"trace_kind":"fmt"', 1, true),
    "the sidecar did not record the original formatter association")
if click_ok then
    assert(scene_returned and trace:find("\n1\tscene\tclick true,1,960,540\t", 1, true),
        "the baseline did not reproduce a scene reusing the formatter sequence")
    error("false success: a scene reused the failed formatter sequence")
end
assert(tostring(click_error):find("Page10 primary snapshot write failed", 1, true), click_error)
assert(not scene_returned and not redraw_ok, "an invalid primary trace allowed the scene or redraw")
assert(later_writes == 0 and not trace:find("\n1\t", 1, true), "the failed sequence was reused")
print("PASS: failed formatter rejected the click and blocked primary sequence reuse")
