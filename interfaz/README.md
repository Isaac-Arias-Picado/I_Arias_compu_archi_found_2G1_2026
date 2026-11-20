# Interfaz del simulador RISC-V

Aplicación web local para comparar dos modelos de procesador. En esta primera etapa, los controles reproducen trazas de demostración en el navegador. La conexión al simulador Python queda para la siguiente etapa.

[Ver la comparación en el ciclo 4](vista-previa.jpg)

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

## Usar la demostración

Seleccionar un programa de ejemplo y dos modelos. Avanzar la comparación para observar los módulos activos, las etapas, los registros, la memoria y las métricas. El historial conserva las últimas diez comparaciones completadas en el navegador. La carga de un archivo de ensamblador permite revisar su contenido localmente, y los resultados de ejecución disponibles en esta fase corresponden a los ejemplos.

En **Dependencia de datos**, los dos modelos segmentados calculan la misma suma. Con **Pausar en riesgo → De datos**, al pulsar **Completar** la comparación se detiene en el ciclo 3. Un ciclo después se ve la espera de A junto al adelantamiento de B. Los otros ejemplos muestran un salto tomado y una carga seguida de un uso inmediato. Las latencias de las tres trazas son ilustrativas.

## Desarrollo

En `public/`, `demo.js` proporciona las trazas, `app.js` controla la reproducción y `views.js` dibuja el estado de cada modelo. El servidor `server.mjs` sirve estos recursos en la dirección local. Para ejecutar las pruebas desde `interfaz/`:

```sh
npm test
```
