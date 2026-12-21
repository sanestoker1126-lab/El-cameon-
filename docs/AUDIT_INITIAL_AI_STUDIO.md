# Auditoría Inicial — Legend of Presos / El Escape de Puente Grande (AI Studio)

- **Fecha de ejecución**: 2026-12-18
- **Edición auditada**: Edición Consolidada + King (`v2026.12.15b`, `android/app/build.gradle` `versionCode 4`)
- **Alcance**: Fase 0 (Inventario e Integridad) y Fase 1 (Pruebas Base Reales) — **cero modificaciones a gameplay, datos, nombres o arte**.

---

## 1. Verificación de Integridad y Manifiesto (`MANIFEST_SHA256.txt`)

- **Comando**: `sha256sum -c MANIFEST_SHA256.txt`
- **Código de salida real**: `1` (fallo parcial por 1 archivo ausente)
- **Resultado**:
  - **487 / 488 archivos**: `OK` (SHA-256 idéntico al manifiesto original; ningún archivo del juego fue alterado).
  - **1 / 488 archivo ausente**: `sources/entregas_2026-12-14/Ligero_parte_2.zip` (`No such file or directory`). Su manifiesto de origen `sources/entregas_2026-12-14/ORIGEN_SHA256.txt` sí está presente (esperaba SHA-256 `c9e23ab4ec59ced96476e9c178618e6886bb1e8b3694eeb4773d3209ec415c76`).
  - **ZIP original del proyecto**: no presente en el contenedor (el proyecto llegó descomprimido al espacio de trabajo; hash del ZIP de origen: `TODO: VERIFICAR — ZIP no presente en el contenedor`).
  - **Archivos añadidos para compilación Android en AI Studio** (no alteran los 487 archivos del manifiesto ni la carpeta `android/`):
    - `settings.gradle`, `build.gradle`, `gradle.properties`, `app/build.gradle` (y wrapper Gradle generado automáticamente al compilar).

---

## 2. Entorno de Ejecución y Limitaciones

| Componente | Estado en contenedor | Observación |
|---|---|---|
| Node.js | Disponible (`v22.24.0`) | Ejecuta toda la suite real de pruebas de simulación y auditoría |
| Python 3 | Disponible (`3.11.2`) | Sin `Pillow` (`PIL` no instalado) |
| Chromium / Playwright | **No disponible** | No existe binario `chromium` / `google-chrome`; E2E visual **no ejecutado** |
| Android Gradle / SDK | Disponible (AGP 9.1.1 / Gradle 9.3.1) | APK debug compilado (`app/build/outputs/apk/debug/app-debug.apk`, 99 MB) |
| Dispositivo Android físico / ADB | **No disponible** | Pruebas táctiles, rendimiento en móvil y Reto Bluetooth **no ejecutadas** |

### Diferencia entre scripts del prompt maestro y la edición actual
Esta edición consolidada (`v2026.12.15b`) no incluye los documentos ni scripts de versiones anteriores (`CONTINUAR_AQUI.md`, `docs/PROJECT_STATUS.md`, `docs/CHANGELOG.md`, `tools/test_sim.js`, `tools/validate_data.py`, `tools/combo_check.js`, `tools/run_regression.sh`, `tools/balance_cpu_3v3.js`, `tools/build_offline_assets.py`, `tools/package_project.py`). En su lugar, utiliza `README.md`, `CAMBIOS_2026-12-13.md` y la suite real de `package.json` (`tools/audit.mjs`, `vestia_test.mjs`, `golpes_nuevos_test.mjs`, `trajes_test.mjs`, `tempo_test.mjs`, `estilos_test.mjs`).

---

## 3. Resultados Reales de Pruebas Base (Fase 1)

Evidencia completa guardada en `qa/runs/2026-12-18/fase0_fase1_resultados.txt`.

