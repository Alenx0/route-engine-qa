# Plan de pruebas – Route Engine (módulo de autenticación)

**Versión:** 1.0 · **Fecha:** 8 de diciembre de 2026 · **Autor:** Alejandro Núñez

## 1. Objetivo

Verificar que el inicio de sesión de Route Engine sea seguro y consistente: que autentique solo a quien corresponde, que no filtre información a un atacante y que falle de forma controlada ante entradas inválidas.

## 2. Alcance

| Dentro del alcance | Fuera del alcance |
|---|---|
| Login (`POST /api/auth/login`) con usuario o correo de contacto | Módulos de rutas, servicios, contabilidad y bodega |
| Manejo de sesión y token (token alterado, sin token) | Pruebas de penetración completas |
| Permisos por rol (conductor, bodeguero y operario no acceden a rutas de administrador) | Aplicación móvil |
| Registro de empresa (validación de correos y contactos) | Ambiente de producción |
| Rendimiento básico del login y del dashboard (carga) | Pruebas de estrés hasta el quiebre |
| Seguridad básica del login (enumeración de usuarios, mensajes de error) | Inyección SQL y XSS (pendientes para una etapa posterior) |

## 3. Enfoque

- **Diseño de casos:** valores límite (71, 72 y 73 bytes de contraseña), partición de equivalencia y priorización por riesgo (probabilidad por impacto).
- **Pruebas manuales y exploratorias** sobre el login y los permisos por rol.
- **API:** colección de Postman con variables de entorno y pruebas automatizadas con pytest.
- **E2E:** Playwright para reproducir el comportamiento con token alterado.
- **Carga:** k6 con escenarios de línea base y rampa de 20 usuarios virtuales (prueba de carga, no de estrés).
- **Gestión de defectos:** cada bug se documenta con pasos, resultado esperado, resultado obtenido, evidencia, severidad y prioridad; se carga en Jira y pasa por retest y regresión.

## 4. Roles

| Rol | Persona | Responsabilidad |
|---|---|---|
| QA | Alejandro Núñez | Diseñar y ejecutar pruebas, reportar bugs, retest y regresión |
| Product Owner | Alejandro Núñez | Decidir la prioridad y las reglas de negocio |
| Desarrollo | Alejandro Núñez | Corregir los defectos |

*Nota: en este ejercicio una sola persona cumple los tres roles. Para evitar sesgos, QA propone la severidad y el PO decide la prioridad, y cada corrección pasa por un traspaso escrito en el ticket.*

## 5. Ambiente y datos de prueba

- **Ambiente:** local (Windows, Chrome), backend Flask con PostgreSQL y frontend React con Vite. La versión probada se identifica por el commit de `develop`.
- **Datos:** cuentas de prueba locales (empresa padre y usuarios hijos). No se usa producción ni datos reales.
- **Credenciales:** se entregan por variables de entorno solo en la terminal de la corrida y no se guardan en archivos ni en el repositorio.
- **Límite de intentos del login:** se desactiva únicamente en la terminal de las mediciones de tiempo y se vuelve a activar después.

## 6. Herramientas

Jira (espacio "Route Engine QA", Scrum), Confluence, Zephyr (prueba gratuita), Postman, pytest, Playwright, k6, GitHub (repositorio público `route-engine-qa`).

## 7. Cronograma

| Sprint | Fechas | Contenido |
|---|---|---|
| Sprint 1 - QA | 10 al 24 de noviembre | Diseño y ejecución de los casos de login, hallazgo y documentación de bugs |
| Sprint 2 - QA | 1 al 15 de diciembre | Corrección de BUG-004, BUG-003 y BUG-002, cada uno con retest y regresión |
| Sprint 3 | Por definir | Ampliar la cobertura más allá del login |

## 8. Criterios de entrada y de salida

**Entrada**
- Backend y base de datos de prueba en funcionamiento, con la versión identificada por commit.
- Casos de prueba diseñados y revisados.

**Salida**
- Todos los casos de severidad alta y media ejecutados.
- Ningún bug crítico abierto.
- Cada bug corregido con retest y regresión aprobados y el ticket en Done.
- Los bugs que no se corrigen quedan en el backlog con prioridad decidida por el PO.

## 9. Riesgos

| Riesgo | Mitigación |
|---|---|
| Solo se prueba en local: los resultados no valen para producción | Indicarlo en cada informe y repetir en un ambiente de pruebas antes de publicar |
| Una persona cumple los tres roles y puede haber sesgo | Traspasos escritos en Jira, criterios de aceptación y decisiones del PO por comentario |
| Una variable de entorno olvidada altera las mediciones | Verificar el ambiente antes de interpretar un resultado |
| Pocos datos de prueba | Scripts de siembra de datos para las pruebas de carga |
| Zephyr es una prueba de 30 días | Capturar evidencia y exportar resultados antes de que termine |

## 10. Entregables

- Casos de prueba del login (`02-casos-de-prueba`).
- Reportes de bugs (`03-bugs`) y tickets en Jira.
- Colección de Postman y pruebas pytest, Playwright y k6.
- Clasificación de bugs, retrospectivas y bitácora.
- Informe final de la etapa.

## 11. Estado actual

- **Primera ejecución del login:** 19 casos, 16 pasaron y 3 fallaron (CP-LOGIN-003, 009 y 014).
- **Bugs reportados:** 6 (BUG-001 a BUG-006).
- **Sprint 2:** BUG-004, BUG-003 y BUG-002 corregidos y verificados con retest y regresión en local. BUG-005 y BUG-006 quedan en el backlog.