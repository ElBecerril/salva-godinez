# QA en Windows de SalvaGodinez 2.10.0 (instructivo para Claude Code)

Eres el revisor de QA de la versión **2.10.0** de SalvaGodinez, una caja de herramientas
para Windows (Python + Tkinter, empaquetada con PyInstaller) para oficinistas. La rama es
`release/v2.10.0`. Hasta ahora todo se desarrolló y probó en **Linux**: nunca se ha corrido
en Windows este conjunto de cambios. Tú eres la primera prueba real.

**Tu trabajo: probar a fondo, intentar romperlo, auditarlo y entregar un reporte.**
No arregles nada por tu cuenta (salvo que se indique): reporta. El reporte lo leerá otra
sesión de Claude en Linux que sí tiene el contexto del proyecto.

## Reglas (importantes)
- **No hagas `git push`, no crees tags, no toques `master`, no publiques releases.**
- **No pegues datos reales en el reporte**: contraseñas WiFi reales, nombres de redes,
  IPs, nombres de usuario/equipo, rutas con tu nombre. Usa `[REDACTADO]`.
- La herramienta de borrado/limpieza y "Quitar impresoras duplicadas" son **destructivas**:
  pruébalas solo con datos de prueba que tú crees, nunca con tus archivos o impresoras reales.
- Guarda el reporte en `qa/REPORTE_QA_WINDOWS_2.10.0.md` (créalo) y **commitéalo solo en una
  rama nueva `qa/reporte-windows-2.10.0`** (sin push). Si no puedes commitear, déjalo en el
  disco y dime la ruta completa.

## Qué cambió en esta versión (lo que más probablemente falla)
1. **Ortografía**: ahora TODO el texto visible lleva tildes, ñ, ¿ y ¡ (antes iba sin
   acentos a propósito por la consola vieja). **Riesgo #1 en Windows**: ¿se ven bien en la
   consola del modo texto (`--consola`) en cmd.exe, PowerShell 5.1 y Windows Terminal?
   ¿salen `?`, `Ã³` o cuadritos? ¿se rompe algún borde de tabla de `rich`? ¿se cortan textos
   en botones por ser más largos?
2. **Interfaz nueva (azul petróleo)** con pantalla de Inicio, barra lateral con iconos PNG
   (1x y @2x para pantallas al 125/150 %), y **PDF con su propia sección**.
3. **Editar PDF > Agregar páginas** (desde otros PDF o fotos) y **Word/Excel/PowerPoint a PDF
   por lote** (requiere Office instalado; usa PowerShell/COM).
4. Icono de la tacita en la ventana y la barra de tareas.
5. Versión `__version__ = "2.10.0"` y el actualizador integrado.

## Preparación
```powershell
git fetch --all
git checkout release/v2.10.0
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt pyinstaller
```
(Si usas otra versión de Python, anótala en el reporte.)

## Fase 1: pruebas automáticas
Cada archivo de `tests/` es un script (no usa pytest):
```powershell
Get-ChildItem tests\test_*.py | ForEach-Object { Write-Host "== $($_.Name)"; python $_.FullName 2>&1 | Select-String "FAIL|RESULTADO|Error" }
```
- Esperado en Linux: **todo verde**. (`test_gui_layout` tenía 3 fallos de botones cortados a
  tamaño mínimo — Unir Excel "Elegir...", Compartir impresora "Dejar de compartir", Contraseñas
  "Copiar" — que se arreglaron en esta rama dejando que el campo de texto ceda espacio.)
  `test_file_unlocker`, `test_net_drive` y `test_wifi_passwords` **no corren en Linux**
  (usan `subprocess.CREATE_NO_WINDOW`). **En Windows esos tres SÍ deben correr**: son los que
  más cambiaron de texto. Reporta cualquier FAIL con la línea exacta.
- `test_gui_layout` en Windows (Segoe UI real): reporta TODOS sus fallos, no solo los 3 de
  arriba. Pruébalo también con escala de pantalla 100 %, 125 % y 150 %.
- Corre `python tests\test_ortografia.py`.
- **Confirma en pantalla** que los 3 paneles arreglados ya no cortan su botón a 900x560, a
  100/125/150 % de escala: Unir Excel ("Elegir..." en las dos pestañas), Compartir impresora
  ("Dejar de compartir") y Generar contraseñas ("Copiar").

## Fase 2: ejecutar desde código y desde el .exe
1. `python main.py` (ventana) y `python main.py --consola` (modo texto).
2. Compila el .exe como lo hace el CI: revisa `.github/workflows/release.yml` y usa el mismo
   comando de PyInstaller con `SalvaGodinez.spec`. Verifica que el .exe **incluya los iconos**
   (`gui/assets/*.png` y `SalvaGodinez.ico`): ábrelo y comprueba que la barra lateral y el
   Inicio muestran sus iconos y que la ventana trae la tacita, no la pluma de Tk.
   **Si los PNG no entran al .exe la app abre SIN iconos y sin avisar** (ninguna prueba lo
   detecta): revisa los iconos de la barra lateral, los de las tarjetas de Inicio y que
   se vean nítidos a 150 % (variantes @2x).
3. Abre el .exe en una PC/usuario sin Python si puedes. Anota si SmartScreen o el antivirus
   lo marcan.

