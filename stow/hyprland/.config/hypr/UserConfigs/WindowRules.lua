-- For window rules and layerrules
-- See https://wiki.hypr.land/Configuring/Basics/Window-Rules/ for more

-- This file is used to add or overwrite window rules
-- This file will not be modified during dotfiles updates


-- ── terminal desplegable (SUPER+SHIFT+Return) ────────────────
-- 65 % del monitor, centrada en horizontal y al 10 % desde arriba
hl.window_rule({
    name = "dropterm",
    match = { class = "^(kitty-dropterm)$" },
    float = true,
    suppress_event = "maximize", -- kitty pide abrirse maximizado y anularía size/move
    -- Sin animación propia: si estaba escondida en el otro monitor, cruzaba volando hasta este.
    -- La entrada/salida la sigue haciendo specialWorkspaceIn/Out (animations/macOS.lua).
    no_anim = true,
    size = "monitor_w*0.65 monitor_h*0.65",
    move = "monitor_w*0.175 monitor_h*0.1",
})

-- ── terminal normal (SUPER+Return) ───────────────────────────
-- kitty pide abrirse maximizada: tapaba las demás ventanas hasta abrir la siguiente.
-- Se ignora la petición y entra en mosaico; SUPER+CTRL+F sigue maximizando a mano.
hl.window_rule({
    name = "kitty-no-maximize",
    match = { class = "^(kitty)$" },
    suppress_event = "maximize",
})

-- ── kitty: el aspecto lo decide solo el foco ─────────────────
-- Sustituye a la vendor "tag terminal → 0.9 0.7" (aquí se carga después y gana).
-- Con foco 1.0, sin foco 0.9, pantalla completa 1.0: igual en mosaico, flotante o SUPER+F.
-- Se multiplica por background_opacity de kitty.conf (0.55). Sin dim: el foco ya se nota
-- por la opacidad y el borde.
hl.window_rule({
    name = "kitty-focus-look",
    match = { class = "^(kitty|kitty-dropterm)$" },
    opacity = "1.0 0.9 1.0",
    no_dim = true,
})

-- ── desenfoque: solo en paneles, nunca en ventanas ───────────
-- El blur global está activo (UserDecorations.lua) para rofi, swaync y el overview. Las ventanas se
-- quedan con su transparencia limpia de siempre y no cuestan GPU de más.
hl.window_rule({
    name = "windows-no-blur",
    match = { class = ".*" },
    no_blur = true,
})

-- ── swaync (notificaciones y centro de control) ──────────────
-- El cristal del panel lo pide su CSS (backdrop-filter, GTK >= 4.24): Hyprland 0.57 ignora esta regla en apps
-- GTK4 (hyprwm/Hyprland#16543). Se queda para cuando lo corrijan.
-- ignore_alpha evita desenfocar las zonas transparentes alrededor de las tarjetas.
for _, ns in ipairs({ "swaync-notification-window", "swaync-control-center" }) do
    hl.layer_rule({ match = { namespace = ns }, blur = true })
    hl.layer_rule({ match = { namespace = ns }, ignore_alpha = 0.3 })
    hl.layer_rule({ match = { namespace = ns }, animation = "slide right" })
end

-- ── wlogout (menú de energía, Super + L) ─────────────────────
-- Entra con un fundido y desenfoca lo de detrás; el CSS además lo oscurece.
hl.layer_rule({ match = { namespace = "logout_dialog" }, animation = "fade" })
hl.layer_rule({ match = { namespace = "logout_dialog" }, blur = true })

-- ── sombra: solo en ventanas flotantes ───────────────────────
-- Da relieve a diálogos, visor y terminal desplegable; en mosaico no se vería (3 px de hueco).
hl.window_rule({
    name = "tiled-no-shadow",
    match = { float = false },
    no_shadow = true,
})

-- ── Spotify · Lumbre ──
-- 0.999 conserva la composición del fondo incluso en pantalla completa.
-- El filtro de HyprWindowShade calcula el alfa de cada píxel.
local lumbre = os.getenv("HOME") .. "/.config/spicetify/lumbre/"
local shader = os.getenv("HOME") .. "/.local/state/spicetify/lumbre.glsl"
local spotify = { class = "^([Ss]potify)$" }
local shade = hl.version() == "0.57.2"
hl.window_rule({
    name = "spotify-cristal",
    match = spotify,
    opacity = shade and "0.999 0.999 0.999" or "0.92 0.90 0.92",
})
if shade then
    hl.on("hyprland.start", function() hl.exec_cmd(lumbre .. "load-shade.sh") end)
    hl.window_rule({name="spotify-fondo", match=spotify, tag="+shader:" .. shader})
    hl.window_rule({name="spotify-pantalla-completa", match=spotify, tag="+shader_fullscreen_stack:1"})
end
