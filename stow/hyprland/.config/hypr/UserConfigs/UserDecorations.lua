-- Decoration Settings

-- Hyprland Wiki Links
-- Animation - https://wiki.hypr.land/Configuring/Advanced-and-Cool/Animations/
-- Decoration - https://wiki.hypr.land/Configuring/Basics/Variables/#decoration

-- Carga los colores generados por wallust
-- IMPORTANTE: wallust debe generar wallust-hyprland.lua (tabla Lua), no el .conf viejo.
-- Ver wallust-hyprland-template.txt para la plantilla necesaria.
local colors = require("wallust.wallust-hyprland")

hl.config({

    general = {
        border_size = 1,

        -- gaps_in = 2,
        -- gaps_out = 4,
        -- col = {
        --     active_border = colors.color12,
        --     inactive_border = colors.color10,
        -- },

        gaps_in = 3, -- Un pelin mas de espacio interior
        gaps_out = 4,
        col = {
            active_border = { colors = { colors.color13, colors.color15 }, angle = 45 },
            inactive_border = colors.color2,
        },
    },

    decoration = {
        rounding = 10,
        rounding_power = 2.6, -- esquina continua (squircle), como macOS; 2 = círculo

        active_opacity = 1.0,
        inactive_opacity = 1.0,
        fullscreen_opacity = 1.0,

        dim_inactive = true,
        dim_strength = 0.03,
        dim_special = 0.5,

        shadow = {
            enabled = true, -- solo flotantes: regla tiled-no-shadow en UserConfigs/WindowRules.lua
            range = 22,
            render_power = 3,

            color = 0x8c000000,
            color_inactive = 0x59000000,
        },

        -- Cristal esmerilado solo en los paneles (rofi, swaync, wlogout, overview): las ventanas llevan no_blur en
        -- UserConfigs/WindowRules.lua, así el fondo animado se sigue viendo nítido tras el terminal.
        blur = {
            enabled = true,
            size = 8,
            passes = 1, -- una pasada basta: ~1 punto de GPU, y solo con un panel abierto
            new_optimizations = true,
            xray = false, -- desenfoca lo que hay justo debajo, no solo el fondo de pantalla
            ignore_opacity = true,
            special = false,
            popups = false,
        },
    },

    group = {
        col = {
            border_active = colors.color15,
        },

        groupbar = {
            col = {
                active = colors.color0,
            },
        },
    },

})