| Prueba / Comando | Código de salida | Duración | Resultado | Clasificación |
|---|---:|---:|---|---|
| `sha256sum -c MANIFEST_SHA256.txt` | `1` | ~1.5 s | 487/488 OK; falta `sources/entregas_2026-12-14/Ligero_parte_2.zip` | **Probado y fallido** (bloqueado por archivo faltante) |
| `node tools/audit.mjs` | `0` | 10.425 s | 21 JS, 164 JSON, 41 jugables, 11 escenarios, 6 capítulos; 41/41 combates CPU vs CPU OK, 0 fallos de determinismo, 0 problemas, 3 avisos `[REF]` heredados | **Probado y aprobado** |
| `node tools/vestia_test.mjs` | `0` | 0.169 s | 6/6 OK (Modo Vestía 1×/ronda, transformación, MAX → Vestía → Arcano Oculto, determinismo) | **Probado y aprobado** |
| `node tools/golpes_nuevos_test.mjs` | `0` | 0.221 s | 18/18 OK (golpes agachados, caja baja, barrida, Gancho cerca/lejos, guardia de pie, `hurt_crouch`, carrera/paso atrás animados, secuencias con arte propio, determinismo) | **Probado y aprobado** |
| `node tools/trajes_test.mjs` | `0` | 2.249 s | 25/25 OK (3 trajes oscuros idénticos al original en combate y hashes, `el_prisionero`, `el_patron`, jefe final `garravas`) | **Probado y aprobado** |
| `node tools/tempo_test.mjs` | `0` | 0.203 s | 14/14 OK (tempo por fuerza de ataque, ventaja intacta, `comboRamp`, aceleración y daño creciente, determinismo) | **Probado y aprobado** |
| `node tools/estilos_test.mjs --rapido` | `0` | 43.074 s | TODO OK (41 estilos verificados contra expedientes, encuentro pre-ronda 1, 742 peleas rápidas en 7 estilos, equilibrio ≤25 pts vs Equilibrado, determinismo) | **Probado y aprobado** |
| Inspección APK debug (`app/build/outputs/apk/debug/app-debug.apk`) | `0` | <1 s | 99 MB, SHA-256 `8075d44c9c7f0d0ce4728f26af69f8764996b8854ae2f4c83ab246eae8ffbc52`, 449 entradas (432 en `assets/`, incluye `game.html`, `engine/`, `data/`, `styles/`, `assets/`) | **Probado y aprobado** (solo compilación/estructura) |
| Pruebas E2E Chromium / Playwright | N/A | N/A | Chromium no instalado en el contenedor | **No probado** (limitación del entorno) |
| Prueba Android físico, controles táctiles y Reto Bluetooth | N/A | N/A | Sin dispositivo físico ni ADB | **No probado** (limitación del entorno) |

### Diferencia frente a la línea base anterior (`qa/auditoria_2026-12-14.txt`)
- Línea base `2026-12-14`: 41 combates OK, 0 fallos determinismo, 0 problemas, 3 avisos `[REF]`, eventos: `ocultos=16, súpers=62, secuencias=377, KO=95`.
- Corrida actual `2026-12-18` (con versión `f`/`g` `tempo` + `comboRamp` ya integrada en los archivos del repo): 41 combates OK, 0 fallos determinismo, 0 problemas, 3 avisos `[REF]`, eventos: `ocultos=9, súpers=50, secuencias=407, KO=95`.

---

## 4. Inventario de Hallazgos (Fase 0)

### A. Integridad técnica, referencias y atlas
- **Errores de sintaxis JS**: `0` (21/21 scripts válidos).
- **Errores de JSON**: `0` (164/164 archivos válidos).
- **Atlas fuera de límites / rects inválidos**: `0` en los 41 jugables y 3 trajes alternos.
- **Rutas `cancelInto` rotas**: `0` de `2211` rutas registradas.
- **Movimientos sin clip o `hitFrames` fuera de rango**: `0`.
- **Avisos `[REF]` heredados (3)**:
  - `assets/combat/nadia/nadia.char.json:85` → texto `"source"` menciona `public/assets/characters/nadia/atlas_02.webp`.
  - `assets/combat/regente/regente.char.json:99` → texto `"source"` menciona `public/assets/characters/regente/atlas_02.webp`.
  - `assets/combat/tobi/tobi.char.json:85` → texto `"source"` menciona `public/assets/characters/tobi/atlas_01.webp`.
  - *Impacto*: Ninguno en ejecución (son cadenas de documentación, no rutas de carga del motor).

### B. Personajes y cobertura de poses (`data/roster.json`)
- **Total en roster**: 43 entradas → **41 `playable`** (12 marcados `provisional: true`), **1 `needs_data`** (`nina_kof`), **1 `needs_atlas`** (`mateo_alcaide`). Además existen **3 trajes alternos** (`gasu_harlequin#oscuro`, `luchador_v2#oscuro`, `chimuelo#oscuro`).
- **Personajes no jugables**:
  - `nina_kof` (`needs_data`): se mantiene fuera del roster jugable conforme a las reglas; su arte jugable existe como `sofi`.
  - `mateo_alcaide` (`needs_atlas`): stub antiguo sin PNG, superado por `mateo`.
