-- Адаптер тестовой трассировки. Устанавливается после загрузки модулей экспорта.
local trace_path = os.getenv("NLB_TEST_TRACE")
if not trace_path or not iface or type(iface.cmd) ~= "function" or not nlb then
    return
end

local watched_variables = {}
for name in (os.getenv("NLB_TEST_STATE_VARS") or ""):gmatch("[^,]+") do
    watched_variables[#watched_variables + 1] = name
end

-- main.lua исполняется повторно при загрузке. Обе обёртки читают одно состояние
-- из _G, а при создании новой Lua VM счётчик восстанавливается из TSV.
local state = rawget(_G, "__nlb_trace_state")
if not state then
    state = {
        wrapped = setmetatable({}, { __mode = "k" }),
        active = {},
        -- STEAD сериализует глобальные таблицы с подчёркиванием. Этот хук
        -- оставляет состояние адаптера вне игрового сохранения.
        save = function() end,
    }
    _G.__nlb_trace_state = state
end

local function append_line(path, line)
    local file, err = io.open(path, "a")
    if not file then
        print("NLB_TEST_TRACE: не удалось открыть файл: " .. tostring(err))
        return false
    end
    local written, write_error = file:write(line .. "\n")
    local closed, close_error = file:close()
    if not written or not closed then
        print("NLB_TEST_TRACE: не удалось записать строку: " .. tostring(write_error or close_error))
        return false
    end
    return true
end

if state.path ~= trace_path then
    local last_seq, need_header = 0, true
    local existing = io.open(trace_path, "r")
    if existing then
        for line in existing:lines() do
            need_header = false
            local seq = tonumber(line:match("^(%d+)\t"))
            if seq and seq > last_seq then last_seq = seq end
        end
        existing:close()
    end
    local header = "# seq\tkind\tcommand\targuments\trendered\tpage_id\tlocation_id\troom_id\tscreen_kind\tpage_name\tbackground\tportion_index\tportion_count\tmore\troom_text\taction_text\tobjects_text\tplayer_text\twolfiness\thp\tbarExit\tforestExit\twolvesTalk\tguardDone\tend_screen"
    if #watched_variables > 0 then header = header .. "\tvariables" end
    if need_header and not append_line(trace_path, header) then
        state.snapshot = nil
        return
    end
    state.path, state.sequence = trace_path, last_seq
end

-- Узкая диагностика P2-02. Отдельный новый файл на процесс, вне профиля игры.
local entry_path = os.getenv("NLB_TEST_INSTEAD_AUTO_ENTRY_LOG")
local wolves_id = "f293bb53-86f5-4600-ac29-3b60e8da760e"
local target_id = "e10b657b-d06c-4b34-be66-a7322266755c"
local wolves, target, page16_choices
if entry_path and entry_path ~= "" then
    wolves = rawget(_G, "v_f293bb53_86f5_4600_ac29_3b60e8da760e")
    target = rawget(_G, "v_e10b657b_d06c_4b34_be66_a7322266755c")
    page16_choices = rawget(_G, "v_3792ac23_4da9_4539_a393_95780a98771a_choices")
    assert(wolves and target and page16_choices, "P2-02: не найдены комнаты закреплённого экспорта")
    if state.entry_path ~= entry_path then
        local existing = io.open(entry_path, "rb")
        if existing then
            existing:close()
            error("P2-02: для событий нужен новый отдельный файл")
        end
        local file = assert(io.open(entry_path, "wb"))
        assert(file:close())
        state.entry_path = entry_path
    end
else
    entry_path = nil
end

local function entry_line(line)
    assert(append_line(entry_path, line), "P2-02: не записана диагностика автовхода")
end

local function write_entries(frame, kind, sequence)
    if not frame or frame.entries == 0 then return end
    assert(kind == "scene", "P2-02: у выбора с автовходом отсутствует итоговая сцена")
    local ref = '"instead:seq:' .. sequence .. '"'
    for _ = 1, frame.entries do
        entry_line('{"event":"edge_followed","input_ref":' .. ref
            .. ',"edge_id":"enter:' .. wolves_id .. '","source_page":"' .. wolves_id
            .. '","target_page":"' .. target_id .. '","trigger":"auto"}')
    end
    entry_line('{"event":"snapshot_begin","input_ref":' .. ref .. '}')
end

-- Состояние отрисовки публикуется отдельно от семантических строк и seq.
-- Проверка только читает флаги экспорта и никогда не завершает анимацию.
local readiness_path = os.getenv("NLB_TEST_READINESS")
state.report_readiness = readiness_path and function()
    local ready = type(vn) ~= "table" or vn.stopped == nil
        or (vn.stopped and not vn.bg_changing)
    local status = string.format("%d\t%s", state.last_scene or 0, ready and "ready" or "busy")
    if status ~= state.last_readiness then
        local ok, written = pcall(append_line, readiness_path, status)
        if ok and written then state.last_readiness = status end
        if not ok then print("NLB_TEST_READINESS: " .. tostring(written)) end
    end
end or nil

local unpack_values = table.unpack or unpack

local function pack(...)
    return { n = select("#", ...), ... }
end

local function encode_field(value)
    local text = value == nil and "" or tostring(value)
    return (text:gsub("[%%\t\r\n]", function(character)
        return string.format("%%%02X", string.byte(character))
    end))
end

local function safe_value(fn)
    local ok, value = pcall(fn)
    if ok then return value end
    return nil
end

local function json_string(value)
    return '"' .. (value:gsub('[%z\1-\31\\"]', function(character)
        return string.format("\\u%04x", string.byte(character))
    end)) .. '"'
end

local function book_variables_json()
    local entries = {}
    for _, name in ipairs(watched_variables) do
        local value = safe_value(function() return _G["_" .. name] end)
        local encoded
        if type(value) == "string" then
            encoded = json_string(value)
        elseif type(value) == "boolean" then
            encoded = tostring(value)
        elseif type(value) == "number" and value == value and math.abs(value) ~= math.huge then
            encoded = string.format("%.17g", value)
        end
        if encoded ~= nil then
            entries[#entries + 1] = json_string(name) .. ":" .. encoded
        end
    end
    return "{" .. table.concat(entries, ",") .. "}"
end

local id_by_object = {}
for name, value in pairs(_G) do
    if type(value) == "table" then
        id_by_object[value] = name
    end
end

local function split_location_id(name)
    if not name then return "", false end
    local choices_id = name:match("^v_(.+)_choices$")
    if choices_id then return (choices_id:gsub("_", "-")), true end
    local page = name:match("^v_(.+)$")
    if page then return (page:gsub("_", "-")), false end
    return "", false
end

local function snapshot(command, kind, arguments, rendered, room_text, action_text, objects_text, player_text,
                        frame, page10_frame)
    if state.page10_failed_path == state.path then
        error("Page10 primary snapshot write failed; trace cannot continue")
    end
    local sequence = state.sequence + 1
    write_entries(frame, kind, sequence)
    local location = safe_value(function() return nlb:curloc() end)
    local room = safe_value(function() return here() end)
    local location_name = location and id_by_object[location] or ""
    local room_name = room and id_by_object[room] or ""
    local page_id, location_is_choices = split_location_id(location_name)
    local room_page_id, room_is_choices = split_location_id(room_name)
    if page_id == "" then page_id = room_page_id end

    local screen_kind = "page"
    if location_is_choices or room_is_choices then
        screen_kind = "choices"
    elseif room ~= nil and location ~= nil and room ~= location then
        screen_kind = "overlay"
    end

    -- Экран конца («начать заново»): комната v_<id>_choices, все объекты которой — _try_again
    -- (nlb.lua), как is_end в vn.lua экспорта. Обычный экран вариантов — тоже _choices, но с
    -- вариантами-объектами, поэтому одного screen_kind "choices" мало
    local end_screen = false
    if room_is_choices or location_is_choices then
        end_screen = safe_value(function()
            if type(_G._try_again) ~= "table" then return false end
            local any, only = false, true
            for _, v in ipairs(objs()) do
                any = true
                if stead.nameof(v) ~= stead.nameof(_G._try_again) then only = false end
            end
            return any and only
        end) == true
    end

    local page_name = safe_value(function() return location and location.nam end) or ""
    local background = safe_value(function() return vn and vn._bg end) or ""

    local portion_index, portion_count, more = 0, 0, false
    local pg = _G.paginator
    local real_text = _G.game and game._realdisp
    if type(pg) == "table" and type(real_text) == "string" then
        local delimiter = pg.delim
        if type(delimiter) == "string" and delimiter ~= "" then
            local next_page = tonumber(pg._page) or 1
            local starts = {}
            local cursor = 1
            pcall(function()
                while cursor <= #real_text + 1 do
                    local first, last = real_text:find(delimiter, cursor)
                    local finish = first and (first - 1) or #real_text
                    local segment = real_text:sub(cursor, finish)
                    if segment:find("%S") then
                        starts[#starts + 1] = cursor
                    end
                    if not first then break end
                    cursor = last + 1
                end
            end)
            local completed = 0
            for _, start in ipairs(starts) do
                if start < next_page then completed = completed + 1 end
            end
            portion_count = #starts
            -- _page points to the next visible segment, except on the final segment
            -- where text_page() sets _last without moving _page.
            portion_index = pg._last and completed or math.max(0, completed - 1)
        end
        more = not pg._last
    end

    local fields = {
        sequence, kind, command, arguments, rendered, page_id, location_name, room_name,
        screen_kind, page_name, background, portion_index, portion_count, more,
        room_text, action_text, objects_text, player_text, _wolfiness, _hp,
        _barExit, _forestExit, _wolvesTalk, _guardDone, end_screen
    }
    local encoded = {}
    -- Numeric iteration preserves empty fields when a Lua value is nil.
    for index = 1, 25 do encoded[index] = encode_field(fields[index]) end
    if #watched_variables > 0 then encoded[26] = encode_field(book_variables_json()) end
    if append_line(state.path, table.concat(encoded, "\t")) then
        state.sequence = sequence
        if kind == "scene" then state.last_scene = sequence end
    elseif page10_frame then
        -- The sidecar already named this sequence. A later snapshot must not reuse it.
        state.page10_failed_path = state.path
        error("Page10 primary snapshot write failed (" .. kind .. ")")
    elseif entry_path then
        error("P2-02: не записана строка основной трассы")
    end
end

state.snapshot = snapshot

-- Старый wrapper может оставаться внутри нового хука экспорта. В цепочке
-- пишет только активная обёртка. Проверяем её до вызова оригинала: load
-- может заменить хук, пока старая команда ещё выполняется. Результат
-- записываем через актуальный snapshot, уже с объектами загруженной сцены.
local function is_active(key, wrapper)
    local current = rawget(_G, "__nlb_trace_state")
    return current and current.active[key] == wrapper
end

local function record(...)
    local current = rawget(_G, "__nlb_trace_state")
    if current and current.snapshot then current.snapshot(...) end
end

local function install(key, make_wrapper, owner, field)
    owner = owner or iface
    field = field or key
    local original = owner[field]
    if type(original) ~= "function" then
        state.active[key] = nil
        return
    end
    if state.wrapped[original] ~= key then
        local wrapper
        wrapper = make_wrapper(original, function() return is_active(key, wrapper) end)
        state.wrapped[wrapper] = key
        owner[field] = wrapper
    end
    state.active[key] = owner[field]
end

-- При ошибке восстанавливаем область вызова и передаём исходную ошибку.
local function scoped(key, value, fn, ...)
    local previous = state[key]
    state[key] = value
    local result = pack(pcall(fn, ...))
    state[key] = previous
    if not result[1] then error(result[2], 0) end
    return unpack_values(result, 2, result.n)
end

if entry_path then
    install("autos", function(original, active)
        return function(self, ...)
            if not active() or self ~= wolves then return original(self, ...) end
            return scoped("wolves_autos", self, original, self, ...)
        end
    end, wolves)

    install("go", function(original, active)
        return function(player, destination, ...)
            local probe = active() and state.wolves_walk
            if probe then
                probe.calls = probe.calls + 1
                if probe.calls == 1 then probe.destination = stead.ref(destination) end
            end
            return original(player, destination, ...)
        end
    end, stead)

    install("enter", function(original, active)
        return function(self, ...)
            local probe = active() and state.wolves_walk
            local result = pack(original(self, ...))
            if probe and self == target then
                probe.enters = probe.enters + 1
                -- Условие отказа в активном stead2/walk.lua для API 2.3.0.
                probe.rejected = result[2] == false or (result[1] == false and result[2] == nil)
            end
            return unpack_values(result, 1, result.n)
        end
    end, target)

    install("nlbwalk", function(original, active)
        return function(self, source, destination, technical, ...)
            if not active() or state.wolves_autos ~= wolves or self ~= nlb
                or source ~= wolves or destination ~= target or technical ~= true then
                return original(self, source, destination, technical, ...)
            end
            if state.wolves_walk then
                -- Сохраняем внешний probe, чтобы вложенный stead.go был виден.
                return original(self, source, destination, technical, ...)
            end
            local before = stead.here()
            local probe = { calls = 0, enters = 0 }
            local result = pack(scoped("wolves_walk", probe, original, self, source, destination, technical, ...))
            if before == wolves and stead.here() == target and probe.calls == 1
                and probe.destination == target and probe.enters == 1 and not probe.rejected then
                local frame = state.choice_command
                if frame then
                    frame.entries = frame.entries + 1
                else
                    entry_line('{"event":"edge_attribution_gap","edge_id":"enter:' .. wolves_id .. '"}')
                end
            end
            return unpack_values(result, 1, result.n)
        end
    end, nlb)
end

-- The pinned page10 click can enter several rooms inside one stead.go.
-- Buffer walks in dispatch order and confirm each at the real room entry.
local page10_path = os.getenv("NLB_TEST_INSTEAD_PAGE10_TRANSITIONS")
if page10_path == "" then page10_path = nil end
local page10 = "e40f707a-3934-43b4-b302-9ea6b4461531"
local bar = "34e50ebc-ea2b-4714-81a1-ae8fca22c399"
local forest = "5ce20904-0ac9-422b-b8c6-ad6dbc89d981"
local intro = "8bee9a84-d4f6-4ccd-857e-873bd07eb922"
local page15 = "05837065-8160-469f-8b29-e07d87549656"
local page10_edges = {
    [page10] = { target = bar, edge = "return:" .. page10, trigger = "choice" },
    [bar] = { target = forest, edge = "aba85d01-e4bf-4c0f-bea9-3a93948914ed", trigger = "auto" },
    [forest] = { target = intro, edge = "enter:" .. forest, trigger = "auto" },
    [intro] = { target = page15, edge = "enter:" .. intro, trigger = "auto" },
}

local function room_name(room)
    local name = room and stead.deref(room)
    return type(name) == "string" and name or id_by_object[room]
end

local function room_id(room)
    return split_location_id(room_name(room))
end

if page10_path then
    assert(not entry_path, "Select one INSTEAD transition diagnostic per run")
    if state.page10_path ~= page10_path then
        local existing = io.open(page10_path, "rb")
        if existing then
            existing:close()
            error("Page10 transitions require a new separate file")
        end
        local file = assert(io.open(page10_path, "wb"))
        assert(file:close())
        state.page10_path = page10_path
    end

    install("call", function(original, active)
        return function(room, method, ...)
            local walk = active() and state.page10_go
            if not walk or method ~= "enter" or room ~= walk.destination or stead.here() ~= room then
                return original(room, method, ...)
            end
            local result = pack(original(room, method, ...))
            local rejected = result[2] == false or (result[1] == false and result[2] == nil)
            walk.entered = not rejected
            return unpack_values(result, 1, result.n)
        end
    end, stead)

    install("page10_go", function(original, active)
        return function(player, destination, ...)
            local walk = active() and state.page10_walk
            if not walk or stead.ref(destination) ~= walk.destination then
                return original(player, destination, ...)
            end
            local physical_source = stead.here()
            local parent = state.page10_go
            local result = pack(scoped("page10_go", walk, original, player, destination, ...))
            if walk.entered and (stead.here() == walk.destination or walk.departed)
                and room_id(physical_source) == walk.source then
                walk.confirmed = true
                if parent and physical_source == parent.destination then parent.departed = true end
            end
            return unpack_values(result, 1, result.n)
        end
    end, stead, "go")

    install("page10_nlbwalk", function(original, active)
        return function(self, source, destination, technical, ...)
            local frame = active() and state.page10_input
            local from = frame and room_id(source)
            local info = from and page10_edges[from]
            local target = type(destination) == "string" and stead.ref(destination) or destination
            if not info or room_id(target) ~= info.target then
                return original(self, source, destination, technical, ...)
            end
            local walk = { source = from, destination = target, info = info, technical = technical == true }
            frame.walks[#frame.walks + 1] = walk
            return scoped("page10_walk", walk, original, self, source, destination, technical, ...)
        end
    end, nlb, "nlbwalk")
end

local function write_page10(frame, kind)
    if not frame or frame.written then return end
    frame.written = true
    local ref = '"instead:seq:' .. frame.sequence .. '"'
    for _, walk in ipairs(frame.walks) do
        if walk.confirmed then
            local info = walk.info
            assert(append_line(page10_path, '{"event":"edge_followed","input_ref":' .. ref
                .. ',"edge_id":"' .. info.edge .. '","source_page":"' .. walk.source
                .. '","target_page":"' .. room_id(walk.destination) .. '","trigger":"' .. info.trigger
                .. '","technical":' .. tostring(walk.technical) .. '}'))
        end
    end
    local actual_room = room_name(stead.here()) or ""
    assert(append_line(page10_path, '{"event":"snapshot_begin","input_ref":' .. ref
        .. ',"trace_seq":' .. (state.sequence + 1) .. ',"trace_kind":"' .. kind
        .. '","room_id":"' .. actual_room .. '"}'))
end

-- iface.fmt остаётся диагностическим источником для STANDARD.
install("fmt", function(original, active)
    return function(self, command, state_changed, moved, room_text, action_text, objects_text, player_text, ...)
        local log = active()
        local returns = pack(original(
            self, command, state_changed, moved,
            room_text, action_text, objects_text, player_text, ...
        ))
        if log and command ~= "inv" and command ~= "user_timer" then
            local page10_frame = state.page10_input
            write_page10(page10_frame, "fmt")
            record(tostring(command), "fmt", "", returns[1], room_text, action_text, objects_text, player_text,
                nil, page10_frame)
        end
        return unpack_values(returns, 1, returns.n)
    end
end)

install("cmd", function(original, active)
    return function(self, command, ...)
        local log = active()
        local arguments = pack(...)
        local command_name = tostring(command)
        local frame, returns
        local page10_frame
        if log and page10_path and command_name == "click true,1,960,540"
            and room_id(stead.here()) == page10 then
            page10_frame = { walks = {}, sequence = state.sequence + 1 }
            returns = pack(scoped("page10_input", page10_frame, original, self, command, ...))
        elseif log and entry_path then
            if command_name:match("^act%s+0*2$") and stead.here() == page16_choices then
                frame = { entries = 0 }
            end
            returns = pack(scoped("choice_command", frame, original, self, command, ...))
        else
            returns = pack(original(self, command, ...))
        end
        if log and command_name ~= "user_timer" then
            local result = returns[1]
            local kind = command_name == "inv" and "inventory"
                or command_name == "way" and "event"
                or type(result) == "string" and "scene"
                or "event"
            local argument_text = {}
            for index = 1, arguments.n do argument_text[index] = tostring(arguments[index]) end
            write_page10(page10_frame, kind)
            record(command_name, kind, table.concat(argument_text, ","), result, nil, nil, nil, nil, frame, page10_frame)
        end
        local current = rawget(_G, "__nlb_trace_state")
        if log and current and current.report_readiness then current.report_readiness() end
        return unpack_values(returns, 1, returns.n)
    end
end)