## Fase 3: recorrido manual completo (ventana)
Para CADA pantalla/herramienta (hay 6 categorías: Archivos de Word y Excel, Impresoras,
USB/WiFi/Red, Limpieza, PDF, Calculadoras): ábrela, usa el camino feliz, y luego intenta romperla.
Revisa en cada una: ortografía (tildes faltantes, errores, palabras mal acentuadas),
textos cortados o encimados, botones que no caben, mensajes de error claros en español,
que **nunca borre ni sobrescriba sin confirmación explícita**.

Casos a forzar:
- **Nombres difíciles**: archivos y carpetas con `ñ`, tildes, espacios, emojis, `&`, `'`,
  `%`, `[ ]`, `$`, paréntesis; rutas largas (>260 caracteres); rutas UNC `\\servidor\carpeta`;
  OneDrive; unidades de red. (Riesgo de inyección en los scripts de PowerShell: prueba un
  nombre como `a'; calc; '.pdf` y `$(calc).xlsx`. No debe ejecutar nada.)
- **PDF**: corrupto, vacío (0 bytes), cifrado con contraseña, cifrado AES, protegido solo
  contra edición, muy grande, con formularios, escaneado, con nombre ñ. Unir/dividir/rotar/
  agregar páginas (con PDF y con fotos JPG/PNG/WEBP, una de celular rotada), PDF a Word, PDF a
  imágenes. Un PDF malo en medio de un lote no debe tumbar el resto. Nunca debe pisar el original.
  Para **Agregar páginas con fotos** prueba también: JPG de celular con orientación EXIF girada
  (agregada junto a una página vecina rotada 90°), PNG con transparencia, imágenes en CMYK y en
  escala de grises de 16 bits, y una foto enorme.
- **Office a PDF por lote**: con Office instalado; sin Office; archivo protegido con contraseña
  (no debe colgarse); archivo abierto en Word; lote de 10 mezclando .docx/.xlsx/.pptx.
- **Sin permisos de administrador** vs. como administrador (las herramientas `admin` deben
  avisar claro cuando falta).
- **Ventana pequeña** (900x560, el mínimo) y maximizada; escala 125/150 %; cambiar de monitor.
- **Doble clic rápido, cerrar la ventana a mitad de una operación, cancelar**.
- Calculadoras fiscales (finiquito, sueldo neto, retenciones, RESICO): prueba valores
  normales, extremos, vacíos, negativos, con coma/punto decimal. **Son dinero real**:
  verifica algunos resultados a mano.
- Actualizador: la app compara contra la última release de GitHub (v2.9.5). Con
  `__version__ = 2.10.0` no debe ofrecer "actualizar" a la 2.9.5. Anota qué avisa.
- Mensajes de error de Office (Word/Excel abiertos o protegidos) con acentos: deben verse bien,
  sin `�`. (Se agregó `[Console]::OutputEncoding = UTF8` al script de PowerShell; confirma.)

## Fase 4: modo texto (`--consola`)
Recorre TODOS los menús. Prueba en **cmd.exe**, **PowerShell 5.1** y **Windows Terminal**.
Busca: caracteres rotos al acentuar, bordes de tablas desalineados, `?` en lugar de `ó`,
excepciones de `UnicodeEncodeError`, prompts que no aceptan la entrada acentuada, y la
salida cuando se redirige a archivo (`python main.py --consola > salida.txt`) y cuando la
consola está en cp437/cp850 (`chcp 850` y luego correr). Si truena con una tilde, es bug
**crítico**: anota el comando exacto.

## Fase 5: auditoría de seguridad y robustez
- Inyección de comandos/argumentos en todo lo que llama a PowerShell, `cmd`, `net`,
  `netsh`, `vssadmin`, `chkdsk`, `wmic` con datos del usuario (nombres de archivo,
  nombres de impresora, SSID, rutas).
- Path traversal / sobrescritura: ¿alguna herramienta escribe fuera de donde debe o pisa un
  archivo existente? (`tools/_file_helpers.safe_output_path` debería evitarlo.)
- Manejo de archivos corruptos/enormes: cuelgues, memoria, ventana congelada (la UI no debe
  bloquearse; el trabajo va en segundo plano).
- Secretos: la herramienta de WiFi muestra contraseñas reales: verifica que no se guarden en
  logs ni archivos temporales sin avisar.
- Verificación de firma/hash del actualizador (`tools/minisign_verify.py`, `tools/updater.py`):
  lee el código y busca debilidades (no lo ejecutes contra red real si no hace falta).
- Dependencias: `pip list --outdated` y `pip-audit` (si lo puedes instalar) sobre
  `requirements.txt`.

## Formato del reporte
Archivo `qa/REPORTE_QA_WINDOWS_2.10.0.md` con:
1. **Resumen ejecutivo** (5 líneas): ¿está listo para publicarse? Sí / Sí con arreglos / No.
2. **Entorno**: versión de Windows, Python, Office instalado, escala de pantalla, terminal,
   si hay antivirus (nombre/versión).
3. **Resultados de tests** (tabla: archivo, resultado, fallos con línea).
4. **Hallazgos**: tabla con `ID | Severidad (Crítico/Alto/Medio/Bajo) | Pantalla/herramienta |
   Qué pasa | Pasos exactos para reproducir | Esperado | Evidencia (texto del error) |
   Arreglo sugerido (archivo:línea si lo sabes)`.
5. **Ortografía**: lista de textos con tildes faltantes o mal puestos (pantalla + texto).
6. **Lo que SÍ funcionó** (para saber qué quedó cubierto) y **lo que no pudiste probar** y por qué.
7. **Capturas**: guárdalas en `qa/capturas/` con nombre descriptivo (sin datos personales).
