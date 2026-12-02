# Validación observada

## 0.3.0 — 2 de diciembre de 2026

- Windows, Python 3.12.10: **82 pruebas aprobadas**, incluidos ámbitos por expediente/documento, cambios atómicos de permisos, cifras inventadas, signos/decimales, títulos repetidos, conflictos, generación/caché asíncrona simulada y solicitudes simultáneas mientras espera un proveedor simulado.
- Evaluación local con corpus ficticio: **40/40 casos**, **32/32 valores de tablas**, **34/34 verificaciones de citas/ubicaciones**, recall@6 y MRR@6 de 1.0 en las 35 preguntas con evidencia identificada. Son casos de desarrollo utilizados para corregir el software, sin afirmación de exactitud general.
- Interfaz probada en localhost con una biblioteca separada, sin clave: carga idempotente de nueve ejemplos, selección de Aurora, respuesta de total explícito con página/sección, celdas desplegables, inspección de extracción y descarga de consulta JSON. Consola sin errores durante ese recorrido.
- Compilación Python y sintaxis JavaScript verificadas.
- Wheel construido e instalado en un directorio separado del repositorio, reutilizando las dependencias del entorno de pruebas: interfaz y recursos estáticos disponibles, carga de 15 ejemplos, consulta con cita y 40 casos aprobados. Inspección del paquete: sin `.env`, bases de datos ni resultados locales. No se presenta como instalación de dependencias en un sistema operativo nuevo.
- No se enviaron documentos de trabajo a Google en esta actualización. La nueva conexión asíncrona se verifica con transporte simulado; no se afirma una ejecución real de Gemini.
- Publicación 0.3 verificada en [GitHub Actions](https://github.com/Andres-Vallejo/DocuguIA/actions/runs/46935181343): instalación, **82 pruebas**, evaluación anterior (10 comprobaciones), evaluación ampliada (**40/40**) y construcción wheel aprobadas en **Windows y Ubuntu**. El trabajo Docker construyó la imagen y ejecutó la evaluación ampliada con **40/40**.
- Docker no está instalado localmente; la validación del contenedor corresponde a CI, sin afirmar un despliegue público ni una prueba de sus endpoints en Docker.

## Registro histórico: versión 0.2.0

Entorno local: Windows, Python 3.12.10, 25 de noviembre de 2026.

- Instalación editable mediante `pip install -e ".[dev]"`: completada en un entorno virtual nuevo; las 61 pruebas también pasan desde esa instalación limpia.
- Pruebas automatizadas: 61 aprobadas. Usan corpus temporal y proveedor simulado; cero llamadas a Gemini durante las pruebas. Cubren documentos extensos, claves actuales, filtros, borradores, permisos, citas, respuestas parciales, caché, filas y encabezados combinados, columnas omitidas de Word, tablas PDF, páginas ambiguas, categorías libres, CSV/TSV y HTML.
- Evaluación de recuperación sintética: 10 de 10 comprobaciones aprobadas; ver `evaluation/baseline.json`. Las tres preguntas reservadas para generación real se informan como pendientes.
- Interfaz: verificada en una biblioteca local separada con seis ejemplos ficticios, categorías libres y consulta de inventario CSV. Las capturas del README proceden de esa biblioteca, sin documentos ni claves del usuario.
- Conexión real con Gemini: comprobada con un texto completamente ficticio de Campus Aurora, sin enviar documentos de trabajo. El modelo devolvió una respuesta parcial con cita válida al preguntar por un desglose no incluido en el ejemplo. La clave nunca se imprimió ni se guardó en el repositorio.
- Preguntas sobre documentos de trabajo con Gemini real: requieren autorización explícita antes de enviar sus fragmentos; esta verificación no se hizo en la corrección de filtros.
- Corrección de filtros: se reprodujo localmente el caso de archivos cargados como borradores y excluidos por el filtro de actuales. El filtro inicial ahora incluye actuales y borradores, sin incluir históricos automáticamente ni cambiar permisos de nube.
- Referencias locales: dos documentos Word reindexados conservando sus permisos y versiones. Se generaron PDF locales con LibreOffice y se verificó visualmente una página contra su sección y texto. Los fragmentos sin coincidencia inequívoca mantienen la ubicación original sin inventar una página. No se usaron estos documentos como ejemplos públicos.
- CI remoto: [GitHub Actions, ejecución 45724743839](https://github.com/Andres-Vallejo/DocuguIA/actions/runs/45724743839), aprobado en Windows y Ubuntu: instalación, 61 pruebas y 10 comprobaciones de recuperación en ambos entornos.
- Repositorio público independiente: publicado en [Andres-Vallejo/DocuguIA](https://github.com/Andres-Vallejo/DocuguIA), sin claves, documentos de trabajo ni base de datos. La aplicación sigue siendo local.
- Docker, despliegue de la aplicación en un servidor público y evaluación de respuestas de Gemini con documentos de trabajo: no ejecutados.

Starlette emite una advertencia de migración futura del cliente de pruebas de `httpx` a `httpx2`; las pruebas con las dependencias fijadas pasan. El servicio de Gemini usa `httpx` directamente.

Este registro documenta lo observado, sin atribuir exactitud de respuestas a las comprobaciones locales.
