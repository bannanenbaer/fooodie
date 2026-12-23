# Registro de cambios

[English](../CHANGELOG.md) · [Deutsch](de.md) · **Español** · [Français](fr.md) · [Italiano](it.md) · [Nederlands](nl.md)

## Sin publicar
- **⚠ Antes de actualizar: se necesita AppArmor 3.0 o posterior.** Home Assistant OS ya lo trae (18.4, 18.5 y la versión preliminar de 19.0: AppArmor 3.1.7), así que ahí no hay nada que hacer. Si Home Assistant funciona en un Linux propio, míralo con `sudo apparmor_parser --version`: Debian desde 12 y Ubuntu desde 22.04 lo tienen. Los sistemas más antiguos, como Debian 11 o Ubuntu 20.04, ya no pueden cargar el perfil de protección de Fooodie y es posible que la app no arranque: actualiza antes el sistema.
- **Detener:** la app termina ahora por sí misma cuando Home Assistant la detiene, en lugar de cortarse a los 10 segundos; un cambio en curso tiene hasta 8 segundos. Los procesos auxiliares terminados del navegador de importación ya no se quedan colgados.
- **Imagen IA de un plato:** ahora muestra lo que lleva el plato. La IA de imágenes recibe los ingredientes principales en inglés (carne, verduras, pasta, guarniciones; sin agua, sal ni especias), el tipo de plato y la indicación de servir sopas y guisos en un cuenco y los pasteles en una fuente para tartas. Si hay una IA de texto configurada, describe el plato terminado para la IA de imágenes; la descripción se comprueba (entre otras cosas: ni carne ni pescado que no estén en la receta, ningún otro plato al lado) y se guarda con la receta. ¿No te convence la imagen? En «🖼 Cambiar imagen» está «✨ Nueva imagen IA», también con un deseo («con más fideos»), que se envía a la IA de imágenes. La imagen anterior se queda hasta que aceptes la nueva.
- **Eliminar una imagen:** «🖼 Cambiar imagen» → «🗑 Eliminar imagen». La receta se conserva y la imagen no vuelve por sí sola.
- **Los títulos de grupo de los ingredientes** («Caldo y carne») quedan alineados con la lista y ya no sobresalen por la izquierda.
- **Lista de la compra, cambiada mientras se escribe:** una entrada que marcas o renombras en esos pocos segundos ya no vuelve a aparecer al lado. Tus propias palabras en una entrada de Fooodie («Jengibre (bio)») se conservan al volver a llenar u ordenar la lista; lo que necesita una receta recibe entonces su propia entrada.
- **Importar texto pegado:** un texto con nombre y títulos claros («Ingredientes», «Preparación») se lee sin ninguna IA. Si una IA da una respuesta inservible, se pregunta a la siguiente que tengas configurada, por último a la IA de Home Assistant (por ejemplo Google Gemini); en la receta pone cuál la leyó. Si ninguna lo consigue, «✍️ Escribirla tú mismo» abre el formulario con tu texto. Las demás ayudas con IA (clasificar recetas, filtros, lista de la compra, traducción, frases de voz) también pasan a la siguiente IA.
- **Alergias en los pasos:** lo que no toleras y solo aparece en la preparación («machacar 50 g de cacahuetes») ahora también cuenta: el plan de la IA omite el plato, el plan avisa y el paso queda marcado en la receta. Los utensilios con nombre de alimento no cuentan.
- **«Se acabó» al comprar:** lo que tocas como «se acabó» debajo de la vista previa de la lista de la compra ahora entra en la lista; antes faltaba y la marca desaparecía. Lo que desmarcas sigue marcado y se vuelve a ofrecer.
- **Pan en la lista:** «2 pan» queda como «2 panes» y ya no se convierte en «2 piezas» y después en «2», en todos los idiomas de la lista. Los panecillos siguen siendo panecillos.
- **Más palabras para las alergias:** ahora se reconocen los pescados por su nombre (lenguado, dorada, boquerones, anguila …), la pasta por su forma (penne, fusilli, macarrones …), wraps y tortillas, más quesos (cuajada, edam, comté, taleggio …) y más, en los seis idiomas.
- **Subtítulos de los ingredientes (solo app):** tras la actualización Fooodie mira otra vez las páginas de las recetas importadas cuyos ingredientes aún no tienen subtítulos («Para la salsa») o en las que una versión anterior los tomó en mayúsculas. Solo se añaden subtítulos, y solo si cada ingrediente sigue como en la página; cantidades, pasos, título e imágenes no se tocan. No se pregunta a ninguna IA. Funciona despacio en segundo plano, una página por sitio y minuto; una página inaccesible se intenta en tres días distintos como mucho. La lista anterior se guarda: «↩ Ingredientes como antes» en el editor, hasta que cambies los ingredientes a mano. Los subtítulos que borraste a mano en una versión anterior pueden volver una vez.

