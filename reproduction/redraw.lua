-- Disposable redraw control. Run two real look commands after the target scene is published.
do
    local target = v_e10b657b_d06c_4b34_be66_a7322266755c
    local original = iface.cmd
    local completed, busy = 0, false
    local function pack(...)
        return { n = select("#", ...), ... }
    end
    iface.cmd = function(self, command, ...)
        local values = pack(original(self, command, ...))
        if command == "way" and stead.here() == target and completed < 2 and not busy then
            local state = rawget(_G, "__nlb_trace_state")
            if state and state.last_scene then
                local file = assert(io.open(os.getenv("NLB_TEST_INSTEAD_AUTO_ENTRY_LOG"), "rb"))
                local events = file:read("*a")
                file:close()
                local entry_seq = events:match('"event":"snapshot_begin","input_ref":"instead:seq:(%d+)"')
                if entry_seq and state.last_scene >= tonumber(entry_seq) then
                    busy = true
                    local before = state.last_scene
                    local rendered = iface:cmd("look")
                    assert(type(rendered) == "string" and stead.here() == target)
                    assert(state.last_scene > before)
                    completed = completed + 1
                    print("ACCEPT_REDRAW " .. completed .. " seq=" .. state.last_scene .. " actual=page23")
                    busy = false
                end
            end
        end
        return unpack(values, 1, values.n)
    end
end
