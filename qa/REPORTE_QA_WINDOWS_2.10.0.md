# Reporte QA Windows: SalvaGodinez 2.10.0 (rama release/v2.10.0, commit a831858)

## 1. Resumen ejecutivo
**Veredicto: SÍ CON ARREGLOS. Los hallazgos H1 a H4 y las 2 erratas ya tienen arreglo en la rama `qa/reporte-windows-2.10.0` (commit de arreglos, sin push). Falta verificar a mano la ventana, Office y la consola real antes de publicar.**
- Los tests automáticos pasan en Windows, salvo `test_ortografia` (2 erratas reales + 4 falsos positivos por Python 3.11).
- **Alto:** `ps_escape` no escapa las comillas tipográficas (“ ” „), que PowerShell trata como comillas. Un nombre de archivo con ellas ejecuta comandos al convertir Office a PDF (reproducido con un comando inocuo).
- **Alto:** `pypdf==6.21.2` tiene 7 CVE (corregidos en 6.21.3 / 6.21.4).
- El `.exe` compila y trae los 30 PNG y el `.ico`.
- **No probado:** la ventana (escalas 125 y 150 %), Office, la codificación de `--consola` en una consola real, PDFs raros.

## 1b. Arreglos aplicados (rama qa/reporte-windows-2.10.0)
| ID | Arreglo | Verificación |
|---|---|---|
| H1 | `utils.ps_escape` escapa con backtick las comillas tipográficas dobles y simples (U+201A-U+201F, U+2018/9) | Nuevo `tests/test_ps_escape.py` (inyecta de verdad en PowerShell, comando inocuo): TODO VERDE |
| H2 | `pypdf` 6.21.2 → 6.21.4 | `pip-audit`: sin vulnerabilidades; test_pdf_open, test_pdf_agregar, test_office_scripts verdes |
| H3 | `asegurar_consola_texto` fija `SetConsoleOutputCP/CP(65001)` | **Sin verificar en consola real** (ver sección 6) |
| H4 | Solo se reconecta stdout/stderr/stdin a CONOUT$/CONIN$ si el flujo no existe o es una consola | `printf '0
' \| python main.py --consola` ahora imprime y lee de la tubería |
| Ortografía | "rápida" (usb_health.py:320) y "todavía" (espacio.py:344) | test_ortografia ya no las marca |
| H5 | Sin cambio de código: eran falsos positivos de Python 3.11 | Confirmado: con Python 3.12.10 `test_ortografia` queda TODO VERDE |

Los 20 scripts de `tests/` terminan con código 0 al correrlos con stdin vacío. Ojo: `test_ortografia` terminó con código 1 (los 4 falsos positivos) al correrlo sin `</dev/null`, y con 0 con `</dev/null`; no investigué esa diferencia.

## 2. Entorno
- Windows 10 Home 10.0.19045. Python 3.11.9 (corrida inicial) y **3.12.10** (instalado después; los 20 tests pasan con ambos, con 3.12 también `test_ortografia`). PyInstaller 6.21.0.
- Office: no verificado (hay carpetas de Office en Program Files, no se probó COM). Antivirus: no revisado.
- Escala de pantalla: la del equipo, solo 1 corrida de `test_gui_layout` (no 100/125/150 por separado).
- Terminal: la herramienta no tiene consola real; las pruebas de `--consola` en cmd/PowerShell/Windows Terminal NO se hicieron.

## 3. Resultados de tests
| Archivo | Resultado |
|---|---|
| test_disk_cleaner, test_file_unlocker, test_gui_calculadoras, test_gui_layout, test_minisign_verify, test_net_drive, test_office_batch, test_office_scripts, test_pdf_agregar, test_pdf_open, test_safe_output_path, test_shadow_copies_parser, test_updater_version, test_usb_backup, test_usb_disinfect, test_usb_eject, test_usb_health, test_wifi_passwords | OK (exit 0) |
| test_ortografia | **FALLA, 6 casos** (ver sección 5) |

`test_file_unlocker`, `test_net_drive` y `test_wifi_passwords` sí corren en Windows y pasan.

