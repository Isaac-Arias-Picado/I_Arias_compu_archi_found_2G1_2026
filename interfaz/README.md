# Interfaz del simulador RISC-V

Aplicación local para ensamblar y ejecutar programas RISC-V en los motores Python uniciclo, multiciclo y segmentado con esperas.

## Iniciar

Con Node.js 18 o posterior y npm, desde la raíz del repositorio:

```sh
cd interfaz
npm start
```

Abrir [la aplicación local](http://127.0.0.1:4173). Para detenerla, pulsar Ctrl+C en la terminal. El proyecto usa los módulos incluidos en Node.js y el navegador, así que se puede iniciar directamente después de clonar el repositorio.

Si el puerto está ocupado, en PowerShell se puede elegir otro:

```powershell
$env:PORT = "4174"
npm start
```

## Ejecutar programas

El inicio y el selector de programas ensamblan automáticamente el ejemplo elegido. El catálogo incluye suma y memoria, lógica y desplazamientos, saltos y multiplicación/división. También se pueden cargar archivos locales. Cada clic en **Un ciclo** avanza el motor Python. **Inspector** muestra los registros y la memoria y **Historial** conserva las últimas diez ejecuciones completadas en este navegador.

En **Segmentado con esperas**, cada paso muestra la actividad del ciclo completado en IF, ID, EX, MEM y WB. **Pausar en riesgo** permite detener la reproducción o la ejecución completa al encontrar una dependencia de datos o una redirección de control. Una palabra especulativa que aún no tiene una instrucción válida se presenta en hexadecimal.

En **Comparar**, el modo Python abre el mismo programa en uniciclo y segmentado con esperas. Se puede cambiar cualquiera de los programas o modelos. El adelantamiento sigue disponible únicamente en las trazas de demostración.

La ejecución requiere Python 3 compatible con el simulador. Node invoca `python` en Windows y `python3` en otros sistemas. Se puede indicar la ruta del ejecutable mediante `ARQUILAB_PYTHON` antes de iniciar Node o guardarla en `configuracion/python.txt` en la raíz del repositorio (configuración local ignorada por Git).

Los programas de ejemplo están en public/programs.js. La interfaz obtiene los resultados del servidor local.

## Cargar un archivo C

Desde **Programa → Abrir C o ensamblador**, elegí un archivo `.c` con `int main(void)`. ArquiLab compila C17 a ensamblador RV32GC con Clang local y carga el resultado en el procesador seleccionado. El editor muestra el ASM que se ejecuta. En **Inspector → C original** podés consultar el archivo de entrada. Los errores de Clang indican la línea y columna del código C.

Para probarlo, abrí `tests/programs/suma_cuadrados.c` y pulsá **Completar**. El resultado esperado en `a0` es **55**. El ejemplo también se puede elegir en **Comparar** después de importarlo.

La entrada es un archivo autónomo de hasta 1 MiB. Se admiten las cabeceras que trae Clang, como `<stdint.h>`, y funciones definidas en el propio archivo. La ejecución usa la memoria y las instrucciones implementadas por el simulador. El entorno carece de biblioteca C enlazada para servicios como `printf` y `malloc`.

Para habilitar C en otra computadora, ejecutá una vez desde la raíz del repositorio:

```sh
python -m pip install --target configuracion/compilador ziglang==0.14.1
```

También se puede usar Clang con soporte para RISC-V desde el PATH, o seleccionar su ejecutable con `ARQUILAB_CLANG`. El compilador solo se necesita al abrir un archivo C.
