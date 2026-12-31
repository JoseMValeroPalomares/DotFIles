/* tipos.so: le dice al CSS de swaync de qué tipo es cada aviso.
 *
 * swaync solo pone las clases low, normal y critical. Esta biblioteca se carga con LD_PRELOAD (drop-in de
 * swaync.service), mira la aplicación, el icono, la clave… de cada aviso y añade a .notification las clases
 * que diga tipos.conf (p. ej. «musica» o «sistema aviso»). Además:
 *   - .caratula y --caratula: la carátula de la canción, difuminada, para usarla de fondo
 *   - en los avisos «nivel» (volumen, brillo) el texto («65 %») se alinea a la derecha
 *   - la hora relativa y el botón de copiar códigos salen en español
 * Si algo no cuadra (otra versión de swaync, falta tipos.conf) no hace nada y queda el estilo común.
 *
 * Compilar: make -C ~/.config/swaync/tipos
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <gtk/gtk.h>
#include <math.h>
#include <stdlib.h>
#include <sys/stat.h>

#define LADO 6     /* la carátula se reduce a LADO×LADO colores… */
#define FONDO 48   /* …y se vuelve a ampliar a FONDO×FONDO, ya difuminada */
#define LUZ_MAX 0.10 /* luminancia máxima (WCAG) de ese fondo: el texto blanco pasa AA con cualquier carátula */

typedef struct {
    char **clases;
    char **filtros; /* campo, patrones, campo, patrones…, NULL */
} Regla;

static GPtrArray *reglas;
static struct timespec leido;

/* Que no lo hereden los programas que lanza swaync (wlogout, el bloqueo…) */
__attribute__((constructor)) static void al_cargar(void) { unsetenv("LD_PRELOAD"); }

static void regla_libre(gpointer p) {
    Regla *r = p;
    g_strfreev(r->clases);
    g_strfreev(r->filtros);
    g_free(r);
}

/* «clases : campo=patrón,patrón campo=patrón»; # comenta. Se relee si cambia el archivo. */
static void leer_reglas(void) {
    g_autofree char *ruta = g_build_filename(g_get_user_config_dir(), "swaync/tipos/tipos.conf", NULL);
    struct stat st;
    if (stat(ruta, &st) != 0) return;
    if (reglas && st.st_mtim.tv_sec == leido.tv_sec && st.st_mtim.tv_nsec == leido.tv_nsec) return;
    g_autofree char *texto = NULL;
    if (!g_file_get_contents(ruta, &texto, NULL, NULL)) return;
    leido = st.st_mtim;
    g_clear_pointer(&reglas, g_ptr_array_unref);
    reglas = g_ptr_array_new_with_free_func(regla_libre);

    g_auto(GStrv) lineas = g_strsplit(texto, "\n", -1);
    for (char **l = lineas; *l; l++) {
        g_autofree char *min = g_utf8_strdown(g_strstrip(*l), -1);
        char *dos = strchr(min, ':');
        if (!dos || min[0] == '#') continue;
        *dos = '\0';
        GStrvBuilder *cl = g_strv_builder_new(), *fi = g_strv_builder_new();
        g_auto(GStrv) c = g_strsplit_set(min, " \t", -1);
        for (char **i = c; *i; i++)
            if (**i) g_strv_builder_add(cl, *i);
        g_auto(GStrv) f = g_strsplit_set(dos + 1, " \t", -1);
        for (char **i = f; *i; i++) {
            char *igual = strchr(*i, '=');
            if (!igual) continue;
            *igual = '\0';
            g_strv_builder_add(fi, *i);
            g_strv_builder_add(fi, igual + 1);
        }
        Regla *r = g_new0(Regla, 1);
        r->clases = g_strv_builder_end(cl);
        r->filtros = g_strv_builder_end(fi);
        g_strv_builder_unref(cl);
        g_strv_builder_unref(fi);
        if (r->filtros[0]) g_ptr_array_add(reglas, r);
        else regla_libre(r); /* sin filtros valdría para todo: seguramente es un error */
    }
}

