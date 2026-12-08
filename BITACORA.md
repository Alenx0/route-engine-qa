# Bitácora QA – Alejandro Núñez

*Portafolio de QA sobre Route Engine, un ERP multi-tenant de logística que uso como sistema bajo prueba. Inicio: lunes 2 de noviembre de 2026.*

## Panel de estado

> **Estado al 8 de diciembre de 2026:** 3 de 5 bugs corregidos y verificados, 19 casos de login ejecutados y 2 ciclos de prueba registrados en Zephyr. Sprint 2 con sus 3 tickets en Done, pendiente de cerrar.

### Bugs

| Bug | Qué pasa | Severidad / Prioridad | Jira | Estado |
|---|---|---|---|---|
| BUG-002 | El login tarda distinto según si el usuario existe | Media / Baja | SCRUM-6 | **Corregido y verificado** |
| BUG-003 | El correo de contacto choca con el usuario de otra cuenta | Media / Media | SCRUM-7 | **Corregido y verificado** |
| BUG-004 | Una clave de más de 72 bytes da error 500 en el login | Media / Media | SCRUM-5 | **Corregido y verificado** |
| BUG-005 | El registro dice que envió el correo aunque falló | Baja / Media | SCRUM-8 | **Abierto** (backlog) |
| BUG-006 | Con un token alterado el dashboard no redirige al login | Baja / Baja | SCRUM-9 | **Abierto** (backlog) |

### Sprints

| Sprint | Fechas | Estado |
|---|---|---|
| Sprint 1 - QA | 10 al 24 de noviembre | **Completado** el 1 de diciembre |
| Sprint 2 - QA | 1 al 15 de diciembre | **En curso:** 3 de 3 tickets en Done, falta cerrarlo |
| Sprint 3 | Por definir | **Por planificar** |

### Ciclos de prueba en Zephyr

| Ciclo | Casos | Resultado |
|---|---|---|
| Ciclo 1 - Login (Sprint 1), SCRUM-R1 | 19 | **16 pasaron**, 3 fallaron |
| Ciclo 2 - Regresión Sprint 2, SCRUM-R2 | 5 | **5 pasaron** |

### Herramientas

| Gestión | Automatización y pruebas | Código |
|---|---|---|
| Jira, Confluence y Zephyr | Postman, pytest, Playwright y k6 | GitHub (`route-engine-qa`) |

## Cómo leer esta bitácora

Cada entrada tiene fecha y el mismo formato:

- **Qué hice:** la actividad concreta.
- **Qué aprendí:** el concepto o el error que me dejó.
- **Evidencia:** el archivo, el bug o el resultado que lo respalda en el repositorio público `route-engine-qa`.

**Regla:** solo se anota lo que hice de verdad. Lo que viene de cursos se marca como curso, y lo que aún no hago queda en pendientes.

## Plan inicial

Inmersión de 7 días desde el lunes 2 de noviembre: pensar como QA, técnicas de diseño de casos, Postman, pytest, Playwright, CI/Jira/k6 con nociones de seguridad, y simulacro de entrevista con portafolio. Rutina diaria: explicación, práctica y un bug o caso nuevo.

## Registro diario

### 2 y 3 de noviembre: pensar como QA y primeros casos de login

- **Qué hice:** armé el repositorio público con carpetas numeradas (plan, casos, bugs, Postman, E2E, API, carga, seguridad), un tablero "Sprint 1 - Login" con sus issues, diseñé los primeros 16 casos de prueba del login y ejecuté los primeros. Documenté BUG-002, BUG-003 y BUG-004.
- **Qué aprendí:**
  - El resultado esperado se define contra el requisito o el código, no contra la intuición.
  - Subí por error un archivo de notas locales al repositorio; lo saqué con `git rm --cached` y verifiqué el `.gitignore` con `git check-ignore`. Ahora reviso qué voy a subir antes de cada commit.
- **Evidencia:** `02-casos-de-prueba/CP-login.md`, `03-bugs/BUG-002.md`, `BUG-003.md` y `BUG-004.md`.

### 4 de noviembre: permisos por rol, BUG-005 y BUG-006, plan y retro

- **Qué hice:** probé que conductor, bodeguero y operario no accedan a rutas de administrador. Documenté BUG-005 y BUG-006, armé el plan de pruebas, la retrospectiva del Sprint 1 y la clasificación de bugs por severidad y prioridad, y creé la colección de Postman con variables de entorno.
- **Qué aprendí:**
  - Un 403 del servidor demuestra que el sistema protege aunque la pantalla se equivoque.
  - Lo que es una decisión de diseño no es un bug: lo anoto como dato, no como defecto.
  - Severidad es el daño técnico; prioridad es la urgencia para el negocio. Clasificación final: BUG-002 Media/Baja, BUG-003 Media/Media, BUG-004 Media/Media, BUG-005 Baja/Media, BUG-006 Baja/Baja.
