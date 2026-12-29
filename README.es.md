<p align="center"><img src="images/logo.png" alt="Fooodie" width="420"></p>

<h1 align="center">Fooodie para Home Assistant</h1>

<p align="center">
  Planificad juntos las comidas de la familia: importar recetas, planificar la semana, que todos voten,<br>
  cocinar paso a paso y llenar la lista de la compra, todo dentro de Home Assistant.
</p>

<p align="center">
  <a href="https://www.bestpractices.dev/projects/17396"><img src="https://www.bestpractices.dev/projects/17396/badge" alt="OpenSSF Best Practices"></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/bannanenbaer/fooodie"><img src="https://api.scorecard.dev/projects/github.com/bannanenbaer/fooodie/badge" alt="OpenSSF Scorecard"></a>
  <a href="https://api.reuse.software/info/github.com/bannanenbaer/fooodie"><img src="https://api.reuse.software/badge/github.com/bannanenbaer/fooodie" alt="REUSE status"></a>
  <a href="https://codecov.io/gh/bannanenbaer/fooodie"><img src="https://codecov.io/gh/bannanenbaer/fooodie/graph/badge.svg" alt="Codecov"></a>
</p>

<p align="center">

[English](README.md) · [Deutsch](README.de.md) · **Español** · [Français](README.fr.md) · [Italiano](README.it.md) · [Nederlands](README.nl.md)