/* Propiedad de texto en minúsculas, o "" */
static char *dato(GObject *o, const char *nombre) {
    GParamSpec *p = g_object_class_find_property(G_OBJECT_GET_CLASS(o), nombre);
    g_autofree char *v = NULL;
    if (p && p->value_type == G_TYPE_STRING) g_object_get(o, nombre, &v, NULL);
    return g_utf8_strdown(v && g_utf8_validate(v, -1, NULL) ? v : "", -1);
}

/* Ruta de la imagen que se verá: image-path manda sobre el icono, como en swaync */
static char *imagen(GObject *param) {
    char *v = dato(param, "image-path");
    if (*v) return v;
    g_free(v);
    return dato(param, "app-icon");
}

static gboolean cumple(const Regla *r, GObject *param) {
    for (char **f = r->filtros; *f; f += 2) {
        g_autofree char *valor = NULL;
        if (!strcmp(f[0], "app")) valor = dato(param, "app-name");
        else if (!strcmp(f[0], "escritorio")) valor = dato(param, "desktop-entry");
        else if (!strcmp(f[0], "categoria")) valor = dato(param, "category");
        else if (!strcmp(f[0], "clave")) valor = dato(param, "synchronous");
        else if (!strcmp(f[0], "icono")) { /* nombre sin carpeta ni extensión */
            g_autofree char *ruta = imagen(param);
            valor = g_path_get_basename(*ruta ? ruta : "-");
            char *punto = strrchr(valor, '.');
            if (punto && (g_str_equal(punto, ".png") || g_str_equal(punto, ".svg"))) *punto = '\0';
        } else return FALSE;
        gboolean ok = FALSE;
        g_auto(GStrv) patrones = g_strsplit(f[1], ",", -1);
        for (char **p = patrones; *p && !ok; p++) ok = **p && g_pattern_match_simple(*p, valor);
        if (!ok) return FALSE;
    }
    return TRUE;
}

static GtkWidget *padre_con_clase(GtkWidget *w, const char *clase) {
    while (w && !gtk_widget_has_css_class(w, clase)) w = gtk_widget_get_parent(w);
    return w;
}

static GtkWidget *hijo_con_clase(GtkWidget *w, const char *clase) {
    if (gtk_widget_has_css_class(w, clase)) return w;
    for (GtkWidget *h = gtk_widget_get_first_child(w); h; h = gtk_widget_get_next_sibling(h)) {
        GtkWidget *r = hijo_con_clase(h, clase);
        if (r) return r;
    }
    return NULL;
}

/* El NotifyParams del aviso al que pertenece w (referencia nueva), o NULL */
static GObject *parametros(GtkWidget *w) {
    while (w && !g_str_equal(G_OBJECT_TYPE_NAME(w), "SwayNotificationCenterNotification")) w = gtk_widget_get_parent(w);
    if (!w) return NULL;
    GParamSpec *p = g_object_class_find_property(G_OBJECT_GET_CLASS(w), "param");
    if (!p || !g_type_is_a(p->value_type, G_TYPE_OBJECT)) return NULL;
    GObject *param = NULL;
    g_object_get(w, "param", &param, NULL);
    return param;
}

static void (*real_add)(GtkWidget *, const char *);
static void (*real_text)(GtkLabel *, const char *);
static GtkWidget *(*real_boton)(const char *);