- **Evidencia:** `01-plan-de-pruebas/retro-sprint-1.md`, `clasificacion-bugs.md`, `03-bugs/` y `04-postman/`.

### 5 de noviembre: pytest sobre la API del login

- **Qué hice:** automaticé pruebas con pytest: contraseñas de 1, 71 y 72 bytes esperan 401; las de 73, 100 y 1000 quedan como `xfail` estricto. El login de administrador se prueba con una variable de entorno y se omite si no existe.
- **Qué aprendí:** un `xfail` documenta un bug conocido y avisa cuando alguien lo corrige; probar el límite justo (71, 72, 73) fue lo que me llevó a encontrar BUG-004.
- **Evidencia:** `06-api-pytest/test_login.py`.

### 7 y 8 de noviembre: pruebas de carga con k6

- **Qué hice:** escribí escenarios k6 (baseline, pending-counts, rampa de 20 usuarios virtuales y variantes por ruta) y un script para crear y borrar servicios de prueba (`seed_servicios.py`).
- **Qué aprendí:**
  - Medí el login en ~285 ms de mediana (por el costo de bcrypt) y el dashboard con 500 servicios en una mediana de 433 ms y p95 de 1,03 s; una causa probable es que suma los datos en Python en vez de en SQL.
  - Una variable de entorno que dejé fija en la terminal mantuvo el límite de intentos apagado y distorsionó resultados. Ahora verifico el ambiente antes de interpretar una medición.
  - Esto fue una prueba de carga, no de estrés: nunca llevé el sistema al quiebre.
- **Evidencia:** `07-carga-k6/` y `resultados.md`.

### 8 de noviembre: Playwright y BUG-006

- **Qué hice:** automaticé con Playwright el caso de BUG-006 (token alterado): el test se marca como fallo esperado con `test.fail` y se omite si falta la contraseña de administrador.
- **Qué aprendí:**
  - Mi primer selector dependía del texto de un placeholder y falló; lo reemplacé por roles accesibles generados con Codegen.
  - El instalador agregó un flujo de GitHub Actions que no había pedido; lo quité antes del commit. Reviso lo que agregan las herramientas.
- **Evidencia:** `05-e2e-playwright/bug006.spec.js`.

### 10 de noviembre: gestión en Jira

- **Qué hice:** creé el espacio "Route Engine QA" y el "Sprint 1 - QA", y cargué BUG-004 como SCRUM-5.
- **Qué aprendí:** el plan gratuito no tiene tipo Bug; usé Tarea con la etiqueta `bug`. Cuando no sé cómo se ve una pantalla, lo digo en vez de adivinar el menú.
- **Evidencia:** tablero del Sprint 1 - QA.

### 12 de noviembre: guía de estudio

- **Qué hice:** armé una guía de 31 preguntas de entrevista QA, cada una con respuesta corta y un ejemplo de mi propio proyecto.
- **Qué aprendí:** los tipos de prueba se ordenan por nivel, tipo y visibilidad del código; severidad y prioridad no son lo mismo.
- **Evidencia:** guía de estudio QA.

### 17 de noviembre: técnicas de diseño, SQL y Gherkin

- **Qué hice:** simulacro sobre retest, regresión y smoke; valores límite y partición de equivalencia; consultas SQL (`WHERE`, `GROUP BY`, `JOIN`, `LEFT JOIN`) y un escenario Gherkin de BUG-004.
- **Qué aprendí:** describir mis herramientas con lo que realmente hice; un escenario Gherkin debe tener un solo resultado esperado; antes de un `DELETE` se corre el mismo `WHERE` como `SELECT`.
- **Evidencia:** escenario de BUG-004 y consultas del simulacro.

### 19 de noviembre: mapa del mercado junior

- **Qué hice:** revisé avisos de QA junior en Chile y comparé uno completo contra mi perfil.
- **Qué aprendí:** piden una herramienta de automatización, SQL, API/Postman y Jira; me faltan Confluence, gestión de casos (Zephyr o Xray) y CI/CD.
- **Evidencia:** lista de brechas que alimenta el plan de trabajo.

### 24 de noviembre: preguntas de proceso y criterio

- **Qué hice:** respondí sobre el rol de QA en Scrum, criterios de salida, requisitos ambiguos, un bug crítico antes de un lanzamiento, plan de pruebas, riesgo, pruebas exploratorias y pruebas de seguridad de un login.
- **Qué aprendí:** no se prueba todo, se prioriza por riesgo (probabilidad por impacto); un requisito que no se puede medir no se puede probar; QA da la información y el PO decide la salida.
- **Evidencia:** respuestas del banco de preguntas.