**[▶ Prueba la demo en vivo](https://bannanenbaer.github.io/fooodie/?lang=es)** – funciona en tu navegador con una familia inventada, no se guarda nada.

Las funciones de IA son opcionales – también totalmente en local con Ollama (las imágenes de IA, entonces con tu propio servidor de imágenes o desactivadas; [IA](#ia-opcional)).

</p>

<table align="center">
  <tr><th>Home Assistant OS / Supervised</th><th>Home Assistant Container / Core</th></tr>
  <tr><td align="center"><b>App</b> (recomendada)</td><td align="center"><b>Integración</b> mediante HACS</td></tr>
  <tr>
    <td align="center"><a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbannanenbaer%2Ffooodie"><img src="https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg" alt="Añadir el repositorio de la app Fooodie a Home Assistant"></a></td>
    <td align="center"><a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=bannanenbaer&amp;repository=fooodie-integration&amp;category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Abrir Fooodie en HACS"></a></td>
  </tr>
</table>

<p align="center">¿No sabes cuál elegir? Mira <a href="#app-o-integración">¿App o integración?</a></p>

**Idiomas:** inglés, alemán, español, francés, neerlandés e italiano están integrados. Para cualquier otro idioma, la IA que
conectes traduce toda la app al idioma configurado en Home Assistant (Ajustes → Idioma); después puedes corregir cada texto
en un editor integrado.

**Contenido:** [Funciones](#funciones) · [¿App o integración?](#app-o-integración) · [Instalación como app](#instalación-como-app) ·
[Instalación con HACS](#instalación-con-hacs-integración) · [Cambio desde Mealie](#cambio-desde-mealie) ·
[Opciones](#opciones-selección) · [Notas de seguridad](#notas-de-seguridad) · [Desarrollo](#desarrollo) · [Licencia](#licencia)

## Funciones
<p align="center"><img src="images/screenshots/demo.gif" alt="Demo de Fooodie: el plan semanal, votar deslizando y después el modo cocina" width="800"></p>

| Plan semanal | Votación | Modo cocina | Lista de la compra |
|---|---|---|---|
| [<img src="images/screenshots/plan-phone.png" alt="Plan semanal en un móvil" width="190">](images/screenshots/plan-desktop.png) | [<img src="images/screenshots/vote-phone.png" alt="Votar deslizando en un móvil" width="190">](images/screenshots/vote-desktop.png) | [<img src="images/screenshots/cooking-phone.png" alt="Modo cocina en un móvil" width="190">](images/screenshots/cooking-desktop.png) | [<img src="images/screenshots/shopping-phone.png" alt="Lista de la compra en un móvil" width="190">](images/screenshots/shopping-desktop.png) |

<sub>Imágenes del móvil – toca una para ver la versión de escritorio. Hechas con [`tools/screenshots.py`](tools/screenshots.py) a partir de la [demo en línea](https://bannanenbaer.github.io/fooodie/) (familia y recetas inventadas, imágenes dibujadas).</sub>

- **Recetas** – importar desde un enlace (datos de receta schema.org, también imágenes de los pasos), desde texto pegado,
  desde fotos o PDF (reconocimiento de texto más IA opcional), con un marcador para los sitios que bloquean las descargas, o
  escribirlas tú mismo.
- **Plan de comidas con votación** – propón platos para cada día, todos votan (👍 / 👎 / ⭐), decide la mayoría; los
  administradores pueden fijar un día. Votar deslizando desde una notificación del móvil.
- **Plan de IA** – rellena los días libres con reglas de variedad: solo platos principales, sencillo y barato entre semana,
  ni carne ni la misma guarnición dos veces seguidas, el mismo tipo de plato (hamburguesa, sopa, curry …) como mucho una vez
  por semana, la misma receta como mucho cada 4 semanas. Las alergias nunca se planifican, los platos que no gustan menos a
  menudo. Si nada encaja, puede buscar en la web la receta mejor valorada e importarla.
- **Menús** – entrante, guarniciones y postre para el plato de cada día (receta o texto libre), incluidos en la lista de la compra.
- **Modo cocina** – paso a paso con los ingredientes de cada paso, temporizadores, ajuste de raciones, modo horizontal.
  Una página web no puede sonar en un móvil bloqueado: para eso, haz que los temporizadores se anuncien en un altavoz
  o te lleguen al móvil como notificación push (ajustes, «Recordatorios y temporizadores»).
- **Lista de la compra** – suma los ingredientes de los platos elegidos y llena una lista de tareas de Home Assistant (lista
  de la compra integrada, Bring!, Todoist …), ordenada por secciones del supermercado. Entiende unidades y nombres en inglés,
  alemán, español, francés, neerlandés e italiano («2 cebollas» + «1 cebolla», «1 lb ground beef» + «500 g de carne
  picada», «2 cucharadas», «3 gousses d'ail»); la IA reescribe una vez las líneas en un idioma distinto al de la lista y
  después también se suman.
- **Comprar en comercios** (Alemania) – pone la lista de la compra en la cesta de Picnic, en una lista de tareas o en tu propio script: solo la cesta, nunca un pedido; ver [abajo](#comprar-en-comercios-alemania).
- **Actividades** – días sin cocinar (sobras, comer fuera …) con su propia frecuencia y sus propios días de la semana.
- **Imágenes con IA** – un clic pinta una foto para las recetas que no tienen (IA de imágenes en Home Assistant, un proveedor
  de IA como OpenAI o Gemini, tu propio servidor de imágenes – Automatic1111/Forge, Fooocus o compatible con OpenAI – o un
  servicio gratuito). ¿No te gusta una imagen? Pide otra con un deseo («con más fideos»); la anterior se queda hasta que
  aceptes la nueva. Si hay una IA de texto configurada, recibe el título, los ingredientes y los pasos de la receta y tu
  deseo, y describe el plato. El servicio de imágenes elegido recibe esa descripción o, si no la hay, el título, los
  ingredientes principales y tu deseo. Los números de teléfono y las direcciones de correo se omiten si Fooodie los reconoce.
- **Despensa** (opcional) – escanear códigos de barras (Open Food Facts), fechas de caducidad, existencias mínimas.
- **Valoraciones, alergias y preferencias** – las preferencias se guardan cifradas y solo se muestran a su dueño. La receta, el modo cocina, la tele y la receta impresa señalan, sin nombres, lo que alguien de la familia no puede comer; el asistente de voz también lo dice. Los alérgenos frecuentes (los 14 alérgenos de la UE, en los seis idiomas) también detectan sus ingredientes típicos, p. ej. «marisco» → gambas, mejillones.
  > **Aviso:** Fooodie solo reconoce los alérgenos por las palabras de la lista de ingredientes y de los pasos, y puede pasar alguno por alto – p. ej. en productos preparados, con nombres poco habituales, con errores de escritura o como trazas. Comprueba siempre tú mismo los ingredientes y el envase. No asumimos ninguna responsabilidad.
- **Recordatorios** mediante la app de Home Assistant (votar, descongelar, alimentos que faltan).
- **Asistente de voz** – «¿Qué hay de cenar hoy?», cocinar paso a paso por voz, lista de la compra, planificar y votar con
  Home Assistant Assist, en todos los idiomas que habla Fooodie.
- **Idiomas** – inglés, alemán, español, francés, neerlandés e italiano integrados, cualquier otro traducido por la IA; las
  recetas se pueden traducir cuando quieras.

## ¿App o integración?
| | App (complemento) | Integración (HACS) |
| --- | --- | --- |
| Home Assistant OS / Supervised | ✅ | ✅ |
| Home Assistant Container / Core | – (sin apps) | ✅ |
| Plan de comidas, votación, plan de IA, modo cocina, lista de la compra, despensa, recordatorios, asistente de voz, traducciones | ✅ | ✅ |
| Panel lateral y tarjeta del panel | ✅ (tarjeta del panel mediante el Ingress de Home Assistant; `rest_command` como alternativa) | ✅ (integrada, nada que configurar) |
| Quién es quién | el inicio de sesión de Home Assistant mediante Ingress (barra lateral y tarjetas del panel); una clave API en el `rest_command` en la alternativa | el inicio de sesión de Home Assistant de cada petición |
| Importación desde páginas web | navegador de importación (Chromium), también páginas que montan la receta con JavaScript | la página tal como se entrega (datos de receta schema.org); si no, el marcador o «Pegar texto» |
| Fotos y PDF | reconocimiento de texto (Tesseract, poppler) más IA | solo IA (el texto de los PDF se lee sin IA) |
| Imágenes en un almacenamiento en red (NAS), copia de la base de datos en el NAS | ✅ | – (imágenes en `/config/fooodie`, parte de la copia de seguridad de HA) |
| Puerto directo con claves API | ✅ (opcional) | – (token de acceso de larga duración en `/api/fooodie/…`) |
| Se ejecuta | en su propio contenedor | dentro del proceso de Home Assistant |

**¿Cuál elegir?** Home Assistant OS o Supervised: la **app**, que lo puede todo y funciona separada de Home Assistant.
Home Assistant Container o Core: la **integración**. Usa **solo una de las dos** en el mismo Home Assistant: cada una tiene
su propia base de datos, así que los planes, los recordatorios y la lista de la compra se gestionarían dos veces. La
integración avisa cuando detecta la app en marcha (al añadirla y como reparación en Ajustes → Sistema → Reparaciones). Para
cambiar todavía no hay traspaso automático de datos: las recetas se traen por sus enlaces (importación por lotes) o desde Mealie.

## Instalación como app
[![Añadir el repositorio de Fooodie a tu Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbannanenbaer%2Ffooodie)

1. Pulsa el botón de arriba o, en Home Assistant: **Ajustes → Apps → Tienda de apps → ⋮ → Repositorios**, añade
   `https://github.com/bannanenbaer/fooodie`.
2. Instala e inicia **Fooodie** y ábrelo en la barra lateral.
3. Un administrador de Home Assistant recibe una breve **configuración**: quién planifica y vota (personas de Home
   Assistant), qué IA usar, qué lista de tareas es la lista de la compra, recetas desde Mealie y el marcador,
   almacenamiento en red para las imágenes y el idioma. Todo se puede cambiar después en ⚙ Ajustes, y la configuración se
   puede repetir desde Ajustes → Herramientas.

### IA (opcional)
Elige una en la configuración o en Ajustes → IA:
- **Una IA ya configurada en Home Assistant** (integraciones de Google, OpenAI, Anthropic, Ollama …): lo más sencillo;
  Fooodie nunca ve la clave.
- **Proveedores de IA** como lista, consultados en el orden que elijas: **Ollama** (local: dirección, p. ej.
  `http://ollama.local:11434`, y modelo), **Google Gemini**, **Anthropic Claude**, **OpenAI** y cualquier servicio
  **compatible con OpenAI** (OpenRouter, LM Studio, LocalAI …). Las claves se guardan en la app y no se vuelven a mostrar.

Sin IA funciona todo excepto: leer recetas de texto/fotos, la propuesta del plan de IA, las imágenes con IA, traducir la app
o una receta, las frases de voz para los idiomas traducidos por IA y entender líneas de la lista de la compra en otros idiomas.

### Tarjeta del panel y asistente de voz
**Cargar la tarjeta (solo la app, una vez):** la integración trae la tarjeta ella misma; con la app, guarda
[`fooodie-loader.js`](https://raw.githubusercontent.com/bannanenbaer/fooodie/main/fooodie/fooodie-loader.js) como `/config/www/fooodie-loader.js` (si `/config/www` aún no existe, créala y reinicia Home Assistant una vez) y añade `/local/fooodie-loader.js` en **Ajustes →
Paneles → ⋮ → Recursos** como *módulo JavaScript*. El cargador abre una sesión Ingress para el usuario conectado y carga
la tarjeta desde la app instalada: siempre coincide con la versión de la app y nunca necesita actualizarse. Requiere que la entrada de Fooodie en la barra lateral sea visible para el usuario (no «Solo
administradores»).

La tarjeta del panel (`type: custom:fooodie-card`) habla con Fooodie a través del Ingress de Home Assistant de la app,
como el usuario de Home Assistant con sesión iniciada – sin clave de dispositivo, sin nada más que configurar (la tarjeta
encuentra sola el panel de la app Fooodie; para usuarios que no son administradores no debe estar oculto con «Solo
administradores»). El asistente de voz, y las tarjetas donde Ingress no está disponible, usan dos comandos REST.
Añádelos a `configuration.yaml` (o a un paquete) y reinicia Home Assistant una vez. El nombre del host aparece en
**Ajustes → Apps → Fooodie** («Nombre de host», p. ej. `a1b2c3d4-fooodie`):

```yaml
rest_command:
  fooodie_get:
    url: "http://a1b2c3d4-fooodie:8098/api/{{ path }}"
    method: get
    #headers:                                 # solo para tarjetas sin Ingress – ver abajo
    #  X-Api-Key: !secret fooodie_read_key
    timeout: 20
  fooodie_post:
    url: "http://a1b2c3d4-fooodie:8098/api/{{ path }}"
    method: post
    content_type: "application/json; charset=utf-8"
    payload: "{{ (data | default({})) | to_json }}"
    timeout: 60
```

Las líneas `headers` comentadas (quita el `#`) solo hacen falta para tarjetas que no pueden usar Ingress (opción de tarjeta `ingress: false`, o una tarjeta ya cargada que no puede renovar su sesión Ingress): crea en ⚙ Ajustes → Claves API una clave con el permiso **«Solo lectura»** y
ponla en `secrets.yaml` como `fooodie_read_key`; después recarga los comandos REST (Herramientas para desarrolladores → YAML) o reinicia Home Assistant. Esas tarjetas muestran entonces el plan y las recetas; votar y
planificar se hacen desde la barra lateral o desde una tarjeta que use Ingress. Una tarjeta con la opción `direct` habla
ella misma con el puerto directo de la app y allí solo recibe lo que recibe la red doméstica. Ya no muestra el plan: quita `direct` (o el antiguo `direkt`) – la tarjeta usa entonces Ingress, o con `ingress: false` los comandos REST con la clave de arriba. Las líneas `X-Fooodie-Key`
de configuraciones antiguas llevaban claves de dispositivo y se pueden quitar.

Hasta la versión 0.7.0 estas variables se llamaban `pfad` y `daten`. La tarjeta y el asistente de voz envían ambos nombres,
así que una configuración antigua sigue funcionando, pero cámbiala a `path` y `data` cuando la toques.

Después activa **Ajustes → Idioma → Asistente de voz**. Fooodie crea por sí mismo la automatización «Fooodie – voice
assistant» (frases en todos sus idiomas); al desactivarlo la vuelve a quitar.

**Tus propias automatizaciones** (llenar la lista de la compra, escanear un código de barras) necesitan una clave API
desde 0.9.2: la dirección de HA por sí sola no demuestra nada, otras apps de la red del host la comparten. Crea en ⚙
Ajustes → Claves API una clave con el permiso **«Solo compra»** (puede llenar la lista de la compra y escanear códigos
de barras, pero no cambiar nada más), ponla en `secrets.yaml` como `fooodie_api_key` y da a tus automatizaciones un
comando REST propio (no `fooodie_post`, que las tarjetas y el asistente de voz usan sin clave):

```yaml
rest_command:
  fooodie_automation:
    url: "http://a1b2c3d4-fooodie:8098/api/{{ path }}"
    method: post
    headers:
      X-Api-Key: !secret fooodie_api_key
    content_type: "application/json; charset=utf-8"
    payload: "{{ (data | default({})) | to_json }}"
    timeout: 60
```

La clave va solo en la cabecera `X-Api-Key`, nunca en la dirección (`?key=…`) ni en `data`.

> **Quién puede usar esa clave:** cualquier usuario de Home Assistant puede llamar a un `rest_command` con cualquier
> ruta y datos, también quien en Fooodie solo puede ver o no figura en él. Una clave ahí da a todos sus permisos. Por
> eso, nunca pongas una clave **«Completo»** en un `rest_command`. Con **«Solo compra»** pueden llenar la lista y
> escanear códigos, y las respuestas les muestran los platos planificados con sus días, qué ingredientes de ellos hay en
> casa y los nombres de las personas en Fooodie. Para permitir menos, escribe la dirección completa
> (`…/api/shopping/fill`) en lugar de `{{ path }}`: así ya no ven los nombres, pero sí los platos y esos ingredientes.
> Escanear códigos de barras necesita entonces un comando REST propio con `…/api/shopping/barcode`. Una clave **«Solo
> lectura»** en `fooodie_get` les muestra el plan, las recetas y la despensa de la familia, aunque esté activado «Solo
> las personas indicadas»: no la pongas si usas ese ajuste.

### Claves de dispositivo (retiradas)
Hasta 0.9.2.8 las tarjetas del panel confirmaban su dispositivo y recibían una clave de dispositivo («Dispositivo: iPad
(App)» en ⚙ Ajustes → Claves API). Desde 0.9.2.10 las tarjetas hablan con Fooodie a través de Ingress, como el usuario de
Home Assistant con sesión iniciada, así que las claves de dispositivo ya no hacen falta: no se emiten nuevas, la app
borra todas las existentes al arrancar y la tarjeta borra la clave guardada en el navegador. Las tarjetas que no pueden
usar Ingress necesitan en su lugar una clave API en el `rest_command` (ver arriba). Borra claves de tipo «Solo compra»,
«Completa» o «Solo lectura» solo si sabes que ninguna automatización ni tarjeta las usa.

## Instalación con HACS (integración)
Para **Home Assistant Container o Core** (allí no hay apps) – o si prefieres una integración – Fooodie también está disponible
como integración personalizada mediante [HACS](https://hacs.xyz). Lee primero [¿App o integración?](#app-o-integración).

[![Abrir el repositorio de Fooodie en HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=bannanenbaer&repository=fooodie-integration&category=integration)

1. Instala HACS si aún no lo tienes ([instrucciones](https://hacs.xyz/docs/use/)).
2. Pulsa el botón de arriba (abre Fooodie directamente en el HACS de tu Home Assistant y lo añade como repositorio
   personalizado) – o en HACS: **⋮ → Repositorios personalizados**, añade `https://github.com/bannanenbaer/fooodie-integration` con el
   tipo **Integración**. HACS instala el `fooodie.zip` de la última versión publicada de su propio repositorio
   [`fooodie-integration`](https://github.com/bannanenbaer/fooodie-integration), donde se publica automáticamente con
   cada versión de Fooodie.
3. Descarga **Fooodie** en HACS y **reinicia Home Assistant**.
4. **Ajustes → Dispositivos y servicios → Añadir integración → Fooodie** y confirma.
   [![Añadir la integración Fooodie](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fooodie)
5. Abre **Fooodie** en la barra lateral. Un administrador de Home Assistant recibe la misma configuración guiada que en la app.
6. La tarjeta del panel está disponible enseguida: añade una tarjeta de tipo **Fooodie** (`type: custom:fooodie-card`), sin
   recurso ni `rest_command`.

**¿La instalaste antes desde `bannanenbaer/fooodie`?** En HACS elimina ese repositorio personalizado (tus datos en
`/config/fooodie` se conservan), añade `https://github.com/bannanenbaer/fooodie-integration` y vuelve a descargar Fooodie.
La integración tiene su propio repositorio porque el marketplace de Home Assistant no acepta repositorios que también
contengan una app.

Los datos están en `/config/fooodie` (base de datos, imágenes, ajustes, idiomas) y forman parte de cada copia de seguridad de
Home Assistant. Los scripts y las automatizaciones llegan a la API en `/api/fooodie/…` con un [token de acceso de larga
duración](https://www.home-assistant.io/docs/authentication/#your-account-profile) de la persona en cuyo nombre actúan (las
mismas rutas que `/api/…` de la app).

**Rendimiento:** la integración se ejecuta *dentro* del proceso de Home Assistant. Nunca bloquea el bucle de eventos de Home
Assistant: cada tarea de base de datos, imagen, PDF y red se ejecuta en el executor o en un pequeño grupo de hilos propio
(3 hilos), las tareas en segundo plano van con temporizadores, las subidas grandes están limitadas (64 MB) y las imágenes se
transmiten desde el disco. El arranque sigue siendo corto: las migraciones de la base de datos se ejecutan en segundo plano
tras la configuración. Medido con las pruebas (ver el pull request que añadió la integración): configuración ≈ 0,2 s,
respuestas típicas de la API 5–15 ms. Aun así, las peticiones a la IA, las importaciones y las traducciones usan CPU y
memoria de la máquina donde corre Home Assistant; si Home Assistant va lento o ves en el registro «Detected blocking call» u
otros errores de `custom_components.fooodie`, [abre una incidencia](https://github.com/bannanenbaer/fooodie/issues) con las
líneas del registro (Ajustes → Sistema → Registros) y tu versión de Home Assistant.

## Comprar en comercios (Alemania)
En Alemania, Fooodie puede poner las líneas de tu lista de la compra en la **cesta** de un comercio online. En cuanto un
comercio está activado y listo, la ventana **«Lista de la compra»** muestra arriba (paso 1) el botón **«🛒 A la cesta de:
Picnic»**. Envía las líneas abiertas que hay ahora en la lista de la compra de Home Assistant. Después, Fooodie muestra por
línea: ✓ en la cesta (con una lista de tareas o un script: entregada), ✗ el comercio no encontró nada, ? sin respuesta a
tiempo – quizá en la cesta, revísalo, … no enviada esta vez (se acabaron los 2 minutos de la pulsación). Con más de 100 líneas, el resto se cuenta debajo del resultado. En ambos casos, pulsa «Enviar el resto». Las líneas con ✗ se vuelven a intentar primero. Si no se encontró un bloque entero, cierra el resultado, cambia esas líneas en la lista de la compra de Home Assistant – escríbelas de otra forma, o márcalas por ahora y vuelve a añadirlas cuando se haya enviado el resto (una línea marcada ya no está abierta) – y abre de nuevo «Lista de la compra». Las líneas con peso, volumen o varias piezas («3 huevos») van una vez a la cesta y llevan **«revisa la cantidad»** (no en una lista de tareas): el comercio elige el producto y el envase. Solo se cuentan los envases («2 latas de tomate», «pan de molde 3x»). **Revisa siempre la cesta en la app del comercio antes de pedir.**

Fooodie recuerda lo que envió y no envía nada dos veces: el botón muestra cuántas líneas ya se enviaron, las no encontradas
se vuelven a intentar en la siguiente pulsación y las líneas «?» cuentan como enviadas. «Enviar todo otra vez» pregunta primero y luego empieza de nuevo (con más de 100 líneas, después «Enviar el resto» como siempre). Las líneas se reconocen por su texto: una línea marcada y añadida otra vez antes de la siguiente pulsación cuenta como ya enviada; para ella, usa «Enviar todo otra vez».

- **Solo la cesta.** Fooodie nunca pide, paga ni reserva una franja de entrega. Solo llama a acciones de Home Assistant: la
  acción de cesta de la integración del comercio, `todo.add_item` en una lista elegida o un script elegido por un admin.
- **Quién puede enviar:** las personas que pueden planificar. No las claves API de automatizaciones, las personas de solo
  lectura, el asistente de voz ni las llamadas anónimas.
- **Configurar** (admins): ⚙ Ajustes → Compra → «Poner la lista de la compra en la cesta de». Se pueden activar varios
  comercios; cada uno tiene su botón. Para una lista de tareas o un script propio, elígelo también debajo (una lista distinta de la propia lista de la compra): «Lista de tareas
  para «Comprar en comercios» (p. ej. Bring!)» o «Script propio para «Comprar en comercios» (recibe la lista de artículos)».
  Solo se ofrece si el país de Home Assistant es Alemania.

| Comercio | Cómo | Estado |
|---|---|---|
| Picnic | integración oficial de Home Assistant [Picnic](https://www.home-assistant.io/integrations/picnic/) | disponible: mientras no esté instalada, los ajustes muestran el enlace «Picnic – instalar ↗» a la configuración de Home Assistant |
| Knuspr, REWE, Flink | – | en gris: aún no hay integración oficial con acción de cesta; se ofrecen solos en cuanto se instala una integración con ese nombre y una acción de cesta |
| Una lista de tareas (p. ej. Bring!) | `todo.add_item` | disponible: las líneas van a la lista tal cual |
| Conexión propia | un script de Home Assistant | disponible: ver abajo |

**Picnic en tres pasos:** 1. En los ajustes, pulsa «Picnic – instalar ↗» (o Home Assistant → Ajustes → Dispositivos y
servicios → Añadir integración → Picnic) e inicia sesión **en Home Assistant**: Fooodie nunca ve tus datos de Picnic. 2. En
Fooodie, activa Picnic en ⚙ Ajustes → Compra. 3. Cuando la lista de la compra esté llena, abre de nuevo «Lista de la compra»:
el botón de arriba pone en la cesta de Picnic las líneas que hay en ella. Revisa la cesta en la app de Picnic y pide allí.

**Conexión propia (script):** un admin elige el script; Fooodie llama exactamente a ese script guardado (nunca a uno que
indique el navegador) y le pasa las líneas en `items`, cada una con `text` (la línea), `what` (qué buscar), `amount`
(cuántos) y `check` (revisar la cantidad). El script decide qué llamar y debería terminar en unos 30 segundos; si falla,
todas sus líneas muestran ✗ y se envían de nuevo en la siguiente pulsación: lo que el script ya había añadido puede quedar dos veces en la cesta. Un ejemplo con una acción de ejemplo:

```yaml
# Fooodie calls this script with the variable `items` (see above),
# one entry per line of the shopping list: {text, what, amount, check}
alias: Fooodie – into my shop's cart
fields:
  items:
    description: Lines of the shopping list from Fooodie
mode: single
sequence:
  - repeat:
      for_each: "{{ items }}"
      sequence:
        - action: example_shop.add_to_cart      # the cart action of your shop's integration
          data:
            product: "{{ repeat.item.what }}"
            quantity: "{{ repeat.item.amount }}"
```

Fooodie no guarda claves API ni datos de acceso de comercios. Más adelante podría añadirse un comercio con una clave API de
cliente **oficial**: solo una clave oficial, solo con permisos de cesta, introducida por un admin, guardada como los demás
secretos de Fooodie y nunca enviada al navegador. Mientras ningún comercio lo ofrezca, no existe ese campo.

> **Ten en cuenta:** las integraciones de comercios son de terceros; Fooodie no garantiza que funcionen ni que sigan
> funcionando. Las integraciones no oficiales (p. ej. integraciones personalizadas de HACS) usan interfaces que el comercio no
> ha publicado y pueden incumplir sus condiciones de uso: úsalas bajo tu propia responsabilidad. **Privacidad:** las líneas de
> tu lista de la compra pasan por la integración al comercio o, con una lista de tareas como Bring!, a ese servicio. Picnic,
> Knuspr, REWE, Flink y Bring! son marcas de sus titulares; Fooodie no está afiliado a ellos ni cuenta con su respaldo.

## Cambio desde Mealie
Ajustes (⚙ en la barra lateral) → **Importación** → **Cambiar desde Mealie** (también se ofrece en la configuración) →
«Copiar recetas de Mealie». Si la integración de Mealie está configurada en Home Assistant, eso es todo. Si no, introduce la
dirección de Mealie y un token API (Mealie → perfil → tokens API); el token se usa una vez y no se guarda. Las recetas llegan
con ingredientes, pasos, raciones, tiempo, imagen y enlace de origen; repetirlo omite lo que ya está. Mealie no se modifica.

## Opciones (selección)
| Opción | Significado |
|---|---|
| `language` | `auto` (idioma del usuario de HA, si no inglés), `en`, `de`, `es`, `fr`, `nl`, `it` – o cualquier idioma traducido por IA |
| `voters`, `admins`, `read_only` | quién puede planificar/votar, quién es administrador, quién solo puede ver (nombres visibles en HA) |
| `shopping_list` | entidad de tareas que llena la app (por defecto `todo.shopping_list`, vacío = desactivado) |
| `print_script` | script opcional que imprime la lista de la compra |
| `notify` | móviles para recordatorios: `Nombre=mobile_app_xyz`, uno por línea |
| `home_network_write` | cambios desde la red doméstica sin HA solo con clave API (por defecto) |
| `voice_assistant` | `on` crea la automatización de Home Assistant para Assist, `off` la elimina |
| `ai_providers` | proveedores de IA en el orden en que se consultan (se configuran en ⚙ Ajustes → IA) |

Los ajustes se cambian en la app (⚙ Ajustes); los nombres de arriba son las claves de su archivo de ajustes y de la API.
Los ajustes, la base de datos y los archivos de la versión 0.7.0 (que usaba nombres en alemán) se trasladan automáticamente
en el primer arranque de 0.8.0; se conserva una copia de la base de datos antigua como `/data/fooodie.db.before-0.8.0`.

## Notas de seguridad
- Solo los **administradores de Home Assistant** pueden abrir y cambiar los ajustes de Fooodie (comprobado con Home
  Assistant para el usuario con sesión iniciada). Si Home Assistant no lo puede decir, se aplica la lista `admins` de la app.
- Las acciones de administración (fijar un día, vaciar un día, aprobar para todos, borrar) necesitan una persona verificada:
  la barra lateral (Ingress) o una clave API.
- Las tarjetas del panel no envían ningún inicio de sesión ni clave propia: mediante Ingress el Supervisor le dice a
  Fooodie qué usuario de Home Assistant tiene la sesión iniciada, como en la barra lateral. Sin Ingress leen con la
  clave API de su `rest_command`.
- El asistente de voz solo responde a peticiones de una ejecución real de su propia automatización (Fooodie consulta la
  ejecución en Home Assistant) y usa los derechos de la persona que habló; los satélites de voz cuentan como el hogar y nunca votan.
- Home Assistant guarda las llamadas a servicios (`call_service`) en su base de datos. Los tokens de inicio de sesión y
  las claves nunca aparecen ahí (las tarjetas no envían ninguno; la clave API de un `rest_command` se queda en
  `secrets.yaml`), pero sí los datos de las llamadas. Para dejarlos fuera de la base de datos y de las copias de
  seguridad, añade esta exclusión del Recorder:

  ```yaml
  recorder:
    exclude:
      event_types:
        - call_service
  ```
- El navegador de importación de recetas no puede llegar a direcciones de la red local y no recibe credenciales.
- La barra lateral usa Home Assistant Ingress; el usuario de HA con sesión iniciada se toma del Supervisor.
- El puerto directo está desactivado por defecto. Si lo activas, escribir requiere una clave API (creada en los ajustes de la app).
- Leer los datos de la familia por el puerto directo requiere una clave API.
- Llenar la lista de la compra y escanear códigos de barras requieren una clave API o una persona conocida (barra
  lateral, tarjeta mediante Ingress), también desde el propio Home Assistant.
- Demasiadas claves desconocidas desde una dirección se responden con 429 durante diez minutos. Las claves de
  dispositivo de versiones anteriores se eliminan al arrancar la app.
- Las claves API se guardan solo como hashes con una pimienta común a toda la app (`key_pepper` en
  `/data`; en la integración, en la carpeta `fooodie` del directorio de configuración de Home Assistant, normalmente
  `/config/fooodie`). Cada petición se comprueba con un HMAC-SHA256 de la clave y la pimienta; además, cada clave tiene un
  hash Argon2id (64 MiB, sal aleatoria por clave), o PBKDF2-SHA256 con 600 000 iteraciones donde el sistema no ofrece
  Argon2id. Los hashes PBKDF2 de versiones anteriores (200 000 iteraciones) siguen siendo válidos y se sustituyen en cuanto
  un uso lo permite. Excepción: un archivo de pimienta dañado (menos de 32 bytes) se sustituye y se conserva como
  `key_pepper.short`; las claves creadas con él hay que volver a crearlas. Si la app indica que no pudo guardar la
  pimienta, repara primero ese almacenamiento y reinicia; después vuelve a crear las claves. Desde 0.8.0, las claves API
  creadas con 0.7.0 no son válidas y hay que volver a crearlas.
- Las alergias y preferencias están cifradas con AES-256-GCM, que cualquier sistema puede leer, y ligadas a la persona; la
  clave se queda en el `/data` de la app (en la integración, en la carpeta `fooodie` del directorio de configuración de
  Home Assistant). Las versiones de prueba de 0.9.2.9 las guardaban con AES-256-GCM-SIV; esas entradas se convierten la primera
  vez que se leen las preferencias en un sistema con GCM-SIV (OpenSSL 3.2 o posterior); un sistema sin él no puede leerlas:
  los planes no las tienen en cuenta (el registro lo indica) y hay que volver a introducirlas.
  Si el almacenamiento de la clave aún no está listo, la conversión espera y se vuelve a intentar (el registro lo indica);
  antes de mudar esos datos a un sistema sin GCM-SIV, reinicia la app (la integración: Home Assistant) tras la última restauración de los datos y abre las
  alergias una vez: el registro debe indicar «GCM-SIV preferences entries converted to AES-256-GCM: N, not readable: 0» (cualquier N,
  también 0) y ninguna línea «wait».
  Si se restaura la base de datos sin su clave (`preferences.key2`), no se guarda nada nuevo hasta que se restaure la
  clave correspondiente o se eliminen esas entradas en la barra lateral, donde aparecen como «no legible» (el registro lo indica): una clave nueva dejaría ilegible uno de los
  dos grupos.
- La app se ejecuta con su propio perfil de AppArmor ([`fooodie/apparmor.txt`](fooodie/apparmor.txt)), que solo permite lo
  que necesita; por eso Home Assistant le da un 8 en lugar de un 7.

## Desarrollo
Mantenido activamente – los errores se corrigen y las nuevas funciones siguen a los comentarios. Las ideas son bienvenidas en las [Discussions](https://github.com/bannanenbaer/fooodie/discussions/categories/ideas).

Servidor HTTP de la biblioteca estándar de Python ([`server.py`](fooodie/server.py)), SQLite ([`db.py`](fooodie/db.py)) y
un único componente web ([`card.js`](fooodie/card.js)) para la barra lateral y el panel.
```bash
cd fooodie
python -m unittest discover -s tests -t .
```
Las pruebas se ejecutan en modo alemán (`FOOODIE_LANGUAGE=de`) y comprueban los textos en alemán.

### Integración
La integración de Home Assistant ([`custom_components/fooodie`](custom_components/fooodie)) es un adaptador fino alrededor
del mismo núcleo: [`api.py`](fooodie/api.py) responde la API para ambas, [`runtime.py`](fooodie/runtime.py) decide adónde
van los ajustes y el trabajo en segundo plano. [`tools/integration_build.py`](tools/integration_build.py) empaqueta el
núcleo en la integración (generado, no está en git) y crea el paquete de la versión para HACS; sus pruebas usan
pytest-homeassistant (Python 3.14):
```bash
pip install --require-hashes --no-deps -r tools/requirements-integration.txt
python tools/integration_build.py
python -m pytest --cov --cov-config=tests/coverage.ini
```
La app y la integración tienen siempre la misma versión (`config.yaml` y `manifest.json`, comprobado por
`integration_build.py --check`).

El marketplace de Home Assistant no acepta un repositorio que también contenga una app, así que la integración se publica en
su propio repositorio [`bannanenbaer/fooodie-integration`](https://github.com/bannanenbaer/fooodie-integration). Se genera y
nunca se edita allí: tras cada release firmado, [`integration-publish.yml`](.github/workflows/integration-publish.yml) pone
allí la salida de `python tools/integration_build.py --repo DIR` (la integración construida,
[`integration-repo/`](integration-repo) con su README, `hacs.json` y comprobaciones, la licencia), etiqueta la misma versión y
adjunta el `fooodie.zip` firmado. Por eso los cambios en la integración van siempre a este repositorio.

### Traducciones
El código contiene los textos en inglés; el alemán está en [`de.json`](fooodie/de.json) (servidor) y `FOOODIE_DE`
(tarjeta). El código, los comentarios y los nombres de datos están en inglés; el alemán solo se queda donde son datos: el
vocabulario alemán de recetas (catálogo de ingredientes, patrones de clasificación, frases de voz).
[`migrate.py`](fooodie/migrate.py) traslada los datos escritos por 0.7.0 (nombres alemanes de tablas, columnas, ajustes y
archivos) a los nombres actuales.

Los idiomas integrados están en `fooodie/languages/<code>.json`. Cuando añadas o cambies un texto en inglés, mantenlos completos:
```bash
python tools/languages.py check                  # missing, extra and suspicious texts (exit code 1 on errors)
python tools/languages.py backfill --ai claude   # translate missing texts with an AI (key from ANTHROPIC_API_KEY;
                                                 # also openai, gemini, ollama), check and add them
python tools/languages.py pending                # or: export missing texts to tools/pending/ to translate by hand,
python tools/languages.py apply                  #     then check and add them
python tools/languages.py new pt --ai claude     # add a new built-in language
```
Cada traducción se comprueba: marcadores de posición y emoji conservados, nada en inglés, la escritura correcta, tuteo,
saltos de línea, longitud. La misma comprobación se ejecuta en la app tras una traducción con IA (Ajustes → Idioma → Editar
traducción) y en GitHub en cada push ([`.github/workflows/check.yml`](.github/workflows/check.yml)).

Este README y el registro de cambios están disponibles en todos los idiomas integrados: `README.<code>.md` y
`fooodie/changelog/<code>.md` (inglés: `README.md` y `fooodie/CHANGELOG.md`, que muestra Home Assistant). Una prueba
comprueba que cada idioma tenga las mismas versiones en el registro de cambios.

### Idiomas de la lista de la compra
La lista de la compra entiende ingredientes, unidades y plurales en alemán, inglés, español, francés, neerlandés e italiano
([`ingredients.py`](fooodie/ingredients.py), [`ingredients_en.py`](fooodie/ingredients_en.py),
[`ingredients_world.py`](fooodie/ingredients_world.py)) y escribe unidades, envases y secciones en ese idioma. La IA
reescribe una vez las líneas en otros idiomas al idioma de la lista. La suma funciona mejor con unidades métricas.

### Demo en línea
[`.github/workflows/pages.yml`](.github/workflows/pages.yml) publica una demo en GitHub Pages con cada push a `main`.
Ejecuta [`panel.html`](fooodie/panel.html) y [`card.js`](fooodie/card.js) sin cambios con una capa simulada
([`demo/mock.js`](demo/mock.js)) que responde la API en el navegador: sin Home Assistant, sin red, no se guarda nada. La
familia y las recetas inventadas están en [`demo/recipes.json`](demo/recipes.json); las imágenes las dibuja
[`tools/demo.py`](tools/demo.py), que además ejecuta una vez la app real sobre una base de datos temporal para calcular los
detalles de las recetas, los filtros, la despensa y la lista de la compra. Construirla y verla en local:
```bash
python tools/demo.py build _site
python -m http.server -d _site 8000     # then open http://localhost:8000 (?lang=de for German)
```

### Imágenes ya construidas
[`.github/workflows/images.yml`](.github/workflows/images.yml) construye la imagen para amd64 y aarch64 con cada push a
`main` que toque `fooodie/` y la publica como `ghcr.io/bannanenbaer/{arch}-fooodie:<version>` (los pull requests solo la
construyen). [`config.yaml`](fooodie/config.yaml) indica a Home Assistant que la use (`image:`), así que instalar y
actualizar es una descarga en lugar de una construcción en el dispositivo. Una versión publicada nunca se sobrescribe: para
una imagen nueva sube `version` en [`config.yaml`](fooodie/config.yaml) y fusiona ese cambio solo cuando el código esté
terminado. Justo después de esa fusión, la actualización puede fallar durante los pocos minutos que tarda la construcción.
Para probar una copia local en `/addons`, quita allí la línea `image:` y Home Assistant construirá a partir del Dockerfile.
Las imágenes están firmadas con Cosign (sin clave, GitHub OIDC). La valoración de seguridad de Home Assistant no lo tiene en
cuenta hoy.

## Licencia
Copyright (c) 2026 bannanenbaer (https://github.com/bannanenbaer/fooodie)

A partir de la siguiente versión después de 0.8.0, Fooodie es software libre bajo la
[GNU Affero General Public License v3.0 o posterior](LICENSE) (AGPL-3.0-or-later). Quien distribuya Fooodie o una versión
modificada, u ofrezca una versión modificada como servicio a través de una red, debe poner a disposición el código fuente
completo bajo la misma licencia.

Las versiones hasta la 0.8.0 incluida (y sus imágenes publicadas) siguen bajo la PolyForm Noncommercial License 1.0.0.

<sub>Esta traducción es informativa; prevalecen el [README](README.md) en inglés y el texto de la [licencia](LICENSE).</sub>
