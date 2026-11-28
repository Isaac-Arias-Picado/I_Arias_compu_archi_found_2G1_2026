# Interfaz del simulador RISC-V

Aplicación local para ensamblar y ejecutar programas RISC-V en el uniciclo y el multiciclo Python del proyecto.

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

El uniciclo y el multiciclo están habilitados. Los modelos segmentados figuran como pendientes hasta que sus motores implementen la ejecución.

La ejecución requiere Python 3 compatible con el simulador. Node invoca `python` en Windows y `python3` en otros sistemas. Se puede indicar la ruta del ejecutable mediante `ARQUILAB_PYTHON` antes de iniciar Node o guardarla en `configuracion/python.txt` en la raíz del repositorio (configuración local ignorada por Git).

Los programas de ejemplo están en public/programs.js. La interfaz obtiene los resultados del servidor local.