### 25 de noviembre: API y planning del Sprint 2

- **Qué hice:** repasé códigos de estado HTTP, métodos y CRUD, y cómo probar con Postman. Hice la planning del Sprint 2 con el objetivo "login seguro y consistente" y compromiso con BUG-004, BUG-002 y BUG-003.
- **Qué aprendí:** un 500 ante una entrada inválida casi siempre es un bug; la decisión del PO para BUG-004 es responder 401 con "credenciales inválidas"; cada bug se arregla de a uno, con su retest y su regresión.
- **Evidencia:** sprint backlog y Definición de Terminado del Sprint 2.

### 26 al 28 de noviembre: pruebas de unidad, integración y regresión en el backend

- **Qué hice:** corregí defectos con el método rojo, arreglo y verde (la prueba falla primero y muestra el bug) y amplié la suite del backend. En la última corrida completa pasaron 252 pruebas, desde 103 de la sesión anterior.
- **Qué aprendí:**
  - Cinco escenarios BDD llevaban rotos desde el 6 de octubre sin que se notara, porque las pruebas se corrían por archivo y no la suite completa. Ahora corro la suite entera.
  - Una prueba que nunca vi fallar antes del arreglo no demuestra nada; anoto cuáles me faltan por ver en rojo.
  - Los mensajes de error internos no deben llegar al usuario, porque pueden filtrar datos.
  - Un servicio que acepta datos de otra empresa es un fallo de aislamiento entre clientes.
- **Evidencia:** suite de pruebas del backend (en el repositorio del sistema, no en este).

### 28 al 30 de noviembre: bugs cargados en Jira como tickets

- **Qué hice:** cargué los bugs en Jira como tareas con la etiqueta `bug`, cada una con severidad, prioridad, pasos, esperado, obtenido y evidencia: BUG-002 como SCRUM-6, BUG-003 como SCRUM-7, BUG-005 como SCRUM-8 y BUG-006 como SCRUM-9 (BUG-004 ya era SCRUM-5). Dejé en el ticket de BUG-003 una decisión pendiente del PO: aceptar el correo de contacto en el login o impedir la colisión.
- **Qué aprendí:**
  - El traspaso entre QA y desarrollo se hace por el ticket: descripción completa y comentarios con prefijo `[QA]`, `[DEV]` o `[PO]`.
  - Prioridad en Jira no es lo mismo que severidad: QA propone, el PO decide.
- **Evidencia:** tablero y backlog de "Route Engine QA" en Jira.

### 1 de diciembre: Sprint 2 y corrección de BUG-004

- **Qué hice:**
  - Cerré el Sprint 1 - QA y moví lo no terminado (SCRUM-5) al sprint siguiente. Creé la retrospectiva del Sprint 1 en Confluence (doc en vivo), vinculada al sprint en Jira.
  - Dejé el Sprint 2 - QA con nombre, fechas (1 al 15 de diciembre) y objetivo "login seguro y consistente". Comprometí SCRUM-5 (BUG-004), SCRUM-6 (BUG-002) y SCRUM-7 (BUG-003); BUG-005 y BUG-006 quedaron en el backlog. Inicié el sprint.
  - Pasé BUG-004 al desarrollo con un ticket de traspaso: pasos, esperado (401 "Credenciales inválidas", decisión del PO), método rojo, arreglo y verde, y alcance acotado a ese bug. Entregó el commit `ab6c695` con 7 pruebas nuevas y la suite completa en 259 passed (antes 252).
  - Como QA hice el retest y la regresión. Retest en Postman: 401 con "Credenciales inválidas" y los 2 tests en verde. Regresión con pytest: claves de 1, 71 y 72 bytes y clave incorrecta siguen en 401, y el login de administrador con clave correcta responde 200. Quité la marca `xfail` de las pruebas de 73, 100 y 1000 bytes y agregué la verificación del mensaje: 7 passed.
- **Qué aprendí:**
  - Antes de un retest se verifica el ambiente: confirmé el commit y reinicié el servidor para que corriera el código nuevo.
  - Un `xfail` estricto avisa solo cuando el bug se corrige (`XPASS(strict)`); al corregirse hay que quitar la marca.
  - Un `ModuleNotFoundError` por falta de `requests` fue un problema del ambiente de pruebas, no un bug del sistema.
  - La clave de administrador se define solo en la terminal para esa corrida y se borra al terminar; no se escribe en archivos.
  - La primera medición tras reiniciar (577 ms) fue calentamiento; la segunda dio ~15 ms, porque el arreglo rechaza la clave larga antes de bcrypt (~285 ms). Es una hipótesis sin confirmar y queda anotada para BUG-002.
  - El desarrollo propuso tres posibles bugs nuevos (cambio de contraseña, clave que no es texto, y registro y reseteo con clave larga). Son hipótesis sin reproducir y no se crean tickets hasta confirmarlos.
