CFLAGS ?= -O2 -Wall -Wextra
tipos.so: tipos.c
	$(CC) $(CFLAGS) -shared -fPIC $$(pkg-config --cflags gtk4) $< -o $@.tmp $$(pkg-config --libs gtk4) -lm
	mv -f $@.tmp $@
clean:
	rm -f tipos.so