## 4. Hallazgos
| ID | Sev. | Herramienta | Qué pasa | Reproducir | Esperado | Evidencia | Arreglo sugerido |
|---|---|---|---|---|---|---|---|
| H1 | **Alto** | `utils.ps_escape` (20 usos: office_to_pdf, printer_share, ghost_printers, file_unlocker, usb_disinfect...) | No escapa comillas tipográficas U+201C, U+201D, U+201E (y U+2018/2019 en cadenas con comilla simple). PowerShell las trata como `"`, así que se sale de la cadena y ejecuta código. | `ps_escape('a”; Write-Output INYECTADO; “.pdf')` dentro de `Write-Output "..."` → imprime `INYECTADO` en línea propia. Con `'` y `$(...)` NO inyecta. Probado con comando inocuo. | El texto se imprime literal | salida: `['a','INYECTADO','.pdf']` | Escapar también `“ ” „ ‟` (con backtick delante), o pasar los datos por variable de entorno / `-File` + parámetros en lugar de interpolar. `utils.py:48` |
| H2 | **Alto** | Dependencias | `pip-audit` sobre requirements.txt: pypdf 6.21.2 con CVE-2026-119203…119209 | `pip_audit -r requirements.txt` | Sin CVE | 7 CVE; arreglo en 6.21.3 y 6.21.4 | Subir a `pypdf>=6.21.4` (`requirements.txt:2`) |
| H3 | Medio | `--consola` en el .exe | `asegurar_consola_texto` abre `CONOUT$` en UTF-8 pero nunca fija la página de códigos de la consola. En cmd con cp850/cp437 (por defecto en Windows en español) las tildes pueden salir como `Ã³`. **Sin verificar en consola real.** | `chcp 850` y `SalvaGodinez.exe --consola` | Tildes correctas | lectura de `utils.py:39-41`; no hay `SetConsoleOutputCP` en el repo | `kernel32.SetConsoleOutputCP(65001)` (y restaurar al salir), verificar en cmd/PS 5.1/WT |
| H4 | Bajo | `--consola` | Con stdin/stdout redirigidos el modo texto los ignora: usa `CONIN$`/`CONOUT$`. `python main.py --consola > salida.txt` deja el archivo vacío y no lee de una tubería. | `printf '0\n' \| python main.py --consola` se queda esperando | Respetar la redirección (o documentar) | Colgado con 0 bytes de salida | Solo reabrir CONIN$/CONOUT$ si `sys.stdout.isatty()` |
| H5 | Bajo | test_ortografia | 4 falsos positivos en Python 3.11: nombres de variable dentro de f-strings (`gui/actualizacion.py:178`, `gui/base.py:63`, `gui/panels/pdf.py:1458` y `:1464`). El instructivo asume 3.12; sin confirmar que sea esa la causa. | `python tests\test_ortografia.py` | 0 fallos | `[FAIL] ... 'version' en 'Tu versión: v{version}'` | Revisar con 3.12; si se confirma, ignorar las expresiones de f-string en el test |

## 5. Ortografía (erratas reales)
- `tools/usb_health.py:320`: "prueba **rapida**" → rápida.
- `gui/panels/espacio.py:344`: "Papelera: **todavia** ocupan disco" → todavía.

## 6. Lo que SÍ funcionó / lo que NO se probó
**Funcionó:** suite de tests (salvo ortografía); compilación con `SalvaGodinez.spec` (50.1 MB); el `.exe` contiene 30 PNG de `gui/assets` (los 30 del repo) y `SalvaGodinez.ico`; ninguna llamada con `shell=True`/`os.system`; inyección con `'` y `$(...)` bloqueada.
**No probado (y por qué):**
- Ventana a mano: iconos visibles, tacita, botones cortados a 900x560 a 125/150 % (requiere ojos y cambiar escala).
- Office a PDF real (lote, protegidos, Word abierto) y COM.
- PDFs raros (corrupto, AES, fotos EXIF/CMYK/16 bits), nombres difíciles, rutas >260, UNC, OneDrive.
- Calculadoras fiscales verificadas a mano, actualizador contra GitHub, SmartScreen/antivirus.
- `--consola` en cmd, PowerShell 5.1 y Windows Terminal; `chcp 850` real.
- Auditoría de `minisign_verify.py` y `updater.py`: solo corrieron sus tests, no hubo lectura crítica del código.
- Herramientas destructivas: no se ejecutaron.

## 7. Capturas
Ninguna.