- **Evidencia:** `06-api-pytest/test_login.py`, SCRUM-5 en Jira, retrospectiva del Sprint 1 en Confluence.

### 1 de diciembre: BUG-003 (SCRUM-7), de la decisión del PO a la prevención

- **Qué hice:**
  - Recomendé una regla de login y el PO la corrigió con una regla de negocio que no estaba en el ticket: el usuario padre entra con su usuario o con su correo de contacto, los hijos entran por su nombre de usuario, y el correo de contacto solo sirve si identifica a una única cuenta. Dejé la decisión corregida como comentario `[PO]` en el ticket, sin borrar la anterior.
  - El desarrollo entregó primero un arreglo que quitaba por completo el contacto como vía de entrada (`ebd8d05`), lo corrigió según la decisión (`81aa6ba`) y luego agregó la prevención en el origen (`889af8e`): el registro, la creación de conductores y el acceso de empleados rechazan un correo que choque con el usuario o el contacto de otra cuenta, sin distinguir mayúsculas. Reportó 12 pruebas nuevas y la suite en 278 passed.
  - Mantuve abierto el ticket hasta tener la prevención, porque la regla de login sola no impedía crear la colisión.
  - Retest en local sobre `889af8e`: un correo de contacto único entra a su cuenta (200); registrar una empresa con un contacto igual al usuario de otra cuenta responde 409 y no crea nada, también en mayúsculas y con un contacto ya usado; crear un conductor con un usuario igual al contacto de otra cuenta responde 409 y no lo crea; un usuario hijo entra por su nombre de usuario (200). Regresión con pytest en `06-api-pytest`: 8 passed.
- **Qué aprendí:**
  - Repetir los pasos originales de un bug puede no servir: tras la prevención la colisión ya no se puede recrear desde la aplicación. Lo documenté como cubierto solo por las pruebas del desarrollo, que yo no verifiqué.
  - Un arreglo puede pasarse del alcance; revisé el primer commit contra la decisión y se corrigió.
  - Si una regla de negocio nueva contradice mi recomendación, se anota en el ticket y manda la del PO.
  - Candidatos a ticket sin abrir: el comando `create-superadmin` no pasa por la validación, el conductor se guarda sin normalizar y el usuario de acceso distingue mayúsculas.
- **Evidencia:** SCRUM-7 en Jira con los comentarios `[PO]`, `[DEV]` y `[QA]`.

### 2 de diciembre: BUG-002 (SCRUM-6), login con tiempo constante

- **Qué hice:**
  - Definí como PO un criterio medible: con 30 intentos por caso, la diferencia entre las medianas de "usuario inexistente" y "usuario existente con clave incorrecta" debe ser menor a 30 ms, también para claves de más de 72 bytes.
  - El desarrollo entregó el commit `71d53fa`: el login siempre ejecuta una comparación bcrypt y, si no hay cuenta, la hace contra un hash falso del mismo costo. Sus pruebas verifican con un espía que esa comparación se llama, así que no dependen del reloj. Reportó 285 passed.
  - Como QA escribí `06-api-pytest/medir_tiempos_login.py` y medí 30 intentos por caso, intercalados, con el límite de intentos desactivado solo en la terminal de la medición. Medianas: usuario inexistente 277 ms, existente con clave incorrecta 282 ms, existente con clave de 100 bytes 277 ms, inexistente con clave de 100 bytes 284 ms. Diferencias de 5, 5 y 2 ms; todas las respuestas fueron 401. Antes del arreglo eran ~28 ms contra ~313 ms.
  - Regresión con pytest (8 passed), login por contacto único (200) y login de un usuario hijo (200).
- **Qué aprendí:**
  - Un espía prueba que se llama a bcrypt, no cuánto tarda cada camino; los tiempos reales los mide QA.
  - Intercalar los casos y descartar una ronda de calentamiento evita que el ruido favorezca a uno.
  - La variable que apaga el límite de intentos se define solo en la ventana de la medición y no en un archivo de configuración; al cerrarla vuelve a quedar activa.
  - No se pudo medir el contacto ambiguo, porque la prevención de BUG-003 impide recrearlo.
- **Evidencia:** `06-api-pytest/medir_tiempos_login.py` y SCRUM-6 en Jira. Con esto SCRUM-5, SCRUM-6 y SCRUM-7 quedaron en Done.

### 8 de diciembre: Confluence y Zephyr

