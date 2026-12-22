---@module 'hl'

-- Ventanas flotantes que se colocan solas: tamaño y sitio automáticos, repartidas sin taparse.
-- Uso: local floats = require("configs.FloatLayout"); floats.toggle() | floats.toggle_all() | floats.tidy()
--
-- * Solo se tocan las ventanas puestas a flotar con estos atajos (llevan la etiqueta TAG, que sobrevive a
--   `hyprctl reload`). Diálogos, calculadora, Picture-in-Picture y la terminal desplegable quedan fuera.
-- * Al abrir, cerrar o mover de escritorio una ventana, las demás se reordenan.
-- * Si en el escritorio todo flota, las ventanas nuevas también entran flotando.
-- * Lo que se mueva a mano se respeta hasta el siguiente cambio; se reparte según la posición, así que
--   arrastrar una ventana al lado de otra y ordenar (tidy) las intercambia.

local M = {}

-- ── Ajustes ──────────────────────────────────────────────────
local GAP = 24 -- píxeles entre ventanas
-- Parte del monitor (ancho, alto) que ocupa el conjunto según cuántas ventanas flotan
local AREA = {
    [1] = { 0.70, 0.82 },
    [2] = { 0.92, 0.80 },
    [3] = { 0.94, 0.88 },
}
local AREA_MANY = { 0.95, 0.92 }
-- Una ventana sola: tamaño propio para algunas clases
local SOLO = {
    kitty = { 0.55, 0.65 },
    Alacritty = { 0.55, 0.65 },
    thunar = { 0.58, 0.68 },
}
local MAIN_COLUMN = 1.25 -- con 3 ventanas, la de la izquierda es más ancha (1 = iguales)

local TAG = "autofloat"

-- ── Utilidades ───────────────────────────────────────────────
local function selector(w) return "address:" .. w.address end

local function managed(w)
    if not w.floating or w.pinned or w.hidden then return false end
    for _, tag in pairs(w.tags or {}) do
        if tag == TAG then return true end
    end
    return false
end

