# Crosshair Overlay

Una mira (crosshair) personalizable que se superpone a los juegos en Windows.
Pensada como herramienta de **accesibilidad** para daltonismo y baja visión:
colores de alto contraste, contorno negro y formas configurables.

## Características

- Overlay transparente, **click-through** (no interfiere con el ratón ni el juego) y siempre encima.
- Formas: cruz, cruz + punto, punto, círculo, círculo + punto, cruz + círculo, T y aspa (X).
- **Color totalmente personalizable** + presets de alto contraste pensados para daltonismo (magenta, cian, amarillo, verde lima, etc.).
- **Contorno** (borde negro) para que la mira destaque sobre cualquier fondo — clave para baja visión.
- Ajustes de longitud, grosor, hueco central, tamaño del punto, radio del círculo y opacidad.
- Ajuste fino de posición y selección de monitor.
- **Perfiles** guardables y **atajos de teclado globales**.
- Icono en la bandeja del sistema.

## Requisitos

- Windows 10/11
- Python 3.9 o superior — descárgalo de https://www.python.org/downloads/
  (marca la casilla **"Add python.exe to PATH"** durante la instalación).

## Cómo ejecutarlo

### Opción rápida
Haz doble clic en **`run.bat`**. La primera vez creará un entorno virtual e
instalará las dependencias automáticamente; las siguientes veces solo arranca la app.

### Opción manual (terminal)
```powershell
cd crosshair-overlay
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Atajos de teclado (globales, funcionan dentro del juego)

| Atajo         | Acción                        |
|---------------|-------------------------------|
| `Ctrl+Alt+H`  | Mostrar / ocultar la mira     |
| `Ctrl+Alt+P`  | Cambiar de perfil             |
| `Ctrl+Alt+C`  | Abrir el panel de configuración |

## Consejos para daltonismo / baja visión

- Activa siempre el **contorno negro** (casilla en el panel): hace que el color
  de la mira resalte tanto en zonas claras como oscuras.
- El **magenta (#FF00FF)** y el **cian (#00FFFF)** suelen ser los más visibles
  para el daltonismo rojo-verde (el más común).
- Sube el **grosor** y el **tamaño** si te cuesta localizar la mira.
- Crea un perfil por juego y cámbialos con `Ctrl+Alt+P`.

## Importante: modo de pantalla del juego

Configura tus juegos en **ventana sin bordes (borderless / windowed fullscreen)**.
En **pantalla completa exclusiva** Windows entrega el control total del render al
juego y ningún overlay externo puede dibujarse encima. Casi todos los juegos
modernos tienen la opción "Ventana sin bordes" en sus ajustes de vídeo.

## Crear un .exe autónomo (opcional)

Si quieres un ejecutable que no requiera Python instalado:
```powershell
.venv\Scripts\activate
pip install pyinstaller
pyinstaller --noconsole --onefile --name CrosshairOverlay main.py
```
El `.exe` quedará en la carpeta `dist\`.

## Dónde se guarda la configuración

Los perfiles se guardan en:
`%APPDATA%\CrosshairOverlay\config.json`
