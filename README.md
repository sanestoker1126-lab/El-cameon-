# Legend of Presos — El Escape de Puente Grande · Edición Consolidada

Juego de pelea 2D estilo KOF con simulación determinista a 60 Hz (PixiJS v8 local), ambientado en Guadalajara y el
CEFERESO N.º 2 de Puente Grande, Jalisco.

Base: `sanestoker1126-lab/King`, rama `ccr-f312e5dd-m4ve03`, commit `eb6dda094e6853ddfd9141bc0ad829ec088c9840` (16-11-2026).
Esta edición (2026.11.18) consolida sobre esa base todas las mejoras de presentación, combate y contenido.

**Actualización 2026.12.13:** se le sumó lo nuevo de esa misma rama de `King` hasta el commit `27bd23e` (12-12-2026)
que mejora el juego, se mejoró el Modo Vestía de La Sofi y los fondos. Detalle, decisiones y pendientes:
[`CAMBIOS_2026-12-13.md`](CAMBIOS_2026-12-13.md).

## Cómo ejecutar

Proyecto web **Node.js sin dependencias externas** (Node ≥ 20):

| Comando | Qué hace |
|---|---|
| `npm start` / `npm run dev` | Servidor y vista previa en `http://localhost:3000` (o `PORT`) |
| `npm test` | Auditoría completa (ver abajo). Sale con código 1 si encuentra un problema |
| `npm run test:quick` | La misma auditoría con combates más cortos |
| `npm run test:vestia` | Prueba del Modo Vestía de La Sofi con el motor real (comando, MAX, una vez por ronda, determinismo) |
| `npm run test:golpes` | Golpes agachados, Gancho de cerca, guardia de pie, daño agachado, carrera animada y secuencias con arte propio |
| `npm run test:estilos` | Encuentro antes de la ronda 1 (duración, saltar, CPU quieta) y estilos de pelea de la CPU: mide qué hace cada estilo, equilibrio y determinismo (~2 min; `--rapido` ~10 s) |
| `npm run test:trajes` | Trajes alternos (solo visuales: mismos golpes, cuadros y combate idéntico con y sin traje) y los personajes nuevos El Prisionero y El Patrón |
| `npm run build` | Copia solo los archivos de ejecución a `dist/` para publicación estática |

Abrir `/` o `/game.html`. **No** abrir los HTML con `file://`. Con `?diag=1` se ve el panel de diagnóstico en pantalla.

## Qué incluye la Edición Consolidada

**Presentación**
- Cinemática de apertura «película» en 6 actos (`CineDirector`): escenarios parallax reales, luchadores animados, lluvia,
  reflectores de torre, estrobos de patrulla, destellos anamórficos, capítulos navegables y botón «Omitir película».
- Pantalla de inicio, menú principal y selector de luchadores rediseñados: paleta oscura Jalisco Noir / Puente Grande,
  carrusel compacto a 60 FPS (arrastre, rueda, ‹ ›) y vista de rejilla.
- Pantalla VS con insignias de expediente (REO · SECTOR) e iluminación carmesí/dorada.
- Modo Arcade con 6 capítulos de historia (`data/story.json`) presentados como escenas animadas antes de cada combate.

**Combate, Partículas, Cámara y Efectos Especiales (los 39 luchadores jugables)**
- Sistema físico de partículas (`engine/pg_fx.js`): pool reciclado en 4 capas (fondo/frente × normal/aditivo), chispas direccionales con estiramiento por velocidad, arcos de tajo en impactos fuertes, grietas y escombros con rebote al suelo en caídas, cristales de rotura de guardia, polvo al correr/rodar, plumas y estrellas celestiales, estela luminosa en proyectiles, cámara lenta de partículas durante el hitstop y brasas ambientales nocturnas.
- Cámara dinámica (`PGFx.Camera`): resorte críticamente amortiguado, seguimiento vertical en launchers/combos aéreos, *punch-zoom* y tirón de foco en impactos, rebote vertical en caídas al piso, plano holandés con acercamiento dramático en K.O. y sacudida orgánica suave sin mostrar jamás bordes vacíos.
- Efectos especiales de pantalla (`PGFx.Screen`): viñeta Jalisco Noir con pulso carmesí al bajar de 25 % de vida, franjas de cine dinámicas en súpers/ocultos/agarres, líneas de velocidad radiales en congelamientos y K.O., destellos de borde en contragolpes y remates ×3, halo celestial en Arcanos Ocultos, 5 estelas aditivas por luchador e *impact frames* (negativo breve) en súpers y K.O.
- Especiales secuenciales de 3 etapas (`seq_1 → seq_2 → seq_3`, comando ↓↙← + P y luego P/K al conectar).
- Normales de comando (→ + P / → + K), súper y Arcano Oculto (Modo MAX) para todos, con árboles `cancelInto` completos.
- Arcanos Ocultos con coro angelical sintetizado, estallido celestial, plumas de luz y banner de retrato (Cut-In).
- HUD renovado: barras segmentadas, marco obsidiana/carmesí/oro, indicador MAX.
- Clip de mareo animado (`dizzy`) en los 39 luchadores, hecho solo con cuadros existentes de cada atlas.
- La IA de la CPU usa las secuencias de 3 etapas.

**Compatibilidad**
- El protocolo del Reto Bluetooth pasa a `VERSION = 2`: dos teléfonos con versiones distintas reciben aviso en vez de
  desincronizarse.

## Auditoría (`npm test`)

`tools/audit.mjs` comprueba:
1. Sintaxis de todos los scripts del motor.
2. Que los 155 JSON sean válidos.
3. Que toda ruta de recurso citada en código, CSS, HTML y datos exista (los FX `runtime:false` y los inventarios
   heredados `runtime_manifest.json` / `offline_assets.json` no los carga el motor y se omiten).
4. Integridad de cada luchador: atlas, cuadros dentro de la hoja, clips de cada movimiento, `cancelInto`, entradas,
   súper, oculto y secuencia de 3 etapas.
5. Historia y escenarios.
6. Un combate CPU vs CPU por luchador, jugado dos veces con la misma semilla: sin errores, sin valores no numéricos,
   `MatchState` serializable e idéntico en ambas corridas (determinismo).

## Notas

- Se conservan `assets/`, `data/`, `engine/`, `styles/` y las entradas `index.html` / `game.html` con rutas relativas.
- El proyecto APK/Bluetooth nativo no está incluido; la vista web no prueba Bluetooth nativo.
- Los cuadros de mareo generados reutilizan poses de golpe existentes: si llega arte de mareo dedicado, basta con
  reemplazar el clip `dizzy` del `.char.json` correspondiente.