## 0.9.3.3 – temporizadores que siguen y se anuncian, funciones nuevas desactivadas de inicio
- **Temporizadores propios:** el botón ⏱ de la barra crea temporizadores propios – una vez, «cada 30 minutos, 4 veces» o «cada día a las 18:00, 3 días» – y a quién avisar por push (solo quien puede planificar; nunca una tableta quiosco). Los temporizadores de paso entienden ahora minutos y horas en inglés, francés, español, italiano y neerlandés, y «1 hora 30 minutos».
- **Temporizadores de cocina:** un temporizador de paso suena ahora como un reloj de cocina, el borde de la pantalla parpadea en rojo y el móvil vibra hasta que tocas el temporizador. Con un intervalo («10–12 minutos») se usa el valor inferior.
- **Los temporizadores siguen:** los guarda Fooodie – cerrar el modo cocina, otro dispositivo, un reinicio o un fallo ya no los paran, y cada uno suena exactamente una vez. Fuera del modo cocina una barra en la tarjeta muestra los que están en marcha; al vencer uno se pone roja y suena hasta que la tocas – en una página de Fooodie abierta. Uno parado en un dispositivo desaparece en los demás.
- **Aviso (desactivado de inicio):** en Ajustes → Recordatorios un temporizador que suena se puede anunciar en altavoces – cada uno con su volumen, restablecido después –, con un script propio o como push crítica que suena incluso en silencio.
- **Las funciones nuevas empiezan desactivadas en una instalación nueva:** búsqueda de recetas en la web, recordatorios e imágenes IA. Una instalación anterior conserva lo que tenía. Sin IA configurada se ocultan los botones de IA.
- **Pasos:** un paso que solo remite a la página de la receta («mira el vídeo de arriba») aparece debajo de los pasos, no como paso de cocina.
- **Sin marcas:** «Backin» pasa a ser levadura química y «REWE Beste Wahl Butter» mantequilla – en la receta, sus pasos y la lista de la compra.
- **Modo cocina:** un paso «Consejo:» se convierte en un ⓘ desplegable en el paso anterior; los saludos del final pasan debajo de los pasos.
- **Recordatorios:** sobras, comer fuera y tus propias actividades ya no avisan «aún no está en la lista de la compra».
- **Importar varios enlaces:** cada receta se revisa ahora como un enlace suelto – «Receta 1 de 3» con Aceptar o Descartar, la siguiente solo tras tu decisión. Un enlace aún abierto para revisar va primero; si cierras entretanto, el resto espera en «Revisar». El script de Home Assistant «Importar recetas» sigue guardándolas directamente.
- Aceptar y Descartar a la vez (dos toques o dos dispositivos) ya no pueden borrar una receta recién aceptada.
- Mensajes: sin ninguna IA configurada, Fooodie dice dónde elegir una (en lugar de un «IA no disponible –» vacío); una foto o un PDF con solo la IA de Home Assistant indica que las imágenes necesitan una IA propia. Una nota de paso vacía en el modo cocina lo avisa; tras «Añadir» una alergia con éxito desaparece el error anterior.
- Tarjeta del panel: los botones de la barra (Plan IA, Enviar a votación, Terminar TV, Escanear paquete) muestran el indicador giratorio mientras trabajan, también tras redibujarse la tarjeta.

## 0.9.3.1 – correcciones tras probar la 0.9.3
- Compra en tiendas: un número de piezas («2 plátanos») ya no se envía como 2 paquetes, sino como un artículo marcado «revisar la cantidad»; palabras de envase como «2 botellas» o «1 bandeja» se reconocen en los seis idiomas. Ajustes → Compra: el campo del script enlaza a crear un script en Home Assistant, la propia lista de la compra ya no se ofrece como destino de tareas, y las tiendas que solo faltan por configurar ya no parecen desactivadas.
- Tarjeta del panel: ahora se ve enseguida que se pulsó un botón – un pequeño indicador giratorio mientras trabaja; un ajuste cambiado con un toque se confirma brevemente (al escribir solo cambia la línea bajo los campos); «Imprimiendo …» se mantiene hasta que responde la impresora; si no hay nada nuevo para el carrito aparece un mensaje breve en lugar de una ventana vacía; una importación sin enlace, texto ni foto dice qué falta, y un texto de receta pegado demasiado corto dice que necesita al menos 150 caracteres; los días para los que la IA aún busca receta se vuelven a mirar cada 15 segundos.
- Para desarrolladores: dos pruebas que fallaban de vez en cuando ahora son fiables.

## 0.9.3 – comprar en comercios, modo cocina con preparaciones
- **Comprar en comercios (Alemania):** la ventana «Lista de la compra» puede poner las líneas abiertas de la lista de la compra de Home Assistant en la cesta de Picnic (integración oficial), pasarlas a una lista de tareas como Bring! o a un script elegido por un admin. Solo la cesta: Fooodie nunca pide ni paga. Por línea muestra encontrado / no encontrado / dudoso, marca pesos y volúmenes con «revisa la cantidad» y no envía una línea dos veces (un script que falla a medias puede dejar líneas que se envían de nuevo; ver el README). Solo pueden enviar las personas que pueden planificar; se configura en ⚙ Ajustes → Compra. Knuspr, REWE y Flink aparecen en gris hasta que exista una integración con acción de cesta. En el README están la guía de Picnic, un script de ejemplo y las notas sobre integraciones de terceros y privacidad.
- **Modo cocina:** un paso que usa algo preparado antes (marinada, salsa, masa …) muestra «Marinada · del paso 2»; un toque salta a ese paso. Las cantidades en los textos de los pasos siguen ahora las raciones – solo donde a la cantidad le sigue un ingrediente de la lista.
- Tarjeta del panel: la barra cabe en una columna estrecha del panel (compacta según el ancho de la tarjeta); «solo ver» está traducido.
- Integración (HACS): el diálogo de ajustes muestra la tarjeta de la versión instalada, no una antigua en caché; el aviso es más claro y las opciones largas ya no se cortan. El código propio de la integración está probado al 100 %.

## 0.9.2.11 – pequeñas correcciones de la tarjeta
- Tarjeta del panel: si el Ingress de Home Assistant no llega un momento a la app (502/503/504, p. ej. mientras se reinicia), la tarjeta espera 2 s y repite una consulta una vez en lugar de mostrar un error; los cambios nunca se repiten.
- Claves API: el texto de ayuda indica la dirección interna `http://<hostname>:8098/api/…` para llamadas desde Home Assistant, ya que el puerto directo está desactivado por defecto; «último uso» muestra un «nunca» traducido.