-- Flotantes gestionadas y ventanas en mosaico de un escritorio
local function split(ws)
    local floats, tiled = {}, {}
    for _, w in ipairs(hl.get_workspace_windows(ws.name)) do
        if managed(w) then
            floats[#floats + 1] = w
        elseif w.mapped and not w.floating and not w.hidden then
            tiled[#tiled + 1] = w
        end
    end
    return floats, tiled
end

local function set_float(w, on)
    hl.dispatch(hl.dsp.window.tag({ tag = (on and "+" or "-") .. TAG, window = selector(w) }))
    hl.dispatch(hl.dsp.window.float({ action = on and "enable" or "disable", window = selector(w) }))
end

local function by_position(list)
    local pos = {}
    for _, w in ipairs(list) do
        pos[w.address] = { x = w.at.x + w.size.x / 2, y = w.at.y + w.size.y / 2 }
    end
    table.sort(list, function(a, b)
        local p, q = pos[a.address], pos[b.address]
        if math.abs(p.x - q.x) >= 1 then return p.x < q.x end
        if math.abs(p.y - q.y) >= 1 then return p.y < q.y end
        return a.address < b.address
    end)
end

-- Cuántas ventanas lleva cada columna: 3 → {1,2}, 4 → {2,2}, 5 → {1,2,2}, 7 → {2,2,3}...
local function columns(n)
    local cols = n <= 2 and n or math.ceil(math.sqrt(n))
    local out = {}
    for c = 1, cols do
        out[c] = n // cols + (c > cols - n % cols and 1 or 0)
    end
    return out
end

-- ── Colocación ───────────────────────────────────────────────
local known = {} -- [escritorio] = ventanas gestionadas en el último reparto
local pending = {} -- escritorios que esperan a que se salga de pantalla completa

local function signature(list)
    local ids = {}
    for i, w in ipairs(list) do ids[i] = w.address end
    table.sort(ids)
    return table.concat(ids, " ")
end

local function arrange(ws, list)
    local mon = ws.monitor
    local n = #list
    if n == 0 or not mon then return end
    if ws.has_fullscreen then
        pending[ws.name] = true
        return
    end
    pending[ws.name] = nil

    local w, h = mon.width / mon.scale, mon.height / mon.scale
    if mon.transform % 2 == 1 then w, h = h, w end
    local r = mon.reserved
    local x, y = mon.x + r.left, mon.y + r.top
    w, h = w - r.left - r.right, h - r.top - r.bottom

    local area = AREA[n] or AREA_MANY
    if n == 1 then area = SOLO[list[1].class] or area end
    local aw, ah = w * area[1], h * area[2]
    local ax, ay = x + (w - aw) / 2, y + (h - ah) / 2

    local cols = columns(n)
    local weights, total = {}, 0
    for c = 1, #cols do
        weights[c] = (n == 3 and c == 1) and MAIN_COLUMN or 1
        total = total + weights[c]
    end

    local i, cx = 1, ax
    for c, rows in ipairs(cols) do
        local cw = (aw - GAP * (#cols - 1)) * weights[c] / total
        local ch = (ah - GAP * (rows - 1)) / rows
        for row = 0, rows - 1 do
            local target = selector(list[i])
            hl.dispatch(hl.dsp.window.resize({ x = math.floor(cw), y = math.floor(ch), window = target }))
            hl.dispatch(hl.dsp.window.move({
                x = math.floor(cx), y = math.floor(ay + row * (ch + GAP)), window = target,
            }))
            i = i + 1
        end
        cx = cx + cw + GAP
    end
end

-- Reordena los escritorios cuyas flotantes han cambiado. `newest` va al último hueco.
local function sync(newest)
    local alive = {}
    for _, ws in ipairs(hl.get_workspaces()) do
        alive[ws.name] = true
        local list = split(ws)
        local sig = signature(list)
        if sig ~= (known[ws.name] or "") or (pending[ws.name] and not ws.has_fullscreen) then
            known[ws.name] = sig
            by_position(list)
            for i, w in ipairs(list) do
                if w.address == newest then
                    table.insert(list, table.remove(list, i))
                    break
                end
            end
            arrange(ws, list)
        end
    end
    for name in pairs(known) do
        if not alive[name] then known[name], pending[name] = nil, nil end
    end
end

-- Los eventos llegan antes de que el cambio termine: se espera un instante
local function sync_soon()
    hl.timer(function() sync() end, { timeout = 20, type = "oneshot" })
end

-- ── Atajos ───────────────────────────────────────────────────
-- Una ventana maximizada o a pantalla completa no se puede recolocar: al pulsar un atajo se quita antes
local MODES = { [1] = "maximized", [2] = "fullscreen", [3] = "fullscreen" }
local function leave_fullscreen(ws)
    for _, w in ipairs(hl.get_workspace_windows(ws.name)) do
        local mode = MODES[w.fullscreen]
        if mode then
            hl.dispatch(hl.dsp.window.fullscreen({ window = selector(w), action = "unset", mode = mode }))
        end
    end
end

-- Mosaico que había antes de flotar todo: [escritorio] = { [ventana] = {x,y,w,h} }. Se pierde con un reload.
local mosaic = {}

local function remember_mosaic(ws, tiled)
    local rects = {}
    for _, w in ipairs(tiled) do
        rects[w.address] = { x = w.at.x, y = w.at.y, w = w.size.x, h = w.size.y }
    end
    mosaic[ws.name] = rects
end

-- Busca un corte recto que separe los rectángulos en dos grupos (así reparte dwindle)
local function cut(items)
    for _, axis in ipairs({ { "x", "w", "r" }, { "y", "h", "d" } }) do
        local pos, len, dir = axis[1], axis[2], axis[3]
        for _, edge in ipairs(items) do
            local at, first, second = edge.r[pos], {}, {}
            for _, it in ipairs(items) do
                if it.r[pos] >= at then second[#second + 1] = it
                elseif it.r[pos] + it.r[len] <= at then first[#first + 1] = it
                else first = {} break end
            end
            if #first > 0 and #first + #second == #items then return first, second, dir end
        end
    end
end

local function tile_beside(w, neighbour, dir)
    hl.dispatch(hl.dsp.focus({ window = selector(neighbour) }))
    hl.dispatch(hl.dsp.layout("preselect " .. dir))
    set_float(w, false)
end

-- El primer grupo ya está representado en el mosaico por items[1]
local function rebuild(items)
    if #items < 2 then return end
    local first, second, dir = cut(items)
    if not first then
        for i = 2, #items do set_float(items[i].w, false) end
        return
    end
    -- items[1] tiene que ser la ventana ya puesta: está arriba a la izquierda, o sea en `first`
    tile_beside(second[1].w, first[1].w, dir)
    rebuild(first)
    rebuild(second)
end

local function restore_mosaic(ws, floats)
    local rects = mosaic[ws.name] or {}
    mosaic[ws.name] = nil
    local items, rest = {}, {}
    for _, w in ipairs(floats) do
        local r = rects[w.address]
        if r then items[#items + 1] = { w = w, r = r } else rest[#rest + 1] = w end
    end
    if ws.tiled_layout ~= "dwindle" then items, rest = {}, floats end

    local active = hl.get_active_window()
    table.sort(items, function(a, b)
        if a.r.x ~= b.r.x then return a.r.x < b.r.x end
        return a.r.y < b.r.y
    end)
    if items[1] then
        set_float(items[1].w, false)
        rebuild(items)
        for _, it in ipairs(items) do
            hl.dispatch(hl.dsp.window.resize({ x = it.r.w, y = it.r.h, window = selector(it.w) }))
        end
    end
    for _, w in ipairs(rest) do set_float(w, false) end
    if active then hl.dispatch(hl.dsp.focus({ window = selector(active) })) end
end

-- Flota la ventana activa ya colocada, o la devuelve al mosaico
function M.toggle()
    local w = hl.get_active_window()
    if not w or not w.workspace then return end
    leave_fullscreen(w.workspace)
    set_float(w, not w.floating)
    sync(w.address)
end

-- Si hay alguna ventana en mosaico, flotan todas; si no, vuelven todas al mosaico que había
function M.toggle_all()
    local ws = hl.get_active_special_workspace() or hl.get_active_workspace()
    if not ws then return end
    leave_fullscreen(ws)
    local floats, tiled = split(ws)
    if #tiled > 0 then
        by_position(tiled)
        if #floats == 0 then remember_mosaic(ws, tiled) end
        for _, w in ipairs(tiled) do set_float(w, true) end
    else
        by_position(floats)
        restore_mosaic(ws, floats)
    end
    sync()
end

-- Vuelve a ordenar las flotantes del escritorio actual
function M.tidy()
    local ws = hl.get_active_special_workspace() or hl.get_active_workspace()
    if not ws then return end
    leave_fullscreen(ws)
    known[ws.name] = nil
    sync()
end

-- ── Eventos ──────────────────────────────────────────────────
hl.on("window.open", function(w)
    if not w or w.floating or not w.workspace then return end
    local address = w.address
    hl.timer(function()
        local new = hl.get_window("address:" .. address)
        if not new or new.floating or not new.workspace then return end
        local floats, tiled = split(new.workspace)
        if #floats > 0 and #tiled == 1 and tiled[1].address == address then
            set_float(new, true)
            sync(address)
        end
    end, { timeout = 1, type = "oneshot" })
end)
hl.on("window.destroy", sync_soon)
hl.on("window.move_to_workspace", sync_soon)
hl.on("window.fullscreen", function()
    if next(pending) then sync_soon() end
end)

-- Tras un reload, lo que ya flotaba se queda como estaba
for _, ws in ipairs(hl.get_workspaces()) do known[ws.name] = signature((split(ws))) end

return M
