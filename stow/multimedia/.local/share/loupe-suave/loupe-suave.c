/* Loupe amplía con «vecino más próximo»: en cuanto se pasa del 100 % se ven los píxeles en bloques, y no tiene
 * ajuste para cambiarlo. Esto se carga con LD_PRELOAD solo en Loupe y le hace ampliar con filtro lineal (suave).
 * Al 100 % o menos no toca nada: ahí Loupe ya se ve nítido. No necesita las cabeceras de GTK.
 *
 *   gcc -shared -fPIC -O2 -Wall loupe-suave.c -o loupe-suave.so
 *
 * Para quitarlo: borrar loupe-suave.so y el LD_PRELOAD de org.gnome.Loupe.desktop y org.gnome.Loupe.service. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdlib.h>

enum { LINEAL = 0, VECINO = 1 }; /* GskScalingFilter */
typedef struct { float x, y, ancho, alto; } Rect; /* graphene_rect_t */
typedef void (*Pintar)(void *, void *, int, const Rect *);

extern int gdk_texture_get_width(void *textura);

/* Que los programas que abra Loupe (los decodificadores de imagen) no lo hereden */
__attribute__((constructor)) static void inicio(void) { unsetenv("LD_PRELOAD"); }

void gtk_snapshot_append_scaled_texture(void *snapshot, void *textura, int filtro, const Rect *r) {
    static Pintar original;
    if (!original) original = (Pintar)dlsym(RTLD_NEXT, "gtk_snapshot_append_scaled_texture");
    if (filtro == VECINO && r->ancho > gdk_texture_get_width(textura) * 1.005f) filtro = LINEAL;
    original(snapshot, textura, filtro, r);
}