## 0.9.2.10 – avisos de las revisiones corregidos, cifrado más fuerte
- **Tarjeta del panel solo con la app:** el nuevo `fooodie-loader.js`, guardado una vez en `/config/www/` y añadido como recurso del panel, carga la tarjeta desde la app instalada a través de Ingress: sin integración, sin puerto directo, sin clave, y siempre coincide con la versión de la app (ver el README).
- **Tarjeta del panel sin claves de dispositivo:** la tarjeta habla ahora con Fooodie a través del Ingress de Home Assistant, como el usuario conectado – igual que la barra lateral. Sin confirmación del dispositivo, sin claves nuevas, las imágenes cargan directamente. Donde Ingress no está disponible (opción de tarjeta `ingress: false`), la tarjeta usa sus comandos REST como antes.
- **Claves de dispositivo retiradas:** las tarjetas del panel ya no confirman su dispositivo. La app ya no emite claves de dispositivo y borra todas las existentes al arrancar; la tarjeta borra la clave que tenía guardada. Las tarjetas que no pueden usar Ingress (opción de tarjeta `ingress: false`, o una tarjeta ya cargada que no puede renovar su sesión Ingress) necesitan una clave API en su `rest_command`, p. ej. una clave «Solo lectura» en `fooodie_get` (ver el README); las líneas `X-Fooodie-Key` se pueden quitar. Seguridad: la dirección de Home Assistant Core por sí sola ya no prueba nada – otras apps de la red del host la comparten. Sin clave API, una petición desde ahí solo lee lo que lee la red doméstica (página, imágenes, textos), y el estado para quien llama sin clave omite los nombres de la familia.
- Protección de red: las direcciones 6to4 (2002::/16) se rechazan del todo – adónde llega ese paquete lo decide un relé; una consulta vacía («…/r?») se envía tal cual; las direcciones propias del equipo se toman primero de sus interfaces, así una respuesta DNS colgada para su nombre ya no impide actualizarlas. Importación: las imágenes de los pasos solo se leen de la propia página de la receta, no de una página a la que pasó al desplazarse.
- Recetas: si las notas no se pudieron leer justo después de guardar un cambio, la tarjeta ya no conserva esa vista: al abrirla de nuevo, la receta se vuelve a leer con sus notas.
- Seguridad, protección de red: las direcciones IPv6 que hacen túnel a una IPv4 (NAT64, 6to4, compatibles con IPv4) se juzgan por la dirección interior, se rechaza site-local fec0::/10 y las direcciones propias del equipo (IPv4 y cada IPv6 de sus interfaces, consultadas de nuevo cada 5 minutos) cuentan como internas; mientras no se conoce ninguna, todas. El servicio gratuito de imágenes pasa por la misma comprobación y el navegador de importación no tiene SharedWorker.
- Seguridad, acceso: quien solo puede ver ya no llena la lista de la compra ni descuenta paquetes de la despensa (las automatizaciones conservan sus claves API); el límite de 200 MB para subidas solo vale para quien puede planificar; llenar la lista espera como mucho 5 s a uno en curso; un plazo para la primera línea y las cabeceras de una petición, como mucho 200 conexiones abiertas; una clave desconocida solo se frena mientras existan claves anteriores a 0.9.2, si no la tarjeta debe confirmarse de nuevo.
- Seguridad, IA: el texto de una receta importada ya no puede dirigir las respuestas de la IA para otras recetas. La clasificación de recetas y los filtros de IA envían las recetas como datos con un aviso claro y omiten títulos o ingredientes que se dirigen a la IA; solo las recetas del mismo sitio web comparten una petición. Las líneas de ingredientes para la lista de la compra se reescriben receta a receta y se recuerdan solo para esa receta; una reescritura que cambia la cantidad (un número de piezas, o la cantidad tras convertir la unidad) no se conserva.
- Ajustes: un nombre en «Puede planificar y votar» y a la vez en «Solo puede ver» ahora se rechaza al guardar (antes conservaba en silencio el voto) y se nombra en el registro al iniciar; antes ese guardado funcionaba. Mientras no se puede leer la lista de usuarios de Home Assistant, solo los administradores de la app pueden cambiar ajustes. Seguridad: con el asistente de voz apagado, sus peticiones se responden al momento, sin consultar nada a Home Assistant; con la despensa apagada, sus rutas – también el escaneo de códigos de barras – no existen (solo queda el resumen que la tarjeta pide al iniciar); la lista de importaciones es para administradores y una importación solo para quien la inició; la cabecera del servidor solo nombra la app; solo el cambio de una persona conocida recarga la vista de planificación de la TV.
- **Integración (HACS):** la integración tiene ahora su propio repositorio, [bannanenbaer/fooodie-integration](https://github.com/bannanenbaer/fooodie-integration) – el marketplace de Home Assistant no acepta un repositorio que también contenga una app. Se publica allí automáticamente con cada versión, con el mismo número y el `fooodie.zip` firmado. ¿La instalaste antes por HACS desde `bannanenbaer/fooodie`? En HACS quita ese repositorio personalizado (tus datos en `/config/fooodie` se quedan), añade `bannanenbaer/fooodie-integration` y vuelve a descargar Fooodie. La app no cambia.
- Alergias: las alergias comunes siguen ahora los 14 alérgenos del reglamento europeo de información alimentaria (más las listas de EE. UU. y Canadá) y reconocen sus ingredientes típicos en los seis idiomas: «marisco» también encuentra gambas y mejillones, «leche» también mantequilla y queso, «gluten» también espelta y cuscús, incluidas palabras compuestas. En caso de duda, Fooodie avisa. Nuevas opciones: altramuces y sulfitos. Un aviso dice claramente que Fooodie puede pasar por alto alérgenos y no asume ninguna responsabilidad; una comprobación semanal avisa si cambian las listas oficiales.
- Lista de la compra (integración Einkaufsliste): al renombrar una entrada se añade primero el nombre nuevo; si eso falla, la entrada antigua se queda en vez de desaparecer. Las entradas con guion como «Coca-Cola» vuelven a marcarse como hechas.
- Impresora: la impresora elegida se conserva tras reiniciar la app. Una dirección con `ipps://` ahora se rechaza con un mensaje claro en vez de imprimir sin cifrar; usa `ipp://` o solo la dirección.
- Importación: las secciones de preguntas y respuestas también se omiten en recetas en francés, español, italiano y neerlandés, y con títulos como «Preguntas frecuentes sobre la receta».
- Tarjeta del panel: la bienvenida que pregunta por alergias también aparece si solo has indicado cosas que no te gustan, y nunca tapa la votación deslizando, el modo cocina u otra ventana abierta. Si un `rest_command` perdió la cabecera de la clave (p. ej. al volver a un YAML antiguo), la tarjeta lo intenta de nuevo con la clave como antes en vez de mostrar un error.
- Modo cocina en iPhone: el título, el botón de cerrar y los botones de abajo ya no quedan bajo la barra de estado ni la barra de inicio en la app de Home Assistant.
- Seguridad, importación: Fooodie sigue ahora él mismo las redirecciones de una página de receta y comprueba cada paso; antes el navegador seguía solo todos los pasos tras el primero, así que una página podía desviar la importación a la red doméstica. Los enlaces cortos siguen funcionando; los scripts o datos de una página que redirigen no se cargan.
- Seguridad: una clave de dispositivo sin usar durante 90 días se rechaza por cualquier vía, no solo desde la tarjeta. Un dispositivo que se confirma de nuevo conserva su clave antigua hasta que la nueva está guardada.
- Integración de Home Assistant: una subida grande por persona a la vez, hasta que se ha procesado del todo.
- Para desarrolladores: los archivos de la versión se adjuntan antes de los SBOM de las imágenes, la comprobación de la imagen se detiene ante errores del registro en vez de suponer, una firma manual debe iniciarse desde la etiqueta de la versión; CONTRIBUTING y SECURITY aclarados.
- Las alergias y preferencias se cifran ahora con AES-256-GCM, que cualquier sistema puede leer, y quedan ligadas a la persona a la que pertenecen. Las entradas existentes se convierten una vez, la primera vez que se usan; la clave antigua se conserva como `preferences.key.old`. Las entradas de versiones de prueba de 0.9.2.9 (AES-256-GCM-SIV) se convierten donde el sistema puede leerlas; en un sistema sin GCM-SIV no se pueden leer y no se tienen en cuenta en los planes (el registro lo indica): vuelve a introducir esas alergias y preferencias.
- Las claves API y de dispositivo se guardan ahora como hashes Argon2id (64 MiB, sal aleatoria por clave; PBKDF2 con 600 000 iteraciones donde el sistema no ofrece Argon2id) en lugar de PBKDF2 con 200 000. Las claves existentes siguen funcionando y se convierten en cuanto un uso lo permite. Una excepción: hay que volver a crear las claves si el archivo de pimienta estaba dañado y tiene menos de 32 bytes (se sustituye y se conserva como `key_pepper.short`). Si la app no puede sustituir el archivo de pimienta dañado, lo indica en el registro: entonces repara ese almacenamiento (`/data` en la app, en la integración la carpeta `fooodie` del directorio de configuración de Home Assistant, normalmente `/config/fooodie`) y reinicia antes de volver a crear las claves.

## 0.9.2.8 – tema de Home Assistant en la barra lateral
- La página de Fooodie en la barra lateral ahora adopta tu tema de Home Assistant: colores, color de acento, fuente, esquinas y sombras de las tarjetas. Cambiar el tema o el modo claro/oscuro en Home Assistant se aplica al instante, sin recargar.
- Nuevo ajuste en ❓ Ayuda → Diseño: «Usar el tema de Home Assistant» (predeterminado) o «El propio de Fooodie». Se recuerda por persona, como el idioma. El diseño propio de Fooodie sigue el modo claro/oscuro del dispositivo.

## 0.9.2.7 – código más ordenado
- Para desarrolladores: las explicaciones largas del plan de comidas, el aprendizaje y el escáner de códigos de barras pasaron del código a docs/how-it-works.md; se eliminaron los comentarios que solo repetían el código. En el uso no cambia nada.

## 0.9.2.6 – pequeños errores encontrados por las pruebas
- Despensa: «va a la lista» sigue marcado después de recargar la página.
- 🖨 Imprimir / 📄 PDF: una imagen de receta que ya no cabe en la primera página ahora se imprime en la siguiente en lugar de omitirse.
- Un ingrediente con un número absurdamente largo ya no estropea el cálculo de las raciones; la línea se queda como está.
- Una línea con solo «#» en una lista de ingredientes importada ya no se convierte en un encabezado vacío.
- Todas las líneas de la app están ahora cubiertas por pruebas.

## 0.9.2.5 – comprobación de tipos
- Para desarrolladores: el código ahora se comprueba con mypy en la CI y antes de cada commit (prek); se han corregido algunas incoherencias encontradas. En el uso no cambia nada.

## 0.9.2.4 – gestión de errores más clara
- El trabajo en segundo plano (importaciones, imágenes, planes, recordatorios, asistente de voz) ahora escribe cada error inesperado con sus detalles en el registro en lugar de descartarlo en silencio, y sigue funcionando.
- Los mensajes de error conservan su motivo (p. ej. «No se pudo leer Mealie: 401 Unauthorized», «No se pudo encender la TV: …»).
- En la integración de Home Assistant, los errores de los servicios de Home Assistant se reconocen como tales: la IA de respaldo, las opciones de los ajustes y la comprobación de Mealie siguen como en la app.

## 0.9.2.3 – sin preguntas frecuentes en los pasos
- Las recetas importadas ya no toman como pasos las preguntas y respuestas de una página («¿Por qué se llama …?», «¿Cuánto se conserva?»). Las recetas guardadas antes conservan sus pasos; elimina esos pasos con ✏️ Editar.

## 0.9.2.2 – imprimir desde iPhone y iPad
- **🖨 Imprimir en una receta funciona en la app de Home Assistant en iPhone y iPad:** Fooodie imprime la hoja en la impresora de red – foto, ingredientes en las raciones elegidas, pasos con sus fotos. Los pasos largos se dividen como en el modo cocina y encima de cada paso aparece lo que necesita. En color y a doble cara si la impresora puede.
- **Elección de impresora:** sin impresora configurada, Fooodie busca en la red doméstica – una encontrada se usa y se guarda, varias: eliges una, ninguna: un aviso con el camino a los ajustes. Siempre ves «✓ Impreso» o un motivo claro.
- **📄 Guardar como PDF** en una receta: la misma hoja como archivo.
- La lista de la compra usa la misma elección de impresora y nunca imprime una hoja vacía. El puerto 9100 solo se usa si la dirección lo indica.

## 0.9.2.1 – subidas más limpias
- **Recetas subidas e importadas:** un ingrediente que la página o el escaneo reparte en dos líneas vuelve a ser una sola línea, y la publicidad tras un guion desaparece del título. Las recetas ya guardadas no cambian.
- **Los pasos largos** que contienen media receta se muestran como varios pasos más cortos (receta, modo cocina, voz); la receta guardada no cambia.
- La vista semanal ya no muestra «✨ Plan IA» dos veces junto a un plato.

## 0.9.2 – seguridad y pulido
- **Importante para tus automatizaciones:** llenar la lista de la compra y escanear códigos de barras requieren ahora una clave API (cabecera `X-Api-Key`); la dirección de Home Assistant sola ya no basta. Crea en ⚙ Ajustes → Claves API una clave con el nuevo permiso **«Solo compra»** y consulta el README («Tus propias automatizaciones»). Las tarjetas del panel y la barra lateral funcionan como antes.
- **Claves de dispositivo:** cada navegador o app recibe exactamente una clave con el nombre del dispositivo («Dispositivo: iPad (App)»); una clave válida se mantiene; una clave borrada en Fooodie se reemplaza en la siguiente confirmación. Si se vacía el almacenamiento del navegador, el dispositivo recibe una clave nueva; la anterior caduca tras 90 días sin uso (o bórrala en Claves API).
- **El modo cocina** mantiene la pantalla encendida aunque Home Assistant reordene el panel (en el iPad se apagaba).
- Las tarjetas ya no reciben errores que hacían que Home Assistant escribiera claves de dispositivo en su registro; las claves pueden ir en una cabecera (README).
- Muchas correcciones de una prueba completa y una revisión de seguridad: subidas, imágenes, impresora, búsquedas y límites más seguros; los ingredientes por paso ignoran notas y masas ya hechas; avisos semanales más claros, ajustes en cuatro grupos, fichas de recetas iguales.

## 0.9.1 – imprime tú mismo la lista de la compra
- **Impresora de red:** Fooodie imprime la lista de la compra por sí mismo, sin script de Home Assistant. En la configuración (🛒 Lista de la compra), «🔎 Buscar impresora» busca en la red de casa, o escribes la dirección IP de la impresora; «Imprimir una página de prueba» lo comprueba. Funciona con impresoras AirPrint/IPP (PDF) y con impresoras en el puerto 9100 (PostScript).
- El botón 🖨 Imprimir usa la impresora si hay una configurada; si no, el script de impresión como antes.

## 0.9.0.3 – correcciones
- Escanear un producto ya no marca entradas cortas ajenas («Ei» ya no coincide con «Weizenmehl»).
- Al renombrar un artículo escaneado en Einkaufsliste (HACS) se sustituye la entrada antigua en lugar de dejar ambas.
- **Novedades** vuelve a mostrar la versión más reciente (se omitían versiones de cuatro partes como 0.9.0.2).
- Los ajustes siguen mostrando tus listas de tareas aunque Home Assistant no responda a la consulta de servicios.
- Traducciones que faltaban añadidas.

## 0.9.0.2 – modo de cocina controlado por voz
- «Siguiente paso», «retroceder», «repetir el paso» y «terminar de cocinar» también controlan ahora la pantalla de cocina abierta, tanto en la app como en la integración HACS.

## 0.9.0.1 — Corrección de la compilación
- Corrección técnica de la compilación de la versión; sin cambios visibles en la aplicación.

## 0.9.0 – también como integración de Home Assistant (HACS), nuevos ajustes, bienvenida de alergias
- **También como integración a través de HACS** – para Home Assistant Container y Core, donde no hay apps. El mismo panel, tarjeta y funciones; la persona se toma del inicio de sesión de Home Assistant. Algunas cosas solo las hace la app (navegador de importación, reconocimiento de texto sin IA, almacenamiento en red, puerto directo); los ajustes lo indican. Usa la app o la integración, no ambas (la integración avisa si la app se ejecuta en el mismo Home Assistant).
- **Bienvenida de alergias:** la primera vez que una persona abre Fooodie, pregunta una vez por alergias e intolerancias (las comunes con un toque). Se recuerda por persona, así que no vuelve a aparecer en otro dispositivo; quien ya introdujo alergias no recibe la pregunta.
- **Los ajustes se ven igual en todas partes:** una ventana de tamaño fijo, etiqueta a la izquierda y control a la derecha, listas desplegables al estilo de Fooodie con soporte de teclado y lector de pantalla, botones −/＋ para números y horas. La TV, «encender la TV con» y el script de impresión se eligen por su nombre en Home Assistant. En pantallas anchas se ven todas las categorías a la vez.
- **Novedades:** tras una actualización, los administradores ven una vez lo que hay de nuevo, en su idioma. Se puede volver a abrir en ⚙ Ajustes → Herramientas → 📰 Novedades. El README y este registro de cambios están disponibles en los seis idiomas integrados.
- La importación de recetas y la vista previa de la compra vuelven a mostrar su progreso en tu idioma.
- Las listas desplegables abiertas (p. ej. la clasificación de recetas) usan los colores de tu tema de Home Assistant.
- Interno: la API pasó a `api.py`, compartida por la app y la integración; la demo en línea puede abrir los ajustes; Pillow 13 también en las pruebas de la integración. El comportamiento no cambia.

## 0.8.2 – las tarjetas del panel confirman su dispositivo sin token de inicio de sesión
- La tarjeta del panel ya no envía el token de inicio de sesión de Home Assistant del navegador. Envía un valor aleatorio de un solo uso (192 bits, válido un minuto, se usa una vez) con su llamada a `rest_command.fooodie_post`; Home Assistant registra qué persona con sesión iniciada hizo esa llamada al servicio, y Fooodie lo lee del evento `call_service` por su propia conexión con el Supervisor. Solo cuentan las llamadas directas de una persona (ni automatizaciones ni scripts, ni contexto padre). Sin el evento la tarjeta no se confirma: no hay alternativa. Fooodie ya no se conecta en absoluto a `homeassistant:8123`, así que ya no hay ninguna conexión con un certificado sin verificar.
- Pruebas: unas 190 pruebas nuevas para los endpoints HTTP (quién puede hacer qué: dispositivo confirmado, clave API, barra lateral, el propio Home Assistant), las tareas en segundo plano, el navegador de importación, los proveedores de IA, la lectura de PDF/fotos, el asistente de voz, las traducciones, la planificación, la despensa, los filtros, los ingredientes, la migración de datos, Mealie, los recordatorios y el cliente WebSocket de Home Assistant. Cobertura de pruebas 97,7 % de las líneas y 93,5 % de las ramas; la CI falla por debajo del 95 % / 85 %.
- Linter más estricto: ruff ahora también comprueba avisos de pycodestyle, bugbear, builtins, comprehensions y reglas de bandit (seguridad); todos los hallazgos corregidos (las excepciones se encadenan con `raise … from`, sin builtins ocultados, líneas más cortas). Las pocas excepciones intencionadas se explican en `ruff.toml`. El comportamiento no cambia.
- Construcción reproducible de la imagen: paquetes de Ubuntu de una instantánea fija del archivo (amd64), marcas de tiempo de `SOURCE_DATE_EPOCH`, sin rastros de construcción en la imagen. Un nuevo flujo de trabajo construye la imagen dos veces y comprueba que los digests sean iguales (docs/reproducible-build.md, incluidos los límites en aarch64). La app en sí no cambia.

## 0.8.1 – actualizaciones de seguridad
- Pillow 13.0.0 (corrige todas las vulnerabilidades conocidas de Pillow; la 12.x sigue afectada). Pillow 13 necesita Python 3.11 o superior, por lo que la app ahora se construye sobre la imagen de Playwright para Ubuntu 24.04 (Python 3.12) en lugar de 22.04 (Python 3.10). Playwright se queda en 1.65.3.

## 0.8.0 – todo en inglés
- **Importante: hay que volver a crear las claves API.** Las claves API y de dispositivo se guardan ahora como hashes PBKDF2 (200 000 iteraciones, pimienta aleatoria para toda la app en `/data/key_pepper`) en lugar de SHA-256. Los hashes antiguos no se pueden convertir: las claves API existentes se marcan como «no válida desde 0.8.0, vuelve a crearla» (un administrador crea otras nuevas en ⚙ Ajustes → Herramientas → Claves API y borra las entradas antiguas); las tarjetas del panel obtienen automáticamente una nueva clave de dispositivo mediante el inicio de sesión de Home Assistant.
- El código, los comentarios, los nombres de archivo, las tablas y columnas de la base de datos, los nombres de los ajustes, las rutas de la API y los campos JSON están ahora en inglés (p. ej. `essen.py` -> `server.py`, `karte.js` -> `card.js`, `rezepte` -> `recipes`, `waehler` -> `voters`, `/api/rezept/<id>` -> `/api/recipe/<id>`).
- Los datos existentes se trasladan en el primer arranque: la base de datos (queda una copia como `/data/fooodie.db.before-0.8.0`; no se borra nada), los ajustes (también los nombres antiguos de las opciones del Supervisor), las imágenes, las traducciones, la clave de cifrado, las frases del asistente de voz y las copias de seguridad en el almacenamiento en red. Las tarjetas del panel conservan su configuración (`groesse`, `tage` …) y los dispositivos siguen confirmados.
- `rest_command`: las variables se llaman ahora `path` y `data` (README). Los nombres antiguos `pfad` y `daten` siguen funcionando: la tarjeta y el asistente de voz envían ambos.
- La automatización del asistente de voz se vuelve a escribir en cada arranque mientras el asistente de voz esté activado.
- Los scripts y automatizaciones con las rutas antiguas de la API para códigos de barras, la lista de la compra y la importación por lotes siguen funcionando.
- Los días de la semana se guardan como Mon … Sun.

## 0.7.0 – proveedores de IA, servidor de imágenes propio, ajustes solo en la app, seguridad
- Asistente de voz (Ajustes → Idioma → Asistente de voz): Fooodie crea por sí mismo la automatización «Fooodie – voice assistant» en Home Assistant y responde en el idioma en que hablas: inglés, alemán, español, francés, neerlandés e italiano integrados; para los idiomas traducidos por IA, la IA escribe las frases y las palabras de los días (comprobadas antes de usarlas). «¿Qué hay de cenar hoy/el viernes?», «Léeme el plan de comidas», «¿Qué necesito para la lasaña?», cocinar por voz («inicia el modo cocina», «siguiente paso», «paso atrás», «repite el paso»), «Añade los ingredientes de mañana a la lista de la compra», «¿Nos queda arroz?», «Planifica lasaña para el sábado», «El viernes quiero otra cosa», «Voto a favor/en contra de …». Un altavoz cuenta como el hogar (puede proponer, cambiar y llenar la lista de la compra, nunca vota); votar solo cuando Home Assistant conoce a la persona. Fooodie lee la persona de la propia ejecución de la automatización y solo responde a peticiones que vienen de una ejecución real.
- Las tarjetas del panel confirman el dispositivo por sí mismas con el inicio de sesión de Home Assistant (Home Assistant le dice a Fooodie de quién es la sesión; no se guarda, los intentos fallidos se ralentizan): nadie tiene que abrir antes la barra lateral.
- 🌐 Traducir una receta a tu idioma (editor de recetas; las recetas importadas o mostradas en otro idioma lo ofrecen). La IA rellena título, ingredientes y pasos; no se guarda nada hasta que pulsas Guardar. Las cantidades y el número de líneas deben seguir iguales.
- El botón de idioma muestra el idioma actual y abre una lista de todos los idiomas.
- Los ajustes están solo en Fooodie (⚙), ya no duplicados en Home Assistant (Apps → Fooodie → Configuración). En el primer arranque se adoptan todos los valores anteriores (incluidas las claves).
- Proveedores de IA como lista: Ollama, Google Gemini, Anthropic Claude, OpenAI y cualquier servicio compatible con OpenAI (OpenRouter, LM Studio, LocalAI …), cada uno con dirección/modelo/clave; el orden es el orden en que se consultan. Las claves no se vuelven a mostrar. La IA ya configurada en Home Assistant aparece con una indicación de cuáles se encontraron.
- Imágenes con IA: IA de imágenes en Home Assistant, un proveedor de IA (OpenAI, Gemini), tu propio servidor de imágenes (Automatic1111/Forge, Fooocus-API o compatible con OpenAI) o el servicio gratuito Pollinations.
- Votar, valorar y proponer desde una tarjeta del panel solo como persona confirmada (abrir Fooodie una vez en la barra lateral confirma el dispositivo). Los días fijos solo los pueden mover los administradores. El navegador de importación se ejecuta sin derechos de root en su propio proceso. CORS solo para el propio Home Assistant, límites de tamaño antes de leer, subidas eliminadas tras la importación, títulos de recetas de la web sin enlaces en las notificaciones, biblioteca de códigos de barras con comprobación de integridad.
- Cambios solo como persona confirmada (barra lateral, clave API o dispositivo confirmado): un nombre enviado ya no cuenta en ningún sitio. Sin persona, Home Assistant solo puede llenar/ordenar la lista de la compra y registrar códigos de barras (automatizaciones). Con «solo registrados», las tarjetas del panel en dispositivos no confirmados muestran solo el plan y la votación. La barra lateral ahora está abierta a todos los usuarios (los ajustes siguen en manos de los administradores de Home Assistant), para que cada uno pueda confirmar su dispositivo. Las claves API actúan solo como la persona que las crea.
- Importación e imágenes: cada redirección se comprueba y solo se conecta la dirección comprobada (nada de la red doméstica, ni siquiera mediante un nombre redirigido), sin WebSockets en el navegador de importación, imágenes decodificadas a tamaño reducido, PDF limitados y todos los archivos temporales eliminados. En el puerto directo solo nombres de servidor propios y JSON de la propia página.
- Límites contra la sobrecarga: cantidades, fechas, longitudes de listas, subidas grandes simultáneas, subidas en espera; Mealie solo en su propio servidor.
- La traducción se hace en lotes más pequeños y usa primero la IA de Home Assistant.
- Español, francés, neerlandés e italiano están integrados (sprachen/*.json, funcionan sin IA; tienen prioridad sobre una ejecución de IA, y las correcciones del editor de traducciones van por encima). El ajuste de idioma los ofrece directamente.
- Cada traducción se comprueba (marcadores de posición y emoji conservados, nada en inglés, escritura correcta, tuteo, saltos de línea, longitud): una ejecución de IA solo acepta los textos que pasan y vuelve a preguntar por el resto; el editor de traducciones muestra las indicaciones con un filtro y «✨ Volver a traducir los textos marcados». Herramienta para los idiomas integrados: `werkzeuge/sprachen.py` (comprobar, rellenar huecos con una IA o a mano), que también se ejecuta en GitHub en cada push.
- Lista de la compra en español, francés, neerlandés e italiano: se entienden y suman ingredientes, unidades («2 cucharadas», «3 gousses», «1 blik», «2 spicchi») y plurales; unidades, envases y secciones de la tienda se escriben en ese idioma (antes salían en inglés). La IA reescribe las líneas en otro idioma al idioma de la lista.
- Texto de recordatorio corregido: «1 dish» / «3 dishes» (ponía «dishen»).
- Restos de alemán corregidos: nombres de los días y «zweimal Fleisch» en las indicaciones del plan, «zuletzt» en las tarjetas de recetas; los chips de filtro cambian de idioma al instante.
- Traducciones: se conservan los espacios y saltos de línea de los bordes (ya no hay palabras pegadas), la IA siempre tutea y usa los mismos términos clave (traducidos una vez y entregados a cada lote); «🔄 Traducir todo de nuevo» conserva los textos editados a mano.
- IA en Home Assistant: una sobrecarga breve o un límite por minuto la pausa durante un minuto (no una hora); las tareas urgentes la esperan en lugar de recurrir a un modelo local lento.
- Las páginas que bloquean con HTTP 402 (p. ej. Allrecipes) ahora lo dicen en lugar de «página no encontrada».

## 0.6.0 – configuración, idiomas, lista de la compra internacional
- Primer arranque: una configuración guiada para los administradores de Home Assistant: personas (de Home Assistant), IA (con prueba), lista de la compra (cualquier lista de tareas), recetas (Mealie, marcador), almacenamiento en red, idioma. Se puede repetir en Ajustes → Herramientas.
- Ajustes en categorías (Personas, Planificación, Votación, Recordatorios, Compra, IA, Importación, Idioma, Almacenamiento y seguridad, Herramientas), guardados al instante. Solo los administradores de Home Assistant pueden abrirlos (comprobado con Home Assistant).
- Cualquier idioma: la IA conectada traduce Fooodie al idioma de Home Assistant; un editor integrado corrige textos sueltos (se conservan al volver a traducir). El botón EN/DE también recorre los idiomas traducidos.
- La lista de la compra entiende inglés: unidades (lb, oz, tbsp, tsp, cup, clove, can, tin, bunch …), plurales, sinónimos (cilantro = coriander, beef mince = ground beef …), nombres y secciones en inglés, «1 can chopped tomatoes (400 g each)». La IA reescribe una vez las líneas en otros idiomas y después se suman.
- El marcador pasó de la ventana de importación a Ajustes → Importación y a la configuración.
- Una lista de recetas vacía muestra una bienvenida en lugar de «No se encontró nada»; la búsqueda web ofrece sitios de recetas en inglés en lugar de tiendas alemanas.

## 0.5.0 – actividades, imágenes con IA, nuevo logotipo
- Actividades: días sin cocinar como «🍲 Sobras» y «🍽️ Comer fuera» están integrados. Se pueden cambiar y ampliar en los ajustes (nombre, icono), con la frecuencia con que la IA puede planificarlos (nunca, aprox. una vez al mes, cada 2 semanas, 1–3 veces por semana) y los días de la semana permitidos. El plan de IA los reparte, nunca dos seguidos; al proponer están a un toque. Se adoptan las recetas existentes llamadas «Leftovers»/«Reste». Las actividades nunca van a la lista de la compra.
- ✨ Imagen con IA en un clic para recetas sin foto: mediante una IA capaz de generar imágenes en Home Assistant o el servicio gratuito Pollinations (recibe solo el nombre del plato y los ingredientes principales). Ajustes → Funciones → Imágenes con IA.
- Nuevo logotipo e icono de la app.
- Diseño: chips de estado sobre la foto más legibles, campo de enlace de importación sin indicación cortada, flechas con etiqueta, zonas táctiles más grandes en el móvil.

## 0.4.0 – ajustes más sencillos
- Móviles para recordatorios: se listan los móviles con la app de Home Assistant; basta con elegir una persona para cada uno.
- «Descargar almacenamiento» (antes NAS): elige de una lista un almacenamiento en red configurado en Home Assistant.
- Sección de IA: dirección y modelo de Ollama (elegido de una lista en cuanto Ollama responde), claves de Gemini y Claude (no se vuelven a mostrar) y «IA de Home Assistant»: elige una IA configurada en HA (Google, OpenAI, Claude, Ollama …); Fooodie la usa a través de HA y nunca ve las claves.
- Escribir una receta: un campo por ingrediente (Intro añade el siguiente, ✕ lo quita, pegar varias líneas las separa); indicaciones para los pasos.
- Importación desde páginas sin datos de receta: los anuncios, las preguntas frecuentes, las notas de tienda, los enlaces a otras recetas y las historias ya no se toman como pasos.

## 0.3.1
- «Hoy» en la tarjeta grande y en el panel del día aparecía en vertical – corregido, en pantalla ancha y en el móvil.

## 0.3.0 – cambio desde Mealie
- Ajustes → «Cambiar desde Mealie»: copia todas las recetas (ingredientes, pasos, raciones, tiempo, imagen, origen) de una vez. Con la integración de Mealie en Home Assistant no hay que introducir nada; si no, la dirección de Mealie y un token API (usado solo para esta ejecución, nunca guardado). Repetirlo omite las recetas ya copiadas; Mealie no cambia.

## 0.2.0 – Fooodie
- La app se llama ahora **Fooodie** (slug `fooodie`, tarjeta `custom:fooodie-card`).
- Botón EN/DE en la barra de herramientas: cambia el idioma al instante, sin guardar ni recargar; se recuerda por persona. La opción de idioma de los ajustes también se aplica al instante.

## 0.1.2 – menús
- Planifica un menú completo por día: «＋ Entrante», «＋ Guarnición», «＋ Postre» debajo del plato: una receta (primero las que encajan) o texto libre («arroz»). Un entrante y un postre por día, guarniciones ilimitadas; se muestran en pequeño en la lista semanal.
- La lista de la compra incluye los ingredientes de los platos; los platos añadidos después también entran en la lista la próxima vez.
- Los botones de administración solo aparecen en la barra lateral (las acciones de administración necesitan una persona verificada).

## 0.1.1 – correcciones de seguridad
- Acciones de administración solo con una persona verificada (barra lateral mediante Ingress o una clave API); un nombre enviado por la tarjeta del panel no basta.
- Navegador de importación: Chromium actual (Playwright 1.65.2), sin acceso a direcciones de la red local, sin credenciales en su entorno. Imágenes solo de direcciones http(s) públicas, como máximo 15 MB / 40 megapíxeles.
- Límites contra la denegación de servicio: como máximo 31 días por plan/plan de IA/votación/compra, límites de tamaño de receta, comparación de pasos más rápida, límite de tamaño de las peticiones, como máximo 3 vistas previas de compra a la vez; las importaciones que fallaron no se reintentan tras un reinicio.
- Comprobación de tipos al guardar recetas, imágenes temporales de PDF eliminadas, marcador interno de archivo en el texto de la receta rechazado.

## 0.1.0
- Primera versión pública: inglés por defecto, alemán seleccionable (sigue el idioma del usuario de Home Assistant).
- Plan de comidas con votación, plan de IA con reglas de variedad, importación de recetas (enlace, texto, foto/PDF, marcador), modo cocina, lista de la compra, despensa opcional con escaneo de códigos de barras, valoraciones, alergias/preferencias cifradas, recordatorios.
