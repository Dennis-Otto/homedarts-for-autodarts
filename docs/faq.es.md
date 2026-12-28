---
description: "Respuestas sobre HomeDarts for Autodarts: cuenta, dispositivos, juego en línea, privacidad, varias dianas, pantallas, idiomas, actualizaciones y migración."
---

# Preguntas frecuentes

[← Documentación](README.md) · [English](faq.md)

Respuestas cortas, cada una con la página que tiene los detalles; esas páginas están casi siempre en inglés. ¿Falta tu pregunta? Hazla en [GitHub Discussions](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions).

**Ir a:** [Antes de empezar](#antes-de-empezar) · [Jugar](#jugar) · [Pantallas e idiomas](#pantallas-e-idiomas) · [Privacidad](#privacidad) · [Actualizaciones y migración](#actualizaciones-y-migración)

## Antes de empezar

### ¿Necesito una cuenta de Autodarts o una suscripción?

Para HomeDarts en sí, no. La integración habla con el Board Manager en el PC de tu diana a través de tu propia red, en el puerto TCP 3180. No necesita usuario de Autodarts, contraseña ni clave de API, ni una suscripción como Autodarts Plus, y nunca cambia el registro de tu diana en Autodarts.

El software de una diana Autodarts sí necesita una cuenta de Autodarts: [Autodarts 2](https://autodarts.diy/getting-started/installation/) y [Autodarts Desktop](https://autodarts.diy/Autodarts-Desktop/Setup/) te piden iniciar sesión cuando configuras la diana, y en el Board Manager 1 introduces un [ID de diana y una clave de API](https://autodarts.diy/getting-started/first-startup/) de tu cuenta. Una diana sin Autodarts no necesita nada de Autodarts. [Requisitos](installation.es.md#requisitos)

### ¿Funciona sin internet?

HomeDarts sí: los dardos llegan por tu propia red, y las partidas, las estadísticas y el marcador funcionan en Home Assistant. Que la diana en sí arranque sin internet depende del software de Autodarts en el PC de la diana y, [según Autodarts](https://autodarts.diy/FAQ/), necesita conexión a internet. Un jugador comprobó que Autodarts Desktop 2.0.2 en Linux no inicia la detección, después de cada arranque, hasta que ha contactado con el servidor de Autodarts; a partir de ahí, la diana responde en la red local ([From Autodarts 1.x to 2.x](troubleshooting.md#from-autodarts-1x-to-2x), en inglés). Una diana [sin Autodarts](without-autodarts.md) no necesita internet para jugar.

### ¿Qué necesito?

Home Assistant 2026.8 o posterior, y una diana: una diana Autodarts en tu red, una con Bluetooth o cualquier otra cuyos dardos introduzcas en un teclado numérico. La integración se instala desde el Marketplace de Home Assistant, o desde [HACS](https://hacs.xyz) hasta Home Assistant 2026.10. ¿Nuevo en Home Assistant? [De cero al marcador](getting-started.es.md) te lleva de cero a la primera partida en el marcador.

### ¿Funciona con Autodarts Desktop, Autodarts X o Lens?

La integración necesita un Board Manager al que Home Assistant llegue en tu red. Board Manager 2 está probado hasta la versión 2.1.0 y funciona con la 3.0.1 y la 3.0.2 en las dianas de jugadores, el Board Manager 1 clásico también funciona, y los jugadores informan de que Autodarts Desktop funciona: la versión 2.0.2 en Linux y la 2.1.1 en Windows. Autodarts X también funciona, según un jugador: por wifi, con Autodarts 3.0.2 sin pantalla en una máquina virtual. Un [informe de compatibilidad](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new?template=board_compatibility.yml) nos cuenta cómo va con el tuyo, funcione o no. [Dispositivos compatibles](index.es.md#dispositivos-compatibles)

Lens cuenta los puntos con la cámara de un teléfono o una tableta dentro de la aplicación de Autodarts, sin Board Manager en tu red, así que la integración no puede leer sus dardos. Introdúcelos en el teclado numérico. Tampoco habrá un enlace a través de la nube de Autodarts: Autodarts no da ID de cliente a integraciones de terceros ([decisión 0025](decisions/0025-no-cloud-link.md)). [Play without Autodarts](without-autodarts.md)

### ¿Funciona con una Granboard u otra diana con Bluetooth?

Sí, con cinco marcas: la Unicorn Smartboard, cuyos sectores se comprobaron todos en una diana real, y *(experimental)* la Granboard, la DARTSLIVE Home y las dianas de las aplicaciones Smartness y SDBplay. Home Assistant recibe sus dardos por su propio Bluetooth, o por un proxy Bluetooth de ESPHome cerca de la diana, así que no hace falta que funcione ningún teléfono ni la aplicación del fabricante. Los dardos de cualquier otra diana se introducen en el teclado numérico. [Dartboards over Bluetooth](bluetooth.md)

### ¿Cuesta algo?

No. La integración es gratis y de código abierto con la [licencia AGPL-3.0-or-later](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/LICENSE), sin nada que pagar y sin versión de pago. [Patrocinar](https://github.com/sponsors/Dennis-Otto) ayuda al proyecto y es totalmente opcional.

### ¿Es una integración oficial de Autodarts?

No. HomeDarts for Autodarts es un proyecto no oficial de la comunidad, sin relación con Autodarts, mantenido por [@Dennis-Otto](https://github.com/Dennis-Otto). Usa la interfaz local del Board Manager, que el equipo de Autodarts mantiene abierta. Se llamó Autodarts hasta la versión 1.18, cuando Autodarts pidió un nombre propio. [From Autodarts to HomeDarts](new-name.md) · [Credits and license](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/README.md#credits-and-license)

## Jugar

### No tengo una diana Autodarts. ¿Puedo usarla?

Sí. Configura una diana sin Autodarts e introduce cada dardo en el teclado numérico del marcador, o por voz; una [diana con Bluetooth](bluetooth.md) los envía ella misma. Todos los juegos, el entrenamiento y las estadísticas funcionan. Si tu diana recibe Autodarts más tarde, conserva las partidas, los jugadores y las estadísticas. [Play without Autodarts](without-autodarts.md)

### Mi diana Autodarts aún no tiene cámaras. ¿Puedo anotar a mano?

Sí, en la propia diana: no hace falta una segunda diana. Activa *Entrada manual de la partida* en la vista *Ajustes de juego* del panel automático, y *Teclado para dardos introducidos a mano* en el editor del panel, con el lápiz de arriba a la derecha, en un móvil desde el menú (⋮) → **Editar panel**, sección *Vista del marcador*. La vista *Marcador* muestra entonces el teclado numérico, y la detección no tiene que estar en marcha. Sus dardos cuentan para las partidas, el entrenamiento y las estadísticas de la diana, que se quedan con ella cuando lleguen las cámaras; entonces desactiva *Entrada manual de la partida* y las cámaras toman el relevo. *Diana sin Autodarts* es solo para una diana que no tiene nada de Autodarts, y lleva sus propias estadísticas. [Correct and enter darts](scoreboard.md#correct-and-enter-darts)

### ¿Puedo jugar partidos en línea?

Sí, en play.autodarts.io como antes. La integración ve entonces los dardos de tu propia diana: `dart_detected`, `visit_thrown` y la retirada de dardos llegan como siempre. Los busts, los legs y los partidos ganados ocurren en el navegador; el puente en línea opcional los lleva a Home Assistant con la extensión de navegador Tools for Autodarts *(experimental)*. [Online matches](online-matches.md)

### También juego en la aplicación de Autodarts. ¿Cuentan aquí esos dardos?

Como quieras. Al principio, cada dardo en tu diana cuenta para tu entrenamiento, los dardos del día, la racha y los récords personales, juegues en la aplicación que juegues. Para que cuenten solo los dardos de tus partidas en HomeDarts, abre la vista **Entrenamiento** del panel automático y pon *Qué cuenta*, en *Configuración del entrenamiento*, en *Solo las partidas de HomeDarts*. Tus luces y automatizaciones siguen reaccionando a cada dardo. Entonces alguien empieza cada partida en HomeDarts, ya que ningún dardo la empieza, y si juegas a solas el siguiente leg espera hasta que tocas **Continuar**. Una partida que dejas a medias recibe los dardos siguientes hasta que tocas **Terminar partida**. [What counts](entities.md#what-counts)

### ¿Varios jugadores con su propia cuenta de Autodarts en una sola pantalla?

Sí, en línea en play.autodarts.io: la extensión de Chrome [Player Switch for Autodarts](https://dennis-otto.github.io/player-switch-for-autodarts/), del autor de esta integración, mantiene lista la cuenta de cada uno, y un toque en una tarjeta cambia de jugador, sin iniciar sesión. No necesita Home Assistant, y la integración ve los dardos de tu diana, sea quien sea quien tenga la sesión iniciada. [Online matches](online-matches.md#several-accounts-at-one-display)

### La diana leyó mal un dardo. ¿Cómo lo corrijo?

Toca el dardo en el marcador y elige dónde se clavó, en las teclas o en una imagen de la diana. **Borrar dardo** quita ahí uno que no cuenta, por ejemplo el de alguien que tiró antes de su turno: quien está en la diana tira otro en su lugar. En las automatizaciones, `homedarts.correct_dart` y `homedarts.remove_dart` hacen lo mismo, y `homedarts.undo_visit` deshace la última tirada. [Correct and enter darts](scoreboard.md#correct-and-enter-darts)

### ¿Puedo usar varias dianas?

Sí. Cada diana es una entrada y un dispositivo propios, con sus propias entidades, partidas y estadísticas, y el panel automático da a cada diana sus vistas, como `/scoreboard-1` y `/scoreboard-2`. Las acciones de la integración necesitan entonces el `config_entry_id` de la diana. [Several boards](without-autodarts.md#several-boards)

En una noche de club también se puede jugar [un torneo en varias dianas a la vez](games.md#a-tournament-on-several-boards), cada diana con un partido propio.

Un jugador que lanza en dos dianas tiene un perfil en cada una. [`homedarts.restore`](entities.md#restore-a-backup-homedartsrestore) con `mode: merge` añade la copia de seguridad de una diana a la otra, y los números del jugador se suman. [Backups](statistics.md#backups)

## Pantallas e idiomas

### ¿Puedo mostrar el marcador en un televisor o una tableta Fire?

Sí: en cualquier pantalla cuyo navegador abra tu Home Assistant y sea [lo bastante reciente](scoreboard.md#browsers) (Safari 16.4, Chrome 111, Firefox 121 o posterior), como una tableta en la pared, también una tableta Fire, un televisor con navegador, un PC pequeño o un teléfono viejo. No hay que instalar nada en ella. Dale a la pantalla un usuario propio de Home Assistant y abre la vista *Marcador* del panel automático, a pantalla completa o en un navegador de quiosco. Un televisor con Chromecast o un Google Nest Hub la muestra con Home Assistant Cast, sin navegador propio. [Set up the screen](scoreboard.md#set-up-the-screen) · [Home Assistant Cast](scoreboard.md#on-a-tv-with-home-assistant-cast)

### ¿Qué idiomas habla y qué voces tiene el locutor?

Español, inglés, alemán, neerlandés y francés, según el idioma de Home Assistant: la configuración, las entidades, las tarjetas y el locutor. El locutor del marcador habla con una voz del navegador de la pantalla para ese idioma, o con los sonidos grabados de un paquete de voz, como uno de darts-caller o uno que grabes con Piper. Los blueprints del locutor de dardos y del locutor de entrenamiento hablan en el idioma de Home Assistant, a través de la conversión de texto a voz y los altavoces de tu Home Assistant. [Idiomas](index.es.md#idiomas) · [Which caller?](automations.md#which-caller)

## Privacidad

### ¿Qué sale de mi red?

Nada, en el modo local. Solo lo que tú eliges habla con internet: la búsqueda de dianas pregunta una vez al servicio público de descubrimiento de Autodarts, [una voz de otra persona](scoreboard.md#voices-from-others) viene de GitHub, y el puente en línea solo recibe las llamadas de Tools for Autodarts. Los secretos de la diana nunca se guardan, y los diagnósticos ocultan los ID de las dianas, las direcciones y los nombres de los jugadores. Algunos navegadores pronuncian los cantos del marcador con voces en línea; una voz sin conexión del dispositivo los mantiene en casa. [Privacy](how-it-works.md#privacy) · [Security design](security.md)

### El indicador Nube de la diana sigue en verde aunque cerré sesión en Autodarts

El indicador *Nube de la diana* de la tarjeta de estado de la diana es la propia conexión de la diana con Autodarts, tal como la comunica el Board Manager: no dice si has iniciado sesión, y HomeDarts no la usa. El software de Autodarts del PC de la diana decide si esta mantiene esa conexión después de cerrar sesión. [Connections](cards.md#connections) · [¿Qué sale de mi red?](#qué-sale-de-mi-red)

### ¿Dónde se guardan mis estadísticas?

En el almacenamiento propio de Home Assistant, nunca en la nube: las sesiones de entrenamiento, la partida en curso, los récords personales, los perfiles de los jugadores con sus partidos y el calendario de entrenamiento con un año de sesiones y partidos. Borrar la diana las borra, después de una [copia de seguridad](statistics.md#backups), y [`homedarts.export`](entities.md#export-training-data-homedartsexport) las exporta para una hoja de cálculo. [Stored data](how-it-works.md#stored-data)

### Borré mi diana. ¿Se han perdido mis estadísticas?

No. Antes de borrar una diana, HomeDarts escribe una copia de seguridad de todo lo que guardó en `homedarts/backups` de la carpeta multimedia. Añade la diana otra vez, y la reparación *Hay una copia de seguridad de …* lo recupera todo. Una diana sin Autodarts recibe un nuevo ID de diana al añadirla otra vez, así que se le ofrece la copia más reciente de una diana sin Autodarts eliminada, con el nombre de esa diana. [`homedarts.restore`](entities.md#restore-a-backup-homedartsrestore) restaura cualquier copia. [Backups](statistics.md#backups)

## Actualizaciones y migración

### ¿Cómo actualizo el Board Manager?

En el PC de la diana, como lo describe Autodarts. Home Assistant te avisa cuando toca una actualización: con Board Manager 2, la entidad de actualización *Software* muestra la versión instalada y la más reciente, y una diana con Board Manager 1 recibe un aviso de reparación para pasar a Board Manager 2. La integración se actualiza por el Marketplace. [Update to Board Manager 2](installation.md#update-from-board-manager-1-to-board-manager-2) · [Health and connections](entities.md#health-and-connections)

### La integración se llamaba Autodarts. ¿Qué cambia para mí?

Desde la versión 2.0 se llama HomeDarts for Autodarts, con el dominio `homedarts`. Después de la actualización, añade **HomeDarts for Autodarts** y elige **Transferir las dianas de la integración Autodarts**: tus dianas conservan sus entidades, historial, estadísticas y paneles. Las automatizaciones y los scripts que llaman a las acciones antiguas, como `autodarts.start_game`, necesitan los nombres nuevos, como `homedarts.start_game`; una reparación los enumera. [From Autodarts to HomeDarts](new-name.md)

### Uso el HACSAutodarts original. ¿Cómo paso a HomeDarts?

Instala HomeDarts a su lado: el original tiene el dominio `autodarts`, HomeDarts el dominio `homedarts`, así que los dos funcionan a la vez. Añade tu diana a HomeDarts, mueve tus automatizaciones, luego borra la entrada de HACSAutodarts y desinstálalo en el Marketplace. HomeDarts no transfiere esa entrada. [Switch from the original integration](installation.md#switch-from-the-original-integration)

### Uso otra herramienta para Autodarts. ¿Cómo paso a HomeDarts?

[Coming from another tool](coming-from.md) cubre Autodarts Local, las otras integraciones de Home Assistant, los puentes MQTT, darts-caller y darts-wled, y Tools for Autodarts: lo que ofrece cada uno, las entidades, los eventos y los blueprints que ocupan su lugar, y cómo pasar a HomeDarts mientras sigue instalado. HomeDarts tiene un dominio propio, así que no hace falta quitar ninguno antes.

### Algo no funciona. ¿Dónde consigo ayuda?

[Troubleshooting](troubleshooting.md) explica los mensajes, las reparaciones y los diagnósticos. Haz tus preguntas en [GitHub Discussions](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions) e informa de los errores en una [incidencia](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new/choose), con los diagnósticos de tu diana; [SUPPORT.md](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/SUPPORT.md) explica dónde preguntar qué.