static void clasificar(GtkWidget *tarjeta) {
    /* Un aviso puede sustituir a otro en la misma tarjeta: fuera las clases anteriores */
    char **antes = g_object_get_data(G_OBJECT(tarjeta), "tipos");
    for (char **c = antes; c && *c; c++) gtk_widget_remove_css_class(tarjeta, *c);
    gtk_widget_remove_css_class(tarjeta, "caratula");
    g_object_set_data(G_OBJECT(tarjeta), "tipos", NULL);

    g_autoptr(GObject) param = parametros(tarjeta);
    leer_reglas();
    if (!param || !reglas) return;
    for (guint i = 0; i < reglas->len; i++) {
        Regla *r = g_ptr_array_index(reglas, i);
        if (!cumple(r, param)) continue;
        for (char **c = r->clases; *c; c++) real_add(tarjeta, *c);
        g_object_set_data_full(G_OBJECT(tarjeta), "tipos", g_strdupv(r->clases), (GDestroyNotify)g_strfreev);
        return;
    }
}

/* Reduce la carátula ya cargada a unos pocos colores y la publica como --caratula */
static gboolean pintar_caratula(GtkImage *img) {
    if (gtk_image_get_storage_type(img) != GTK_IMAGE_PAINTABLE) return FALSE;
    GdkPaintable *p = gtk_image_get_paintable(img);
    if (!GDK_IS_TEXTURE(p)) return FALSE;
    int w = gdk_texture_get_width(GDK_TEXTURE(p)), h = gdk_texture_get_height(GDK_TEXTURE(p));
    if (w < LADO || h < LADO || w > 2048 || h > 2048) return FALSE;

    g_autofree guchar *px = g_malloc((gsize)w * h * 4);
    gdk_texture_download(GDK_TEXTURE(p), px, (gsize)w * 4); /* BGRA en little endian */
    static const double peso[3] = {0.0722, 0.7152, 0.2126};
    float c[LADO][LADO][3];
    for (int y = 0; y < LADO; y++)
        for (int x = 0; x < LADO; x++) {
            double s[3] = {0};
            int n = 0;
            for (int j = y * h / LADO; j < (y + 1) * h / LADO; j++)
                for (int i = x * w / LADO; i < (x + 1) * w / LADO; i++, n++)
                    for (int k = 0; k < 3; k++) s[k] += px[(j * w + i) * 4 + k];
            double luz = 0;
            for (int k = 0; k < 3; k++) luz += peso[k] * pow(s[k] / n / 255, 2.2);
            double f = luz > LUZ_MAX ? pow(LUZ_MAX / luz, 1 / 2.2) : 1;
            for (int k = 0; k < 3; k++) c[y][x][k] = s[k] / n * f;
        }

    guchar *out = g_malloc(FONDO * FONDO * 4);
    for (int y = 0; y < FONDO; y++)
        for (int x = 0; x < FONDO; x++) {
            float fx = (float)x * (LADO - 1) / (FONDO - 1), fy = (float)y * (LADO - 1) / (FONDO - 1);
            int x0 = MIN((int)fx, LADO - 2), y0 = MIN((int)fy, LADO - 2);
            fx -= x0, fy -= y0;
            fx = fx * fx * (3 - 2 * fx), fy = fy * fy * (3 - 2 * fy);
            for (int k = 0; k < 3; k++)
                out[(y * FONDO + x) * 4 + k] = (c[y0][x0][k] * (1 - fx) + c[y0][x0 + 1][k] * fx) * (1 - fy) +
                                               (c[y0 + 1][x0][k] * (1 - fx) + c[y0 + 1][x0 + 1][k] * fx) * fy;
            out[(y * FONDO + x) * 4 + 3] = 255;
        }
    g_autoptr(GBytes) bytes = g_bytes_new_take(out, FONDO * FONDO * 4);
    g_autoptr(GdkTexture) t = gdk_memory_texture_new(FONDO, FONDO, GDK_MEMORY_DEFAULT, bytes, FONDO * 4);
    g_autoptr(GBytes) png = gdk_texture_save_to_png_bytes(t);
    g_autofree char *b64 = g_base64_encode(g_bytes_get_data(png, NULL), g_bytes_get_size(png));
    g_autofree char *css = g_strdup_printf(".notification.caratula { --caratula: url(\"data:image/png;base64,%s\"); }", b64);

    static GtkCssProvider *prov; /* uno basta: los avisos de música se sustituyen entre sí */
    if (!prov) {
        prov = gtk_css_provider_new();
        gtk_style_context_add_provider_for_display(gdk_display_get_default(), GTK_STYLE_PROVIDER(prov),
                                                   GTK_STYLE_PROVIDER_PRIORITY_USER + 1);
    }
    gtk_css_provider_load_from_string(prov, css);
    return TRUE;
}

