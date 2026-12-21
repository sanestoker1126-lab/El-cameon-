# Legend of Presos — Combate 4 (La Sofi)

- Modo Arcade SOLO / EQUIPOS, cuarto combate: rival `sofi`, stage índice `1`, ID `azul_nocturno`.
- Nuevo escenario: Pabellón Azul (1260 × 540 px; x = -150, suelo de pelea Y = 480).
- Capas reales RGBA: `background` (arte completo), `midground` (niebla/luz), `crowd` (siluetas lejanas), `foreground` (piso).
- Todas las capas en `back`, sin interferir con jugadores, hitboxes o colisiones.
- Efectos visuales de lluvia y relámpago del motor; movimiento determinista.
- Capítulo de historia IV apunta al mismo ambiente.
- `npm run test:quick` revisa sintaxis, referencias, JSON, determinismo y combates.
- Para integrar el paquete PARCHE, copiar `assets/` y `data/` encima de la raíz original conservando sus demás recursos.
