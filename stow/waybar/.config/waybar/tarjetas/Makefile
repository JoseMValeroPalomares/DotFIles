# make: compila el puente y escribe rutas.json, con las rutas de este equipo (CFFI no entiende $HOME).
# Tras actualizar Waybar solo hace falta repetirlo si cambia la ABI de CFFI.
all: puente.so rutas.json

puente.so: puente.c waybar_cffi_module.h
	$(CC) -O2 -Wall -Wextra -fPIC -shared -o $@ puente.c $$(pkg-config --cflags --libs gtk+-3.0)

rutas.json: Makefile
	printf '{"cffi/tarjetas": {"module_path": "%s/puente.so", "programa": "%s/tarjetas"}}\n' '$(CURDIR)' '$(CURDIR)' > $@

clean:
	rm -f puente.so rutas.json
.PHONY: all clean
