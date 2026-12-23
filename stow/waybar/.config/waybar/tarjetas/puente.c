/* Puente entre Waybar y las tarjetas (tarjetas.py).
 *
 * Es un módulo CFFI invisible: busca en la barra los módulos con tarjeta y avisa por un socket local cuando el ratón
 * entra, sale, pulsa o gira la rueda. Los clics de siempre siguen funcionando: aquí solo se mira, nunca se consume nada.
 * Mientras el programa responde se calla el tooltip nativo; si no está, vuelve a salir.
 *
 * Mensajes (campos separados por tabulador):
 *   entra  módulo  monitor_x  monitor_y  x  ancho      (x, dentro del monitor)
 *   sale   módulo
 *   pulsa  módulo  botón
 *   rueda  módulo
 */
#include <errno.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

#include "waybar_cffi_module.h"

const size_t wbcffi_version = 2;

typedef struct {
  GtkWidget *raiz;
  gchar *modulos;  /* la lista del config, tal cual: ["cpu", "memory"…] */
  guint espera;
  int intentos;
} Puente;

static int canal = -1;
static gboolean vivo = FALSE;  /* ¿llegó el último mensaje? */

static void enviar(const char *texto) {
  struct sockaddr_un a = {.sun_family = AF_UNIX};
  if (canal < 0) canal = socket(AF_UNIX, SOCK_DGRAM | SOCK_NONBLOCK | SOCK_CLOEXEC, 0);
  if (canal < 0) return;
  g_snprintf(a.sun_path, sizeof a.sun_path, "%s/waybar-tarjetas.sock", g_get_user_runtime_dir());
  ssize_t n = sendto(canal, texto, strlen(texto), MSG_NOSIGNAL, (struct sockaddr *)&a, sizeof a);
  vivo = n >= 0 || errno == EAGAIN;  /* cola llena: está, pero ocupado */
}

static gboolean al_entrar(GtkWidget *caja, GdkEventCrossing *ev, gpointer nombre) {
  if (ev->detail == GDK_NOTIFY_INFERIOR) return FALSE;
  GtkWidget *barra = gtk_widget_get_toplevel(caja);
  GdkWindow *ventana = gtk_widget_get_window(barra);
  int x = 0, y = 0;
  if (!ventana || !gtk_widget_translate_coordinates(caja, barra, 0, 0, &x, &y)) return FALSE;
  GdkMonitor *monitor = gdk_display_get_monitor_at_window(gtk_widget_get_display(caja), ventana);
  if (!monitor) return FALSE;
  GdkRectangle g;
  gdk_monitor_get_geometry(monitor, &g);
  x += (g.width - gtk_widget_get_allocated_width(barra)) / 2;  /* los márgenes de la barra */
  gchar *m = g_strdup_printf("entra\t%s\t%d\t%d\t%d\t%d", (char *)nombre, g.x, g.y, x, gtk_widget_get_allocated_width(caja));
  enviar(m);
  g_free(m);
  return FALSE;
}

static gboolean al_salir(GtkWidget *caja, GdkEventCrossing *ev, gpointer nombre) {
  (void)caja;
  if (ev->detail == GDK_NOTIFY_INFERIOR) return FALSE;
  gchar *m = g_strdup_printf("sale\t%s", (char *)nombre);
  enviar(m);
  g_free(m);
  return FALSE;
}

/* Clics y rueda se miran en el evento genérico («event»), que llega antes de que Waybar lo dé por atendido. */
static gboolean al_evento(GtkWidget *caja, GdkEvent *ev, gpointer nombre) {
  (void)caja;
  gchar *m = NULL;
  if (ev->type == GDK_BUTTON_PRESS)
    m = g_strdup_printf("pulsa\t%s\t%u", (char *)nombre, ev->button.button);
  else if (ev->type == GDK_SCROLL)
    m = g_strdup_printf("rueda\t%s", (char *)nombre);
  if (m) enviar(m);
  g_free(m);
  return FALSE;
}

static gboolean al_pedir_tooltip(GtkWidget *w, gint x, gint y, gboolean teclado, GtkTooltip *t, gpointer nada) {
  (void)x, (void)y, (void)teclado, (void)t, (void)nada;
  if (vivo) g_signal_stop_emission_by_name(w, "query-tooltip");
  return FALSE;
}

