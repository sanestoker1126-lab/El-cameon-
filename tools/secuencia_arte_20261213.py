"""Secuencia de 3 etapas (Edición Consolidada: seq_1 -> seq_2 -> seq_3, ↓↙← + Puño) con ARTE PROPIO de la entrega
(2026-12-13). Lo usan tools/build_personaje_maestro.py y tools/build_peleadora.py con filas de golpes de su atlas que antes
quedaban sin usar. Valores de daño/aturdimiento = los de la Edición Consolidada (iguales para todo el elenco, como el
injerto de consolidación); tiempos = fórmulas de tools/build_frame_data.py (clase "especial"); cajas MEDIDAS del sprite.
Nombres: "Secuencia I/II/III" (PROVISIONALES y descriptivos: la entrega no trae nombres). TODO: VERIFICAR jugando."""
import copy

TPL = {
    1: dict(special=True, seqStage=1, seqNext="seq_2", whiffCancel=True, meterCost=0, guardType="high", damage=16, hitstun=22,
            blockstun=14, hitstop=7, pushHit=3, pushBlock=2, pushY=0, advance=6),
    2: dict(special=True, seqStage=2, seqNext="seq_3", whiffCancel=True, meterCost=0, guardType="high", damage=10, hitstun=24,
            blockstun=15, hitstop=8, pushHit=4, pushBlock=3, pushY=0, advance=7),
    3: dict(special=True, seqStage=3, meterCost=0, guardType="overhead", damage=13, hitstun=26, blockstun=14, hitstop=11,
            pushHit=6, pushBlock=4, pushY=-11, launcher=True, hardKnockdown=True, knockdown=True, advance=6),
}


def aplicar(moves, inputs, specs, measure, nframes, FD, tool):
    """specs = [(clip, hitFrames, modo_de_caja, fila_de_la_entrega)] x 3. Escribe seq_1..seq_3 en moves y ↓↙← + P en inputs."""
    sup = [x["move"] for x in inputs.get("supers", [])]
    C = FD["classes"]["especial"]
    for k, (clip, hf, modo, fila) in enumerate(specs, 1):
        n = nframes(clip); a0, a1 = hf[0], hf[-1]
        if a1 >= n: raise SystemExit("seq_%d: impacto fuera del clip %s" % (k, clip))
        S = max(C["startup"], min(C["startup"] + FD["startupExtraMax"], FD["startupPerPose"] * a0))
        A_ = max(C["active"], a1 - a0 + 1); Rc = max(C["recovery"], n - 1 - a1)
        mv = copy.deepcopy(TPL[k])
        mv.update({"clip": clip, "frames": {"startup": S, "active": A_, "recovery": Rc}, "hitFrames": list(hf), "activeIdx": [a0, a1],
                   "advanceFrames": [0, a1], "cancelWindow": [a0, min(n - 1, a1 + 1)], "cancelFrames": [S + 1, S + A_ + 2],
                   "hitbox": measure(clip, [a0, a1], modo),
                   "name": "Secuencia %s" % ("I" * k) + (" (remate)" if k == 3 else ""),
                   "nameSrc": "PROVISIONAL: nombre descriptivo (la entrega no trae nombres)",
                   "_src": "%s: %s (filas de golpes de la entrega que antes no se usaban)" % (tool, fila),
                   "_timing": "%s: clase especial; daño y aturdimiento = Edición Consolidada (TODO: VERIFICAR jugando)" % tool})
        if len(hf) > 1: mv["multiHit"] = True
        mv["cancelInto"] = (["seq_%d" % (k + 1)] if k < 3 else []) + sup
        moves["seq_%d" % k] = mv
    taken = {(x["motion"], x["button"]) for g in ("specials", "supers", "hidden") for x in inputs.get(g, []) or []}
    motion = next(m for m in ("qcb", "hcb", "hcf") if (m, "punch") not in taken)
    inputs["specials"] = [x for x in inputs.get("specials", []) if x["move"] != "seq_1"] + [{"motion": motion, "button": "punch", "move": "seq_1"}]
    for m in ("heavy_punch", "heavy_kick"):
        if m in moves and "seq_1" not in moves[m].get("cancelInto", []): moves[m].setdefault("cancelInto", []).append("seq_1")
