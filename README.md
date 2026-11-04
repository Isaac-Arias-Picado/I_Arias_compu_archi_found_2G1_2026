# Proyecto Grupal 2 — Simulación de procesadores básicos

## Información general

- **Curso:** Computación y Arquitectura
- **Profesor:** Luis Chavarria Zamora
- **Fecha de asignación:** 3 de noviembre de 2026
- **Fecha de entrega:** 3 de diciembre de 2026
- **Repositorio:** `I_Arias.compu.archi_found.2G1.2026`
- **URL:** `https://github.com/Isaac-Arias-Picado/I_Arias_compu_archi_found_2G1_2026.git`
- **Visibilidad:** Privado
- **Acceso del profesor:** `compu-archi-found-2S2026`
- **Lenguaje principal:** Python
- **Integrantes:** 4

## Integrantes

| Nombre completo | Carné | Rol inicial |
|---|---|---|
| Isaac Arias Picado | TBD | TBD |
| Byron Josué Bolaños Porras | TBD | TBD |
| Isaac Marin Sirias | TBD | TBD |
| Jose Andres Chavarria Gamboa | TBD | TBD |

## Descripción

Sistema completo desarrollado en Python que simula el comportamiento de procesadores básicos con arquitectura RISC-V RV32GC. El sistema permite ejecutar dos versiones del procesador de forma simultánea, visualizar el ciclo de ejecución, el PC, los registros, la memoria, las etapas del pipeline, los riesgos y las métricas de ejecución.

No se permite usar Ripes ni otro simulador ya implementado para la presentación. El sistema debe ser desarrollado por el grupo.

## Objetivos

- Implementar un set de instrucciones RV32GC.
- Cargar y ejecutar código ensamblador generado por GodBolt con RISC-V `rv32gc clang`.
- Simular procesador uniciclo, multiciclo, segmentado con stalls y segmentado con forwarding.
- Ejecutar dos versiones del procesador simultáneamente.
- Mostrar gráficamente los módulos de hardware y cuándo se utilizan.
- Mostrar la resolución de riesgos de datos y de control.
- Visualizar las cinco etapas del pipeline: IF, ID, EX, MEM, WB.
- Mostrar al menos tres métricas por ejecución, con dos columnas por ejecutarse dos procesadores al mismo tiempo.
- Mostrar historial de las últimas 10 ejecuciones por procesador, es decir, 20 registros.
- Permitir ejecución step by step, ejecución temporizada por ciclo y ejecución completa.
- Mostrar ciclo de ejecución, tiempo desde la primera instrucción, PC, registros, memoria desde 0 hasta la última celda y ubicación de cada instrucción en el pipeline.

## Alcance inicial

- **Set de instrucciones:** RV32GC, subconjunto inicial `TBD`.
- **Procesadores a implementar:** uniciclo, multiciclo, segmentado con stalls y segmentado con forwarding.
- **Procesadores simultáneos:** `TBD`.
- **Modos de ejecución:** step by step, ritmo por ciclo y ejecución completa.
- **Métricas:** `TBD`.
- **Latencias realistas:** `TBD`, con referencias al estado del arte.

## Arquitectura general

```text
Usuario
  ↓
Interfaz gráfica
  ↓
Cargador de ensamblador / memoria
  ↓
Simulador de procesador
  ↓
Módulos: PC, registros, ALU, memoria, control, pipeline, hazards
  ↓
Visualización y métricas