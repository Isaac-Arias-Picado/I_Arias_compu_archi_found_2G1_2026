"""Adaptador de ArquiLab. Una sesión por pestaña y una respuesta JSON por línea."""
import base64
import json
import sys
from pathlib import Path
from functools import partial
from time import monotonic
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cpu.base import DEFAULT_MAX_CYCLES
from cpu.multiciclo import Multiciclo
from cpu.pipeline import Pipeline
from cpu.uniciclo import Uniciclo
from isa.assembler import assemble

sessions = {}
MODELS = {"single": Uniciclo, "multi": Multiciclo, "stall": Pipeline,
          "forward": partial(Pipeline, forwarding=True)}


def matches_event(cpu, selection):
    return any(selection in ("any", event["kind"], event.get("resolution", ""))
               for event in cpu.hazards)


def step(cpu):
    cpu.step()
    if cpu.cycle >= DEFAULT_MAX_CYCLES and not cpu.halted:
        cpu.stop(fault="Límite de ciclos excedido")


def handle(request):
    now = monotonic()
    for key, (_, last_used) in list(sessions.items()):
        if now - last_used > 3600:
            del sessions[key]
    action = request["action"]
    key = request.get("session")
    if action == "run_pair":
        keys = request.get("sessions", [])
        if len(keys) != 2 or keys[0] == keys[1] or any(k not in sessions for k in keys):
            raise ValueError("Reiniciá la comparación para cargar las dos sesiones.")
        processors = [sessions[k][0] for k in keys]
        while True:
            active = [cpu for cpu in processors if not cpu.halted]
            if not active:
                break
            for cpu in active:
                step(cpu)
            if any(matches_event(cpu, request.get("stop_on", "off")) for cpu in active):
                break
        return {"results": [snapshot(k, cpu) for k, cpu in zip(keys, processors)]}
    if action == "assemble":
        program = assemble(request["source"])
        if not program.text:
            raise ValueError("El programa no contiene instrucciones.")
        model = request.get("model", "single")
        if model not in MODELS:
            raise ValueError("Microarquitectura no disponible.")
        cpu = MODELS[model](program)
        if key not in sessions:
            if len(sessions) >= 64:
                raise ValueError("Demasiadas sesiones activas.")
            key = uuid4().hex
    else:
        if key not in sessions:
            raise ValueError("La sesión venció. Volvé a ensamblar el programa.")
        cpu = sessions[key][0]
        if action == "step":
            step(cpu)
        elif action == "run":
            stop_on = request.get("stop_on")
            if isinstance(cpu, Pipeline) and stop_on in ("data", "control", "forward", "any"):
                while not cpu.halted and cpu.cycle < DEFAULT_MAX_CYCLES:
                    cpu.step()
                    if matches_event(cpu, stop_on):
                        break
                if not cpu.halted and cpu.cycle >= DEFAULT_MAX_CYCLES:
                    cpu.stop(fault="Límite de ciclos excedido")
            else:
                cpu.run()
        elif action == "reset":
            cpu.reset()
        else:
            raise ValueError("Operación desconocida.")
    return snapshot(key, cpu)


def snapshot(key, cpu):
    sessions[key] = (cpu, monotonic())
    frame = cpu.snapshot()
    frame["memory"] = base64.b64encode(frame["memory"]).decode("ascii")
    frame["fregs"] = [f"{bits:016X}" for bits in frame["fregs"]]
    return {"session": key, "frame": frame}


if __name__ == "__main__":
    for line in sys.stdin:
        try:
            result = handle(json.loads(line))
        except Exception as error:
            result = {"error": str(error)}
        print(json.dumps(result, ensure_ascii=True), flush=True)
