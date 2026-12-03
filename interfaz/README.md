# Interfaz del simulador RISC-V

Aplicación local para ensamblar y ejecutar programas RISC-V en los motores Python uniciclo, multiciclo, segmentado con esperas y segmentado con adelantamiento.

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

El botón **Modo oscuro** de la barra superior cambia entre el fondo azul profundo y el tema claro. La aplicación recuerda la elección en este navegador.

## Ejecutar programas

El inicio y el selector de programas ensamblan automáticamente el ejemplo elegido. El catálogo incluye suma y memoria, lógica y desplazamientos, saltos, multiplicación/división y **Atómicas y punto flotante**. Este último combina instrucciones comprimidas de 16 bits con instrucciones de 32 bits. Usa `lr.w` y `sc.w` para guardar 7 en la dirección 128 y la FPU para devolver 14 en `a0`. Al avanzar por ciclos, el diagrama resalta el generador de inmediatos (ImmGen), el banco de registros flotantes (Regs. FP) y la FPU cuando el motor los utiliza. También se pueden cargar archivos locales. Cada clic en **Un ciclo** avanza el motor Python. **Inspector** muestra los registros y la memoria y **Historial** conserva las últimas diez ejecuciones individuales y las últimas diez comparaciones A/B completadas en este navegador.

En los dos procesadores segmentados, cada paso muestra la actividad del ciclo completado en IF, ID, EX, MEM y WB. **Pausar en riesgo** permite detener la reproducción o la ejecución completa al encontrar una dependencia de datos o una redirección de control. Una palabra especulativa que aún no tiene una instrucción válida se presenta en hexadecimal.

En **Comparar**, el modo Python abre el mismo programa en los dos segmentados. Podés cambiar el programa y el modelo de cada lado, reproducirlos al mismo ritmo y detener ambos en el ciclo del primer evento seleccionado. Al adelantar un dato se indica su registro, la etapa de origen y la instrucción que lo consume en EX. El inspector permite consultar registros, código y memoria de A o B.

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
