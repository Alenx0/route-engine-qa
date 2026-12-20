## Route Engine QA

Portafolio de QA sobre Route Engine, un SaaS de gestión logística y contable para empresas chilenas.

## Contenido

- `02-casos-de-prueba/`: casos de prueba diseñados y ejecutados
- `03-bugs/`: reportes de defectos con formato profesional

## Estado

Sprint 1 en curso: pruebas del login.
## Integración continua

En cada subida a `main`, GitHub Actions comprueba que las pruebas de API se instalan, no tienen errores de sintaxis y se descubren correctamente con pytest, y que las pruebas de navegador (Playwright) se listan sin errores.

No ejecuta las pruebas contra la API: dependen de un backend con base de datos que no es público, así que esas se corren en local. El CI protege la estructura del repositorio, no certifica el comportamiento del sistema.