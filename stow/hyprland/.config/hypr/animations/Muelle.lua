---@module 'hl'

-- -----------------------------------------------------
-- Muelle: la base macOS con física de muelle en lo que se mueve
-- -----------------------------------------------------
-- Amortiguación crítica (damping = 2 * raíz(stiffness)): llega rápido y sin rebote. Al interrumpir un
-- movimiento (cambiar de escritorio dos veces seguidas) conserva la velocidad en vez de arrancar de cero.
-- Volver a la anterior: SUPER+SHIFT+A → macOS.

dofile(require("configs.Paths").animations .. "/macOS.lua")

hl.curve("muelleVentana", { type = "spring", mass = 1, stiffness = 480, damping = 43.8 })
hl.curve("muelleEspacio", { type = "spring", mass = 1, stiffness = 300, damping = 34.6 })

hl.animation({ leaf = "windowsIn", enabled = true, speed = 3, spring = "muelleVentana", style = "popin 92%" })
hl.animation({ leaf = "windowsMove", enabled = true, speed = 3.5, spring = "muelleVentana", style = "slide" })
hl.animation({ leaf = "layersIn", enabled = true, speed = 2.5, spring = "muelleVentana", style = "popin 95%" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 4, spring = "muelleEspacio", style = "slide" })
hl.animation({ leaf = "specialWorkspaceIn", enabled = true, speed = 3, spring = "muelleVentana", style = "slidefadevert -8%" })