- **Faltantes de animaciones / poses propias**:
  1. **5 provisionales con lámina mínima (`marta_tere`, `chimuelo`, `el_dengue`, `el_prisionero`, `el_patron`) y `chimuelo#oscuro`**:
     - `idle` de 1 cuadro (`base[0]`), `walk` = alias de `idle`, `dizzy` = alias de `idle`, `damage_fall` = alias de `crouch_guard` (`base[1]`), `jump_mobility` de 1 cuadro (`base[2]`).
     - **Faltan**: `hurt`, `down`, `recovery_pose`, `victory_pose`, caminar y caída propios (`TODO: VERIFICAR — falta hoja fuente aprobada`).
  2. **2 trajes oscuros (`gasu_harlequin#oscuro`, `luchador_v2#oscuro`)**:
     - `walk` es estático (repite `traje_base[0]` igual que `idle`).
     - `hurt`, `damage_fall`, `down`, `recovery_pose`, `victory_pose`, `dizzy` apuntan al atlas del **traje original** (cambia de ropa visualmente al recibir golpe, caer o ganar).
  3. **Base con poses faltantes puntuales**:
     - `wasita` (provisional): falta clip `crouch_guard`.
     - `morado`, `morado_urbano`, `negrito_nito`: falta clip `hurt` dedicado.
     - `cochibomba`: `victory_pose` es alias de `idle` (`base[0..8]`), y `result_victory` deriva de `victory_pose`.
     - **Intro/burla**: solo 5 personajes (`gordo`, `el_paisa_sistem`, `joven_kof`, `personaje_maestro`, `peleadora`) tienen pose propia para el encuentro pre-ronda 1; los otros 36 se quedan en guardia.
     - **Secuencias de 3 etapas (`seq_1..3`)**: en 4 de los 10 personajes injertados (`gasu_harlequin`, `joven_kof` y etapas II/III de la lámina 6) aún reutilizan golpes existentes.

### C. Conflictos de Nombres y Canon (`TODO: VERIFICAR` con el usuario)
Existen discrepancias entre el canon listado en el prompt maestro, `CAMBIOS_2026-12-13.md` y el estado actual de `data/roster.json`:

| ID interno | Nombre actual en `data/roster.json` | Alternativa / Prompt maestro | Origen del conflicto |
|---|---|---|---|
| `cartel` | `Luisito Market` | `El Brayan` | `CAMBIOS_2026-12-13.md` §2 pide decisión |
| `tatuado` | `El Toker` | `Toker` | `CAMBIOS_2026-12-13.md` §2 pide decisión |
| `luchador_v2` | `Omar Harfucho` | `Omar Harfuch` | `CAMBIOS_2026-12-13.md` §2 pide decisión |
| `diego_cancha` | `Diego "La Cancha"` | `Toker` | Prompt maestro asigna `Toker` aquí (en roster `El Toker` es `tatuado`) |
| `pocheche` | `El Rabaneli` | `Gordo Ali` | Prompt maestro asigna `Gordo Ali` |
| `pocheche_tijeras` | `Pocheche Tijeras` | `Omar Harfuch` | Prompt maestro asigna `Omar Harfuch` (en roster `Omar Harfucho` es `luchador_v2`) |
| `gordo` | `El Fanta` | `El Gordo Tacos` | En 2026-11-19 `El Gordo Tacos` pasó a `personaje_complementario` |
| `personaje_08` | `Cachorro` | `El Cachorro` | Diferencia menor de artículo |
| `cadena` | `El Gordo Chanclas` | `Gordo Chanclas` | Diferencia menor de artículo |
| `regente` | `Regente` (alias `Jefe final`) | `Regente` (papel de abogado) | Alias en perfil aún dice `Jefe final` |
| `joven_kof` | `Joven elegante` | Sin nombre confirmado | Provisional sin nombre ni historia (`TODO: VERIFICAR`) |
| `personaje_maestro` | `Personaje nuevo` | Sin nombre confirmado | Provisional sin nombre ni historia (`TODO: VERIFICAR`) |
| `peleadora` | `Peleadora` | Sin nombre confirmado | Provisional sin nombre ni historia (`TODO: VERIFICAR`) |

### D. Audio (`assets/audio/`)
- **Incluido (1 archivo)**: `intro_narration_es_mx.wav`
  - Parámetros medidos: `24000 Hz`, `1 canal (mono)`, `16-bit PCM`, duración `79.80 s`.
  - Calidad medida: pico `1.0000`, `15` muestras en saturación (clipping leve), DC offset `0.000354` (despreciable).