/* swaync pone la urgencia al final de montar el aviso: aquí la imagen ya está cargada */
static void rematar(GtkWidget *tarjeta) {
    GtkWidget *cuerpo = hijo_con_clase(tarjeta, "body");
    if (GTK_IS_LABEL(cuerpo)) gtk_label_set_xalign(GTK_LABEL(cuerpo), gtk_widget_has_css_class(tarjeta, "nivel") ? 1 : 0);

    if (!gtk_widget_has_css_class(tarjeta, "musica")) return;
    g_autoptr(GObject) param = parametros(tarjeta);
    if (!param) return;
    g_autofree char *ruta = imagen(param);
    if (strstr(ruta, "/swaync/icons/")) return; /* el icono de música, no una carátula */
    GtkWidget *img = hijo_con_clase(tarjeta, "image");
    if (GTK_IS_IMAGE(img) && pintar_caratula(GTK_IMAGE(img))) real_add(tarjeta, "caratula");
}

/* "5 mins ago" → "hace 5 min". NULL si no es una hora relativa de swaync */
static char *hora(const char *t) {
    int n;
    char u[8];
    if (g_str_equal(t, "Now")) return g_strdup("ahora");
    if (!g_str_has_suffix(t, " ago") || sscanf(t, "%d %7s", &n, u) != 2) return NULL;
    if (g_str_has_prefix(u, "min")) return g_strdup_printf("hace %d min", n);
    if (g_str_has_prefix(u, "hour")) return g_strdup_printf("hace %d h", n);
    if (g_str_has_prefix(u, "day")) return g_strdup_printf(n == 1 ? "ayer" : "hace %d días", n);
    return NULL;
}

/* ── Funciones de GTK que se interceptan ── */
void gtk_label_set_text(GtkLabel *label, const char *texto) {
    if (!real_text) real_text = dlsym(RTLD_NEXT, "gtk_label_set_text");
    if (!real_add) real_add = dlsym(RTLD_NEXT, "gtk_widget_add_css_class");
    GtkWidget *w = GTK_WIDGET(label);
    if (texto && gtk_widget_has_css_class(w, "time")) {
        g_autofree char *es = hora(texto);
        real_text(label, es ? es : texto);
        return;
    }
    /* El título es lo primero que rellena: hay que clasificar antes de que cargue la imagen,
     * porque la carga al tamaño que tenga el widget en ese momento */
    if (gtk_widget_has_css_class(w, "summary")) {
        GtkWidget *tarjeta = padre_con_clase(w, "notification");
        if (tarjeta) clasificar(tarjeta);
    }
    real_text(label, texto);
}

void gtk_widget_add_css_class(GtkWidget *w, const char *clase) {
    if (!real_add) real_add = dlsym(RTLD_NEXT, "gtk_widget_add_css_class");
    real_add(w, clase);
    if ((!strcmp(clase, "low") || !strcmp(clase, "normal") || !strcmp(clase, "critical")) &&
        gtk_widget_has_css_class(w, "notification"))
        rematar(w);
}

GtkWidget *gtk_button_new_with_label(const char *texto) {
    if (!real_boton) real_boton = dlsym(RTLD_NEXT, "gtk_button_new_with_label");
    if (!texto || !g_str_has_prefix(texto, "COPY \"")) return real_boton(texto);
    g_autofree char *es = g_strdup_printf("Copiar %s", texto + 6);
    if (g_str_has_suffix(es, "\"")) es[strlen(es) - 1] = '\0';
    return real_boton(es);
}