static void soltar(gpointer nombre, GClosure *c) {
  (void)c;
  g_free(nombre);
}

static gboolean interesa(const Puente *p, const char *nombre) {
  gchar *entre_comillas = g_strdup_printf("\"%s\"", nombre);
  gboolean si = strstr(p->modulos, entre_comillas) != NULL;
  g_free(entre_comillas);
  return si;
}

static void recorrer(GtkWidget *w, gpointer datos) {
  Puente *p = datos;
  const char *nombre = gtk_widget_get_name(w);
  /* La etiqueta cuelga de la caja de eventos directamente o, en los custom de Waybar 0.16, de una caja intermedia. */
  GtkWidget *caja = gtk_widget_get_ancestor(w, GTK_TYPE_EVENT_BOX);
  if (nombre && caja && interesa(p, nombre) && !g_object_get_data(G_OBJECT(caja), "tarjeta")) {
    g_object_set_data(G_OBJECT(caja), "tarjeta", GINT_TO_POINTER(1));
    gtk_widget_add_events(caja, GDK_ENTER_NOTIFY_MASK | GDK_LEAVE_NOTIFY_MASK);
    g_signal_connect_data(caja, "enter-notify-event", G_CALLBACK(al_entrar), g_strdup(nombre), soltar, 0);
    g_signal_connect_data(caja, "leave-notify-event", G_CALLBACK(al_salir), g_strdup(nombre), soltar, 0);
    g_signal_connect_data(caja, "event", G_CALLBACK(al_evento), g_strdup(nombre), soltar, 0);
    g_signal_connect(caja, "query-tooltip", G_CALLBACK(al_pedir_tooltip), NULL);
    g_signal_connect(w, "query-tooltip", G_CALLBACK(al_pedir_tooltip), NULL);
    return;
  }
  if (GTK_IS_CONTAINER(w)) gtk_container_forall(GTK_CONTAINER(w), recorrer, p);
}

static gboolean enganchar(gpointer datos) {
  Puente *p = datos;
  GtkWidget *barra = gtk_widget_get_toplevel(p->raiz);
  if (!GTK_IS_WINDOW(barra) && ++p->intentos < 50) return G_SOURCE_CONTINUE;
  if (GTK_IS_WINDOW(barra)) recorrer(barra, p);
  p->espera = 0;
  return G_SOURCE_REMOVE;
}

/* Arranca el programa; si ya hay uno, el nuevo se cierra solo (tiene un cerrojo). */
static void lanzar(const char *json) {
  gchar *ruta = g_strdup(json);
  g_strdelimit(ruta, "\"\n", ' ');
  g_strstrip(ruta);
  gchar *argv[] = {ruta, NULL};
  GError *e = NULL;
  if (!g_spawn_async(NULL, argv, NULL, G_SPAWN_STDOUT_TO_DEV_NULL, NULL, NULL, NULL, &e)) {
    g_warning("tarjetas: %s", e->message);
    g_error_free(e);
  }
  g_free(ruta);
}

void *wbcffi_init(const wbcffi_init_info *info, const wbcffi_config_entry *entradas, size_t n) {
  Puente *p = g_new0(Puente, 1);
  p->raiz = GTK_WIDGET(info->get_root_widget(info->obj));
  gtk_widget_set_no_show_all(p->raiz, TRUE);  /* no ocupa sitio en la barra */
  gtk_widget_hide(p->raiz);
  for (size_t i = 0; i < n; i++) {
    if (!strcmp(entradas[i].key, "modulos")) p->modulos = g_strdup(entradas[i].value);
    if (!strcmp(entradas[i].key, "programa")) lanzar(entradas[i].value);
  }
  if (!p->modulos) p->modulos = g_strdup("");
  p->espera = g_timeout_add(200, enganchar, p);
  return p;
}

void wbcffi_deinit(void *instancia) {
  Puente *p = instancia;
  if (p->espera) g_source_remove(p->espera);
  g_free(p->modulos);
  g_free(p);
}

void wbcffi_update(void *instancia) { (void)instancia; }
void wbcffi_refresh(void *instancia, int senal) { (void)instancia, (void)senal; }
void wbcffi_doaction(void *instancia, const char *accion) { (void)instancia, (void)accion; }