- **Faltantes (22 archivos WAV esperados según `assets/audio/LEEME.txt`)**:
  - **19 SFX**: `light.wav`, `heavy.wav`, `head.wav`, `block.wav`, `energy.wav`, `super.wav`, `boss.wav`, `ko.wav`, `round.wav`, `time.wav`, `perfect.wav`, `dizzy.wav`, `counter.wav`, `crush.wav`, `down.wav`, `tech.wav`, `ui.wav`, `confirm.wav`, `cancel.wav`.
  - **3 Música (loops)**: `music_menu.wav`, `music_fight.wav`, `music_boss.wav`.
  - *Estado actual*: El motor `engine/pg_audio.js` usa el sintetizador procedural WebAudio como respaldo sin errores ni silencios bloqueantes.

### E. Escenarios (`data/stages.json`)
- **Total**: 11 escenarios, todos con archivos de imagen existentes (0 referencias rotas).
- **Sin halos de luz configurados (6)**: `azul_nocturno`, `pemex_guadalajara`, `oxxo_guadalajara`, `penal_puente_grande`, `oxxo_guadalajara_2`, `pemex_guadalajara_2`. (Los últimos 2 además son imágenes únicas sin capas parallax ni medición de luces.)

### F. Historia y Cinemáticas (`data/story.json`, `data/campaigns.json`, `data/fighter_cinematics.json`)
- **Arcade Solo**: 6 combates y 6 capítulos en `data/story.json` (`0..5`).
- **Arcade Equipos**: 6 combates en `data/campaigns.json`, pero solo 4 capítulos en `data/story.json` (`0..3`); faltan capítulos `4` y `5` para Equipos (`TODO: VERIFICAR`). Además `_fixes` deja pendiente confirmar el reemplazo `don_pepe -> cartel`.
- **Cinemáticas individuales**: 41/41 presentes, pero **8 marcadas provisionales** con texto neutro (`joven_kof`, `personaje_maestro`, `peleadora`, `marta_tere`, `chimuelo`, `el_dengue`, `el_prisionero`, `el_patron`).

### G. PWA y Caché Offline (`sw.js`, `data/offline_assets.json`)
- **`sw.js`**: actualmente es un service worker mínimo de desarrollo (5 líneas) que **no cachea ningún recurso**; por lo tanto, `game.html` **no funciona offline en navegador** tras la primera carga. (En el APK Android no afecta porque los archivos van empaquetados localmente en `assets/`.)
- **`data/offline_assets.json`**: lista 385 archivos (todos existentes en disco), pero **omite 45 archivos de ejecución críticos**, incluyendo `game.html`, `index.html`, `manifest.webmanifest`, `assets/icons/icon-192.png`, `assets/icons/icon-512.png`, todos los `engine/*.js`, todos los `data/*.json` y `styles/*`.

---

## 5. Tabla de Prioridades de Faltantes y Decisiones