- **Qué hice:**
  - Creé el espacio "Route Engine QA" en Confluence con las páginas "Bugs y clasificación", "Casos de prueba - Login" y "Reportes de bugs" (BUG-002 a BUG-006). Pegué desde la vista previa de Markdown de VS Code, porque pegar el texto plano deja un bloque de código.
  - Redacté la versión 1.0 del plan de pruebas, con alcance, enfoque, roles, ambiente, cronograma, criterios de entrada y salida, riesgos y entregables, solo con lo que hice.
  - En Zephyr importé los 19 casos del login desde un CSV generado a partir de `CP-login.md`, con carpeta, prioridad, pasos y resultado esperado.
  - Registré el Ciclo 1 (SCRUM-R1) con los 19 casos de la primera ejecución: 16 pasaron y 3 fallaron (CP-LOGIN-003, 009 y 014), cada fallo enlazado a su bug (SCRUM-6, SCRUM-5 y SCRUM-9). Aclaré en la descripción del ciclo que se ejecutó en noviembre y se registró el 8 de diciembre.
  - Registré el Ciclo 2 (SCRUM-R2), una regresión de solo 5 casos re-ejecutados tras las correcciones (CP-LOGIN-001, 002, 003, 008 y 009), todos Passed, con la evidencia y el bug enlazado en cada uno.
- **Qué aprendí:**
  - Zephyr no ejecuta pruebas: guarda los casos, organiza los ciclos, registra resultados, enlaza defectos y arma informes. Las pruebas las corro con Postman, pytest, Playwright, k6 o a mano.
  - "Definir todos abajo para" cambia las filas de abajo y no la propia, y el estado de los pasos determina el del caso.
  - El informe de puntuación por ciclo parece contar la última ejecución de cada caso: muestra 14 casos en el Ciclo 1 y 5 en el Ciclo 2. Es una hipótesis sin confirmar, y el estado final que muestra es 18 casos Passed y 1 Failed, con 3 bugs cerrados y 1 abierto.
  - Los resultados de una herramienta de gestión valen por la evidencia que traen; un "Pass" sin explicación no sirve.
- **Evidencia:** ciclos SCRUM-R1 y SCRUM-R2 en Zephyr y el espacio de Confluence.

## Resumen de hallazgos

- **BUG-004 · corregido:** una contraseña de más de 72 bytes devuelve error 500 en vez de 401. Corregido y verificado en local el 1 de diciembre (retest y regresión aprobados).
- **BUG-002 · corregido:** el login tarda distinto (~28 ms contra ~313 ms) según si el usuario existe, lo que permite saberlo. Corregido y verificado en local el 2 de diciembre: diferencia de medianas de 2 a 5 ms, con un criterio de menos de 30 ms.
- **BUG-003 · corregido:** un correo de contacto choca con el correo de otra cuenta por el orden de búsqueda. Corregido con una regla de login determinista y prevención en el registro, los conductores y los empleados; verificado en local el 1 de diciembre.
- **BUG-005 · abierto:** el registro dice que se envió un correo de verificación aunque el envío falló.
- **BUG-006 · abierto:** con un token alterado, el dashboard no redirige al login.
- **Carga · observado:** el dashboard se degrada al crecer los datos (p95 de 1,03 s con 500 servicios).

## Pendientes, en orden

1. **Sprint 2:** BUG-004, BUG-003 y BUG-002 están corregidos y verificados (SCRUM-5, 6 y 7 en Done). Falta cerrar el sprint con su retrospectiva y planificar el Sprint 3. BUG-005 y BUG-006 siguen abiertos en el backlog.
   - Subir al repositorio el cambio de `test_login.py`, `medir_tiempos_login.py` y `plan-de-pruebas.md`.
   - Corregir la prioridad de `BUG-003.md` (Media), la línea duplicada de `BUG-006.md` y la fila de `CP-login.md` que empieza con dos barras.
   - Decidir qué hacer con las hipótesis del desarrollo, sin reproducir: cambio de contraseña con clave larga, clave que no es texto, registro y reseteo con clave larga, `create-superadmin` sin validación, usuario de acceso que distingue mayúsculas y formato del usuario de los hijos.
2. **Gestión:** Zephyr con dos ciclos registrados. En Confluence falta publicar el plan de pruebas, la retrospectiva del Sprint 2 y un resumen de los informes de Zephyr, y corregir el nombre del espacio, que aparece duplicado.
3. **CI/CD:** GitHub Actions corriendo las pruebas de API en cada commit.
4. **Carga:** una prueba de estrés con k6, que aún no hice.
5. **Seguridad:** pruebas de inyección SQL, XSS y control de acceso entre empresas sobre el login.
6. **Portafolio:** ampliar los casos más allá del login, con plan de pruebas e informe final.
7. **Sprint 3:** login 2.0 (más casos de seguridad, sesión y token), blindaje de la cuenta de super admin y recorrido completo como administrador padre, incluido el aislamiento entre empresas.

---

**Alejandro Núñez**

---

# Bitácora QA – versión anterior (hasta el 1 de diciembre de 2026)

