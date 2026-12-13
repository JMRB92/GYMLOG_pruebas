# Revisión de GYM LOG 3.0

Esta matriz reconstruye 50 comprobaciones a partir del alcance RC3, el inventario histórico Alfa 28 y las suites vigentes. El inventario histórico conserva su propio estado. «Suite» indica una comprobación automatizada, «Código» identifica un comportamiento revisado en la implementación y «Revisión» marca lo que aún exige una decisión o una comprobación manual.

| N.º | Actuación | Evidencia |
| --- | --- | --- |
| 01 | Entrar directamente al calendario | Suite Chromium Alfa3. |
| 02 | Cambiar de sección y conservar la navegación principal | Suite `ui.test.mjs` y Alfa3. |
| 03 | Consultar la agenda mensual | Suite Alfa3. |
| 04 | Añadir, mover y eliminar planes y descansos | Suite Alfa3. |
| 05 | Ampliar el catálogo con las 13 fichas nuevas | Suite Technogym y datos del catálogo. |
| 06 | Mantener los 72 identificadores Technogym anteriores | Suite Technogym. |
| 07 | Combinar búsqueda por nombre, grupo, equipo y modelo | Suites Chromium Technogym. |
| 08 | Mostrar una ejecución en las 85 fichas Technogym | Suite Technogym, inventario de medios y revisión de fotogramas. |
| 09 | Identificar imagen de máquina, demostración y fuente | Suites Chromium Technogym. |
| 10 | Abrir vídeos individuales y variantes equivalentes | Suite Technogym, metadatos de YouTube y revisión de fotogramas. |
| 11 | Elegir ejercicio al entrenar | Suite Chromium RC2. |
| 12 | Vincular sin fusionar registros de ejercicios | Suites Chromium RC2 y Technogym. |
| 13 | Preservar plantillas y referencias históricas | Suites Alfa3 y `tamadu-regression.test.mjs`. |
| 14 | Crear, duplicar y activar rutinas propias | Suite Alfa3. |
| 15 | Compartir y recuperar archivos de rutina | Suite Alfa3 y `exchange.test.mjs`. El selector nativo de WhatsApp requiere un dispositivo compatible. |
| 16 | Registrar entrenamiento libre | Suite Alfa3. |
| 17 | Registrar entrenamiento retrospectivo | Suite Alfa3. |
| 18 | Cambiar fecha de un entrenamiento acabado | Suite Alfa3 y `training.test.mjs`. |
| 19 | Editar series anteriores | Suite Alfa3 y `training.test.mjs`. |
| 20 | Reanudar una sesión durante una actualización | Suites Alfa3 y RC2. |
| 21 | Consultar series e historial por ejercicio | Suite Alfa3. |
| 22 | Mostrar RIR y RPE, incluidos límites | Suites Alfa3 y `training.test.mjs`. |
| 23 | Configurar técnicas avanzadas y sus elementos plegables | Suite Alfa3 y revisión de controles. |
| 24 | Usar temporizador flotante e independiente | Suite Alfa3 con Web Audio instrumentado. |
| 25 | Sustituir un ejercicio con efecto en la sesión o rutina | Suite Alfa3 y `training.test.mjs`. |
| 26 | Registrar modalidades de cardio y movilidad | Suite Alfa3 y `training.test.mjs`. |
| 27 | Registrar y corregir récords | Suites Alfa3 y `stats.test.mjs`. |
| 28 | Consultar pesos y repeticiones por fecha | Suite Alfa3 y `stats.test.mjs`. |
| 29 | Separar vistas de progreso básico y avanzado | Suite `progress-r11.test.mjs` y revisión de las vistas. |
| 30 | Consultar mapa muscular y calcular actividad | Suites Alfa3 y `muscle.test.mjs`. |
| 31 | Configurar objetivos personales | Suites Alfa3 y `personal.test.mjs`. |
| 32 | Registrar medidas y fotografías | Suites Alfa3, RC2 y `personal.test.mjs`. |
| 33 | Registrar agua y usar cantidades rápidas | Suite RC2 y revisión de los botones de agua. |
| 34 | Utilizar las 20 calculadoras unificadas | Suites Alfa3 y `calculators.test.mjs`. |
| 35 | Generar rutinas según equipo y preferencias | Suites Alfa3 y `planning.test.mjs`. |
| 36 | Acceder a Academy | Suite Alfa3. |
| 37 | Enviar una rutina Coach y recibir progreso | Suites Alfa3 y `coach.test.mjs`. |
| 38 | Activar PRO local y conservar sus datos | Suite Alfa3 y revisión de las claves. |
| 39 | Exportar entrenamientos e informes en PDF, Excel y CSV | Suite Alfa3 y `exchange.test.mjs`. |
| 40 | Exportar y restaurar copias propias | Suites Alfa3, RC2 y almacenamiento. |
| 41 | Cifrar copias y excluir fotografías si se solicita | Suites Alfa3, RC2 y `privacy.test.mjs`. |
| 42 | Recuperar registros tras un conflicto o un JSON dañado | Suite Alfa3 y `storage-safety.mjs`. |
| 43 | Ocultar el registro de comidas y conservar datos antiguos | Suite RC2. |
| 44 | Aplicar kg al registro actual y preservar unidades históricas | Suites Alfa3 y RC2. |
| 45 | Mantener fuera comunidad, sincronización, logros e importadores Hevy/Strong | Alcance acordado y código de navegación e intercambio. |
| 46 | Abrir la PWA offline y actualizar su caché | Suites Alfa3, RC2 y actualización de escritorio. |
| 47 | Verificar vista móvil, carga de imágenes y accesibilidad básica | Suites Chromium RC2 y Technogym. La revisión manual en iOS queda fuera de esta prueba. |
| 48 | Preparar el paso desde GYMLOG 2.0 y sus datos | Ensayo local con la base y las claves de producción. |
| 49 | Cerrar la revisión de usuario | Revisión en GYMLOG_pruebas antes de cambiar producción. |
| 50 | Publicar y comprobar GYMLOG de producción | Paso posterior a la revisión. |

Las imágenes de referencia de algunos ejercicios enseñan el mismo movimiento en una máquina equivalente. La fotografía y el origen se distinguen en la ficha. Los enlaces a YouTube requieren conexión y el catálogo de imágenes se instala con la aplicación.