| Prioridad | Asset / Elemento faltante | Personaje / Escenario / Cinemática afectado | ¿Existe fuente original? | ¿Puede derivarse técnicamente? | ¿Necesita arte nuevo? | ¿Necesita decisión del usuario? | Prueba que lo validará |
|---|---|---|---|---|---|---|---|
| **P0 (Alta)** | Archivo faltante `sources/entregas_2026-12-14/Ligero_parte_2.zip` + entrega pendiente "Ligero parte 1" (6 personajes) | Integridad del manifiesto (`MANIFEST_SHA256.txt`) y regeneración con `tools/integrar_ligero_20261214.py` | No presente en el workspace (solo `ORIGEN_SHA256.txt`) | No | Sí (si existe Parte 1) | Sí (subir ZIP original o actualizar manifiesto) | `sha256sum -c MANIFEST_SHA256.txt` |
| **P0 (Alta)** | Resolución de conflictos de nombres y canon (10 IDs + 3 personajes sin nombre) | `cartel`, `tatuado`, `luchador_v2`, `diego_cancha`, `pocheche`, `pocheche_tijeras`, `gordo`, `personaje_08`, `cadena`, `regente`, `joven_kof`, `personaje_maestro`, `peleadora` | N/A (metadatos) | Sí (actualizando `roster.json` y aliases tras aprobación) | No | **Sí — bloqueante** (`TODO: VERIFICAR`) | `node tools/audit.mjs` + `node tools/estilos_test.mjs --rapido` |
| **P1 (Alta)** | Poses faltantes: caminar, `hurt`, caída, `down`, `recovery_pose`, `victory_pose` y `dizzy` propios | `marta_tere`, `chimuelo`, `el_dengue`, `el_prisionero`, `el_patron` (+ `chimuelo#oscuro`) | No (`TODO: VERIFICAR — falta hoja fuente aprobada`) | No (sin inventar poses) | **Sí** | Sí (aprobar hojas nuevas o mantener provisionales) | `node tools/audit.mjs` + `node tools/trajes_test.mjs` |
| **P1 (Alta)** | Poses oscuras faltantes (caminar, correr, `hurt`, caída, `down`, `recovery`, `victory`, `dizzy`) | Trajes alternos `gasu_harlequin#oscuro` y `luchador_v2#oscuro` | No (la lámina no las trae) | No | **Sí** | Sí (aportar hojas o aceptar cambio temporal al traje original) | `node tools/trajes_test.mjs` |
| **P1 (Alta)** | Precarga offline real en `sw.js` y sincronización de `data/offline_assets.json` (faltan 45 archivos críticos) | PWA web completa (`game.html`, `engine/`, `data/`, `styles/`, iconos) | Sí (todos los archivos existen en disco) | **Sí** | No | Sí (confirmar paso a Fase 10 PWA/offline) | Verificación de `offline_assets.json` + carga offline en navegador (Chromium) |
| **P1 (Media-Alta)** | Pruebas en Android físico, controles táctiles y Reto Bluetooth + verificación de balance (`tempo`, `comboRamp`, `config.balance`, jefes) | Todo el juego en Android (`MainActivity.java`, `BtLink.java`, `pg_touch.js`, `pg_sim.js`) | Sí (APK debug compilado y verificado) | No en contenedor (sin ADB/móvil físico) | No | Sí (requiere prueba del usuario en teléfono real: `TODO: VERIFICAR jugando en Android`) | Instalación de `app-debug.apk` en teléfono real + prueba 2 teléfonos BT |
| **P2 (Media)** | 22 archivos WAV oficiales (19 SFX + 3 pistas musicales) + normalización de 15 muestras en clipping de `intro_narration_es_mx.wav` | Audio global (combate, menú, jefe final, cinemática inicial) | Solo `intro_narration_es_mx.wav` | Solo revisión/normalización del WAV existente; los 22 faltantes NO deben inventarse | **Sí** (audio real del usuario) | Sí (aportar los 22 WAV o mantener respaldo procedural) | Auditoría WAV + regeneración de `assets/audio/audio-index.json` |
| **P2 (Media)** | Clips faltantes puntuales en luchadores existentes (`crouch_guard` en `wasita`; `hurt` en `morado`, `morado_urbano`, `negrito_nito`; `victory_pose` propio en `cochibomba`) | `wasita`, `morado`, `morado_urbano`, `negrito_nito`, `cochibomba` | Revisar hojas/atlas existentes (`TODO: VERIFICAR`) | Parcial (solo si ya existen cuadros sin mapear en sus atlas) | Sí si no existen cuadros en atlas | Sí | `node tools/audit.mjs` + inspección visual |
| **P2 (Media)** | Historia faltante en Arcade Equipos (capítulos 4 y 5), reemplazo `don_pepe -> cartel`, y 8 expedientes/cinemáticas provisionales | `data/story.json`, `data/campaigns.json`, `data/fighter_cinematics.json` | No | No (prohibido inventar narrativa) | No | **Sí** (guion y relaciones confirmadas por el usuario) | `node tools/audit.mjs` + revisión de campañas |
| **P3 (Baja)** | Poses de entrada/burla (`intro`/`taunt`) para los 36 luchadores que hoy entran en guardia | Encuentro pre-ronda 1 (`pg_render.js`) | No (solo 5 tienen pose propia) | No | Sí (opcional) | Sí | `node tools/estilos_test.mjs --rapido` |
| **P3 (Baja)** | Halos de luz en 6 escenarios (`oxxo_guadalajara_2`, `pemex_guadalajara_2`, y los 4 escenarios de 4 capas) | `data/stages.json` | Sí (las imágenes de los escenarios ya existen) | **Sí** (medición de luminancia como `luces_fondos_impacto_20261213.py`) | No | Sí (confirmar si se desean halos en esos escenarios) | `node tools/audit.mjs` + inspección visual |
| **P3 (Baja)** | 3 avisos `[REF]` heredados en metadatos `"source"` (`nadia`, `regente`, `tobi`) | Solo logs de `tools/audit.mjs` | N/A | **Sí** (ajustando texto documental o filtro en `audit.mjs`) | No | Sí (opcional; no afecta ejecución) | `node tools/audit.mjs` (0 avisos) |
| **P3 (Archivado)** | `nina_kof` (`needs_data`) y `mateo_alcaide` (`needs_atlas`) | Roster no jugable | `nina_kof` ya vive jugable como `sofi`; `mateo_alcaide` superado por `mateo` | No aplica | No | Mantener fuera del roster jugable salvo orden contraria | `node tools/audit.mjs` |