*Esta es la versión anterior de la bitácora, archivada tal cual estaba el 1 de diciembre. La versión vigente está arriba.*

*Portafolio de QA sobre Route Engine, un ERP multi-tenant de logística que uso como sistema bajo prueba. Inicio: lunes 2 de noviembre de 2026.*

## Cómo leer esta bitácora

Cada entrada tiene fecha y el mismo formato:

- **Qué hice:** la actividad concreta.
- **Qué aprendí:** el concepto o el error que me dejó.
- **Evidencia:** el archivo, el bug o el resultado que lo respalda en el repositorio público `route-engine-qa`.

**Regla:** solo se anota lo que hice de verdad. Lo que viene de cursos se marca como curso, y lo que aún no hago queda en pendientes.

## Plan inicial

Inmersión de 7 días desde el lunes 2 de noviembre: pensar como QA, técnicas de diseño de casos, Postman, pytest, Playwright, CI/Jira/k6 con nociones de seguridad, y simulacro de entrevista con portafolio. Rutina diaria: explicación, práctica y un bug o caso nuevo.

## Registro diario

### 2 y 3 de noviembre: pensar como QA y primeros casos de login

- **Qué hice:** armé el repositorio público con carpetas numeradas (plan, casos, bugs, Postman, E2E, API, carga, seguridad), un tablero "Sprint 1 - Login" con sus issues, diseñé los primeros 16 casos de prueba del login y ejecuté los primeros. Documenté BUG-002, BUG-003 y BUG-004.
- **Qué aprendí:**
  - El resultado esperado se define contra el requisito o el código, no contra la intuición.
  - Subí por error un archivo de notas locales al repositorio; lo saqué con `git rm --cached` y verifiqué el `.gitignore` con `git check-ignore`. Ahora reviso qué voy a subir antes de cada commit.
- **Evidencia:** `02-casos-de-prueba/CP-login.md`, `03-bugs/BUG-002.md`, `BUG-003.md` y `BUG-004.md`.

### 4 de noviembre: permisos por rol, BUG-005 y BUG-006, plan y retro

- **Qué hice:** probé que conductor, bodeguero y operario no accedan a rutas de administrador. Documenté BUG-005 y BUG-006, armé el plan de pruebas, la retrospectiva del Sprint 1 y la clasificación de bugs por severidad y prioridad, y creé la colección de Postman con variables de entorno.
- **Qué aprendí:**
  - Un 403 del servidor demuestra que el sistema protege aunque la pantalla se equivoque.
  - Lo que es una decisión de diseño no es un bug: lo anoto como dato, no como defecto.
  - Severidad es el daño técnico; prioridad es la urgencia para el negocio. Clasificación final: BUG-002 Media/Baja, BUG-003 Media/Media, BUG-004 Media/Media, BUG-005 Baja/Media, BUG-006 Baja/Baja.
- **Evidencia:** `01-plan-de-pruebas/retro-sprint-1.md`, `clasificacion-bugs.md`, `03-bugs/` y `04-postman/`.

### 5 de noviembre: pytest sobre la API del login

- **Qué hice:** automaticé pruebas con pytest: contraseñas de 1, 71 y 72 bytes esperan 401; las de 73, 100 y 1000 quedan como `xfail` estricto. El login de administrador se prueba con una variable de entorno y se omite si no existe.
- **Qué aprendí:** un `xfail` documenta un bug conocido y avisa cuando alguien lo corrige; probar el límite justo (71, 72, 73) fue lo que me llevó a encontrar BUG-004.
- **Evidencia:** `06-api-pytest/test_login.py`.

### 7 y 8 de noviembre: pruebas de carga con k6

- **Qué hice:** escribí escenarios k6 (baseline, pending-counts, rampa de 20 usuarios virtuales y variantes por ruta) y un script para crear y borrar servicios de prueba (`seed_servicios.py`).
- **Qué aprendí:**
  - Medí el login en ~285 ms de mediana (por el costo de bcrypt) y el dashboard con 500 servicios en una mediana de 433 ms y p95 de 1,03 s; una causa probable es que suma los datos en Python en vez de en SQL.
  - Una variable de entorno que dejé fija en la terminal mantuvo el límite de intentos apagado y distorsionó resultados. Ahora verifico el ambiente antes de interpretar una medición.
  - Esto fue una prueba de carga, no de estrés: nunca llevé el sistema al quiebre.
- **Evidencia:** `07-carga-k6/` y `resultados.md`.

### 8 de noviembre: Playwright y BUG-006

- **Qué hice:** automaticé con Playwright el caso de BUG-006 (token alterado): el test se marca como fallo esperado con `test.fail` y se omite si falta la contraseña de administrador.
- **Qué aprendí:**
  - Mi primer selector dependía del texto de un placeholder y falló; lo reemplacé por roles accesibles generados con Codegen.
  - El instalador agregó un flujo de GitHub Actions que no había pedido; lo quité antes del commit. Reviso lo que agregan las herramientas.
- **Evidencia:** `05-e2e-playwright/bug006.spec.js`.

### 10 de noviembre: gestión en Jira

- **Qué hice:** creé el espacio "Route Engine QA" y el "Sprint 1 - QA", y cargué BUG-004 como SCRUM-5.
- **Qué aprendí:** el plan gratuito no tiene tipo Bug; usé Tarea con la etiqueta `bug`. Cuando no sé cómo se ve una pantalla, lo digo en vez de adivinar el menú.
- **Evidencia:** tablero del Sprint 1 - QA.

### 12 de noviembre: guía de estudio

- **Qué hice:** armé una guía de 31 preguntas de entrevista QA, cada una con respuesta corta y un ejemplo de mi propio proyecto.
- **Qué aprendí:** los tipos de prueba se ordenan por nivel, tipo y visibilidad del código; severidad y prioridad no son lo mismo.
- **Evidencia:** guía de estudio QA.

### 17 de noviembre: técnicas de diseño, SQL y Gherkin

- **Qué hice:** simulacro sobre retest, regresión y smoke; valores límite y partición de equivalencia; consultas SQL (`WHERE`, `GROUP BY`, `JOIN`, `LEFT JOIN`) y un escenario Gherkin de BUG-004.
- **Qué aprendí:** describir mis herramientas con lo que realmente hice; un escenario Gherkin debe tener un solo resultado esperado; antes de un `DELETE` se corre el mismo `WHERE` como `SELECT`.
- **Evidencia:** escenario de BUG-004 y consultas del simulacro.

### 19 de noviembre: mapa del mercado junior

- **Qué hice:** revisé avisos de QA junior en Chile y comparé uno completo contra mi perfil.
- **Qué aprendí:** piden una herramienta de automatización, SQL, API/Postman y Jira; me faltan Confluence, gestión de casos (Zephyr o Xray) y CI/CD.
- **Evidencia:** lista de brechas que alimenta el plan de trabajo.

### 24 de noviembre: preguntas de proceso y criterio

- **Qué hice:** respondí sobre el rol de QA en Scrum, criterios de salida, requisitos ambiguos, un bug crítico antes de un lanzamiento, plan de pruebas, riesgo, pruebas exploratorias y pruebas de seguridad de un login.
- **Qué aprendí:** no se prueba todo, se prioriza por riesgo (probabilidad por impacto); un requisito que no se puede medir no se puede probar; QA da la información y el PO decide la salida.
- **Evidencia:** respuestas del banco de preguntas.

### 25 de noviembre: API y planning del Sprint 2

- **Qué hice:** repasé códigos de estado HTTP, métodos y CRUD, y cómo probar con Postman. Hice la planning del Sprint 2 con el objetivo "login seguro y consistente" y compromiso con BUG-004, BUG-002 y BUG-003.
- **Qué aprendí:** un 500 ante una entrada inválida casi siempre es un bug; la decisión del PO para BUG-004 es responder 401 con "credenciales inválidas"; cada bug se arregla de a uno, con su retest y su regresión.
- **Evidencia:** sprint backlog y Definición de Terminado del Sprint 2.

### 26 al 28 de noviembre: pruebas de unidad, integración y regresión en el backend

- **Qué hice:** corregí defectos con el método rojo, arreglo y verde (la prueba falla primero y muestra el bug) y amplié la suite del backend. En la última corrida completa pasaron 252 pruebas, desde 103 de la sesión anterior.
- **Qué aprendí:**
  - Cinco escenarios BDD llevaban rotos desde el 6 de octubre sin que se notara, porque las pruebas se corrían por archivo y no la suite completa. Ahora corro la suite entera.
  - Una prueba que nunca vi fallar antes del arreglo no demuestra nada; anoto cuáles me faltan por ver en rojo.
  - Los mensajes de error internos no deben llegar al usuario, porque pueden filtrar datos.
  - Un servicio que acepta datos de otra empresa es un fallo de aislamiento entre clientes.
- **Evidencia:** suite de pruebas del backend (en el repositorio del sistema, no en este).

### 28 al 30 de noviembre: bugs cargados en Jira como tickets

- **Qué hice:** cargué los bugs en Jira como tareas con la etiqueta `bug`, cada una con severidad, prioridad, pasos, esperado, obtenido y evidencia: BUG-002 como SCRUM-6, BUG-003 como SCRUM-7, BUG-005 como SCRUM-8 y BUG-006 como SCRUM-9 (BUG-004 ya era SCRUM-5). Dejé en el ticket de BUG-003 una decisión pendiente del PO: aceptar el correo de contacto en el login o impedir la colisión.
- **Qué aprendí:**
  - El traspaso entre QA y desarrollo se hace por el ticket: descripción completa y comentarios con prefijo `[QA]`, `[DEV]` o `[PO]`.
  - Prioridad en Jira no es lo mismo que severidad: QA propone, el PO decide.
- **Evidencia:** tablero y backlog de "Route Engine QA" en Jira.

### 1 de diciembre: Sprint 2 y corrección de BUG-004

- **Qué hice:**
  - Cerré el Sprint 1 - QA y moví lo no terminado (SCRUM-5) al sprint siguiente. Creé la retrospectiva del Sprint 1 en Confluence (doc en vivo), vinculada al sprint en Jira.
  - Dejé el Sprint 2 - QA con nombre, fechas (1 al 15 de diciembre) y objetivo "login seguro y consistente". Comprometí SCRUM-5 (BUG-004), SCRUM-6 (BUG-002) y SCRUM-7 (BUG-003); BUG-005 y BUG-006 quedaron en el backlog. Inicié el sprint.
  - Pasé BUG-004 al desarrollo con un ticket de traspaso: pasos, esperado (401 "Credenciales inválidas", decisión del PO), método rojo, arreglo y verde, y alcance acotado a ese bug. Entregó el commit `ab6c695` con 7 pruebas nuevas y la suite completa en 259 passed (antes 252).
  - Como QA hice el retest y la regresión. Retest en Postman: 401 con "Credenciales inválidas" y los 2 tests en verde. Regresión con pytest: claves de 1, 71 y 72 bytes y clave incorrecta siguen en 401, y el login de administrador con clave correcta responde 200. Quité la marca `xfail` de las pruebas de 73, 100 y 1000 bytes y agregué la verificación del mensaje: 7 passed.
- **Qué aprendí:**
  - Antes de un retest se verifica el ambiente: confirmé el commit y reinicié el servidor para que corriera el código nuevo.
  - Un `xfail` estricto avisa solo cuando el bug se corrige (`XPASS(strict)`); al corregirse hay que quitar la marca.
  - Un `ModuleNotFoundError` por falta de `requests` fue un problema del ambiente de pruebas, no un bug del sistema.
  - La clave de administrador se define solo en la terminal para esa corrida y se borra al terminar; no se escribe en archivos.
  - La primera medición tras reiniciar (577 ms) fue calentamiento; la segunda dio ~15 ms, porque el arreglo rechaza la clave larga antes de bcrypt (~285 ms). Es una hipótesis sin confirmar y queda anotada para BUG-002.
  - El desarrollo propuso tres posibles bugs nuevos (cambio de contraseña, clave que no es texto, y registro y reseteo con clave larga). Son hipótesis sin reproducir y no se crean tickets hasta confirmarlos.
- **Evidencia:** `06-api-pytest/test_login.py`, SCRUM-5 en Jira, retrospectiva del Sprint 1 en Confluence.

## Resumen de hallazgos

- **BUG-004:** una contraseña de más de 72 bytes devuelve error 500 en vez de 401. Corregido y verificado en local el 1 de diciembre (retest y regresión aprobados).
- **BUG-002:** el login tarda distinto (~28 ms contra ~313 ms) según si el usuario existe, lo que permite saberlo.
- **BUG-003:** un correo de contacto choca con el correo de otra cuenta por el orden de búsqueda.
- **BUG-005:** el registro dice que se envió un correo de verificación aunque el envío falló.
- **BUG-006:** con un token alterado, el dashboard no redirige al login.
- **Carga:** el dashboard se degrada al crecer los datos (p95 de 1,03 s con 500 servicios).

## Pendientes, en orden

1. **Sprint 2:** BUG-004 está corregido y verificado. Faltan BUG-002 y BUG-003 (con la decisión del PO pendiente en BUG-003), cada uno con su retest y regresión, y actualizar Jira.
   - Cerrar SCRUM-5 en Jira: comentario `[QA]` y paso a Done.
   - Subir al repositorio el cambio de `test_login.py`.
   - Corregir la prioridad de `BUG-003.md` (Media) y la línea duplicada de `BUG-006.md`.
   - Reproducir las tres sospechas del desarrollo antes de abrir tickets.
2. **Gestión:** pasar el plan y los casos a Confluence; probar Zephyr o Xray, o dejar documentado qué usé si no se puede.
3. **CI/CD:** GitHub Actions corriendo las pruebas de API en cada commit.
4. **Carga:** una prueba de estrés con k6, que aún no hice.
5. **Seguridad:** pruebas de inyección SQL, XSS y control de acceso entre empresas sobre el login.
6. **Portafolio:** ampliar los casos más allá del login, con plan de pruebas e informe final.

---

**Alejandro Núñez**