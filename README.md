```
              ( (
               ) )
            .-------.
            |       |]
            \       /
             `-----'

  ____        _              ____          _ _
 / ___|  __ _| |_   ____ _  / ___| ___   __| (_)_ __   ___ ____
 \___ \ / _` | \ \ / / _` || |  _ / _ \ / _` | | '_ \ / _ \_  /
  ___) | (_| | |\ V / (_| || |_| | (_) | (_| | | | | |  __// /
 |____/ \__,_|_| \_/ \__,_| \____|\___/ \__,_|_|_| |_|\___/___|

  La navaja suiza para sobrevivir la oficina
```

Herramientas para resolver los problemas más comunes del godinez: archivos perdidos, impresoras trabadas, USBs infectadas, PDFs imposibles y más.

**by El_Becerril** | v2.10.1

[![GitHub Release](https://img.shields.io/github/v/release/ElBecerril/salva-godinez)](https://github.com/ElBecerril/salva-godinez/releases/latest)

**[Página del proyecto y descarga](https://elbecerril.github.io/salva-godinez/)**

## Módulos

### Recuperar y arreglar archivos (Word/Excel)

- **Recuperar archivos perdidos** - Busca archivos de Word, Excel y PowerPoint en la papelera, los temporales y de autorrecuperación, lo reciente de Windows, el disco y las copias de seguridad de Windows
- **Quitar espacios que rompen fórmulas** - Eliminación de espacios dobles o invisibles que rompen las fórmulas de Excel
- **Unir varios Excel en uno** - Unir varias hojas o archivos de Excel en uno solo de forma automática
- **Comparar dos archivos de Excel** - Comparar dos versiones de un archivo y marcar las diferencias celda por celda
- **Desbloquear archivo en uso** - Detectar qué proceso tiene abierto un archivo y ofrecer cerrarlo

### Arreglar impresoras

- **Destrabar impresora atascada** `admin` - Botón de pánico para limpiar documentos trabados y reiniciar el servicio de impresión
- **Quitar impresoras duplicadas** `admin` - Identificación y eliminación de impresoras duplicadas o inactivas (Copia 1, Copia 2, etc.)
- **Probar si la impresora responde** - Prueba de comunicación (Ping) para saber si la impresora de red responde
- **Compartir impresora en red** `admin` - Compartir o dejar de compartir impresoras en la red local

### USB, WiFi y Red

- **Quitar virus de la USB** - Eliminación de virus de "acceso directo" y recuperación de carpetas ocultas por malware
- **Revisar estado de la USB** - Diagnóstico de estado: filesystem corrupto, detección de USBs falsas, errores de lectura/escritura
- **Respaldar archivos a USB** - Copiar carpetas importantes (Escritorio, Documentos) a USB con barra de progreso
- **Ver contraseñas WiFi guardadas** `admin` - Mostrar las claves WiFi guardadas en el equipo
- **Expulsar USB con seguridad** - Expulsar unidades USB de forma segura (mismo mecanismo que el Explorador de Windows)
- **Conectar carpetas de red** - Ver, conectar y desconectar carpetas de red compartidas

### Limpieza y mantenimiento

- **Ver datos del equipo (nombre e IP)** - Muestra rápida del nombre del equipo y la dirección IP (datos que siempre pide el área de Sistemas)
- **Liberar espacio en disco** `admin` - Limpiar temporales, caché de Windows Update y descargas viejas para liberar disco

### PDF

- **Editar PDF** - 13 operaciones sobre PDF (ver la tabla de abajo); nunca se sobrescribe el original

### Imágenes

- **Convertir imágenes (JPG, PNG, etc.)** - Convertir imágenes entre PNG, JPG, BMP, WEBP e ICO con barra de progreso

### Calculadoras y herramientas

- **Generar contraseñas seguras** - Crear contraseñas seguras y copiarlas al portapapeles
- **Calcular finiquito y prestaciones** - Estimación de aguinaldo, vacaciones, finiquito y liquidación según la LFT
- **Calcular sueldo neto** - Desglose de deducciones IMSS e ISR para calcular el sueldo neto mensual
- **Retenciones de honorarios** - Cálculo de retenciones para Honorarios y régimen RESICO

> `admin` = Requiere ejecutar como administrador. Sin permisos de admin la herramienta lo indica y funciona de forma limitada o se omite.

### Qué hace Editar PDF

| Operación | Qué hace |
|-----------|----------|
| Unir PDFs | Junta varios PDF en uno, en el orden de la lista |
| Agregar páginas | Inserta otros PDF (completos o solo las hojas que elijas) o fotos donde elijas |
| Dividir PDF | Separa en páginas sueltas o saca un rango |
| Rotar páginas | Gira todas o algunas páginas |
| Eliminar páginas | Quita las páginas que indiques (por ejemplo `1,3-5`) |
| Reordenar páginas | Cambia el orden |
| Extraer texto | Guarda el texto en un `.txt` |
| Imágenes a PDF | Convierte JPG, PNG, BMP o WEBP en un PDF |
| PDF a imágenes | Cada página a PNG o JPG |
| PDF a Word | Pasa el texto a un `.docx` editable (sin imágenes ni formato; no sirve para escaneos) |
| Word/Excel/PowerPoint a PDF | Uno o varios a la vez (en modo texto, una carpeta completa). Usa el Office instalado, así que el formato queda exacto (necesita Office) |
| Proteger / desproteger | Pone o quita la contraseña |
| Ver / limpiar metadatos | Muestra y borra autor, título, fechas, etc. |

## Descarga

Baja el `.exe` de la [última release](https://github.com/ElBecerril/salva-godinez/releases/latest) y ejecútalo directamente, no requiere instalación. Se abre en una ventana; si prefieres menús de texto, usa el botón **Volver al modo texto** o ejecútalo con `--consola`. Al abrir, SalvaGodinez verifica automáticamente si hay una versión nueva disponible.

### Verificar que la descarga es auténtica (opcional)

Cada release trae el SHA-256 en sus notas y, desde v2.9.0, una firma digital
([minisign](https://jedisct1.github.io/minisign/)) en el archivo
`SalvaGodinez.exe.minisig`. La firma se hace con una llave privada que no vive
en GitHub, así que comprueba que el `.exe` lo publicó el autor y no alguien más.

```
minisign -Vm SalvaGodinez.exe -P RWQwK6GtS+MRF6SeD1s+jwKuGr9dv6nXhN3uhmzyM21fxZPtCFmjD7K4
```

El auto-updater hace esta misma verificación solo, antes de dejar la versión
nueva en tu Escritorio: si la firma no cuadra, no instala nada.

### "Windows protegió tu PC" — cómo abrirlo la primera vez

La primera vez que lo abras, Windows te puede mostrar una pantalla azul que dice
**"Windows protegió tu PC"** y parece que bloqueó el programa. **Es normal y no
significa que tenga virus.** Sale porque SalvaGodinez es una app nueva y todavía
no tiene "firma" digital pagada — a Windows le pasa lo mismo con casi cualquier
programa gratuito recién salido. Para abrirlo:

1. En esa ventana azul, haz clic en **"Más información"** (el texto chico, abajo
   del mensaje).
2. Aparece un botón nuevo: **"Ejecutar de todas formas"**. Haz clic ahí.
3. Listo, el programa abre. Windows ya no te lo vuelve a preguntar.

> Si en vez de eso tu antivirus te dice que "eliminó" o "puso en cuarentena" el
> archivo, es un **falso positivo** (le pasa a muchos programas empaquetados en un
> solo `.exe`). Puedes restaurarlo desde el propio antivirus y agregarlo a la lista
> de permitidos. Si quieres estar 100% seguro de que el archivo es el original,
> compara su código **SHA-256** con el que aparece en las notas de cada release.

## Estado actual

Versión oficial: **v2.10.1**. 23 herramientas con interfaz de ventanas (PDF tiene su propia sección), modo texto y auto-updater con verificación de SHA-256 y firma digital.

Lo último (v2.10.0): **interfaz renovada** en azul petróleo con pantalla de Inicio, sección propia para **PDF** con **Agregar páginas** desde otros PDF o fotos, **Word/Excel/PowerPoint a PDF por lote**, y **ortografía correcta** (tildes y eñes) en todo el programa. El historial completo está en el [CHANGELOG](CHANGELOG.md).

### Uso rápido (desde código)

```bash
pip install -r requirements.txt
python main.py              # ventanas
python main.py --consola    # menus de texto
```

### Menú principal (modo texto)

| # | Categoría | Herramientas |
|---|-----------|--------------|
| 1 | Recuperar y arreglar archivos (Word/Excel) | Recuperar archivos perdidos, Quitar espacios que rompen fórmulas, Unir Excel, Comparar Excel, Desbloquear archivo |
| 2 | Arreglar impresoras | Destrabar impresora `admin`, Quitar duplicadas `admin`, Probar conexión, Compartir en red `admin` |
| 3 | USB, WiFi y Red | Quitar virus USB, Revisar USB, Respaldar a USB, Ver claves WiFi `admin`, Expulsar USB, Conectar carpetas de red |
| 4 | Limpieza y mantenimiento | Ver datos del equipo, Liberar espacio `admin` |
| 5 | Calculadoras y herramientas | Editar PDF, Generar contraseñas, Finiquito y prestaciones, Convertir imágenes, Sueldo neto, Retenciones |
| 6 | Volver a la versión con ventanas | Las mismas 23 herramientas, con mouse en vez de números de menú |

### Buscar archivos de Office perdidos (modo texto)

| # | Opción | Qué busca |
|---|--------|-----------|
| 1 | Buscar mi archivo por nombre (recomendado) | Todo: papelera, temporales, recientes, discos y copias de seguridad de Windows |
| 2 | Office recientes (30 días) | Archivos Office modificados en el último mes en todos los discos |
| 3 | Solo papelera de reciclaje | Archivos Office eliminados |
| 4 | Solo temporales / autorrecuperación | Archivos que Office guarda automáticamente |
| 5 | Solo recientes de Windows | Historial de archivos Office abiertos recientemente |

#### Dónde busca

- Papelera de reciclaje (vía PowerShell COM object)
- Todos los discos (C:\, D:\, etc.)
- Autorrecuperación de Office (`%APPDATA%\Microsoft\{Excel,Word,PowerPoint}\`, `%LOCALAPPDATA%\Microsoft\Office\UnsavedFiles\`, `%TEMP%\`)
- Archivos recientes de Windows (shortcuts `.lnk`)
- Shadow Copies VSS (requiere ejecutar como administrador)

## Requisitos

- **Para usar el `.exe`:** Windows 10 / 11. No hace falta instalar Python.
- **Para correrlo desde el código:** Python 3.10+ y las dependencias con las versiones fijadas en [requirements.txt](requirements.txt).
- Word/Excel/PowerPoint a PDF necesita Microsoft Office instalado.
- Para las copias de seguridad de Windows (shadow copies), reset de spooler y limpieza de impresoras: ejecutar como administrador.

## Troubleshooting

**"Se requieren permisos de administrador"**
Clic derecho en `SalvaGodinez.exe` (o en la terminal, si lo corres desde el código) > "Ejecutar como administrador". Las herramientas marcadas con `admin` necesitan esto para funcionar completamente.

**No encuentra archivos que sé que existen**
El buscador omite carpetas del sistema (`$Recycle.Bin`, `Windows`, `Recovery`). Si el archivo está en una USB, asegúrate de que esté conectada antes de buscar.

**El spooler no reinicia**
Si `net start spooler` falla, abre `services.msc`, busca "Print Spooler" y reinícialo manualmente. Si sigue fallando, puede haber un driver de impresora corrupto.

**"ModuleNotFoundError: No module named 'rich'"**
Ejecuta `pip install -r requirements.txt` desde la carpeta del proyecto. Si tienes varias versiones de Python, usa `python -m pip install -r requirements.txt`.

**El comparador de Excel tarda mucho**
Archivos muy grandes (>50,000 celdas) pueden tardar. Considera comparar hojas específicas en lugar del libro completo.

**La USB no aparece en el desinfectante**
Solo detecta unidades removibles. Discos duros externos pueden no aparecer si Windows los reconoce como "disco fijo".

## Licencia

Este proyecto está bajo la licencia GPL v3. Ver [LICENSE](LICENSE) para más detalles.

El `.exe` empaqueta componentes de terceros (entre ellos PyMuPDF/MuPDF bajo
AGPL-3.0, para "PDF a imágenes"). Ver [NOTICE](NOTICE) para la lista completa y
sus licencias. El código fuente completo está en este mismo repositorio, como
exigen la GPL y la AGPL.

## Roadmap

### Fase 1 - Quick wins
- [x] Recuperación de Archivos Excel
- [x] Ampliar recuperación a Word y PowerPoint
- [x] Reset de Spooler
- [x] Info del Sistema
- [x] Desinfectante de USB
- [x] Unir/Dividir PDFs
- [x] Recuperador de Contraseña WiFi
- [x] Generador de Contraseñas

### Fase 2 - Alto valor
- [x] Limpiador de Celdas
- [x] Consolidador de Libros
- [x] Comparador de Excel
- [x] Desbloquear Archivos en Uso
- [x] Limpiador de Impresoras Fantasma
- [x] Verificador de Conexión (Ping)
- [x] Verificador de USB
- [x] Respaldo Rápido a USB
- [x] Liberador de Espacio
- [x] Simulador de Prestaciones

### Fase 3 - Evaluar
- [x] Compartir Impresora en Red
- [x] Expulsión Segura USB
- [x] Mapeo de Unidades de Red
- [x] Conversor de Imágenes
- [x] Calculadora de Sueldo Neto (ISR/IMSS)
- [x] Calculadora de Retenciones (Honorarios/RESICO)

### Fase 4 - Infraestructura
- [x] Auto-updater desde GitHub Releases
- [x] Versión visible en banner
- [x] Editor de PDF expandido (rotar, eliminar, reordenar, extraer texto, imágenes a PDF, PDF a imágenes, PDF a Word, Word/Excel/PowerPoint a PDF, proteger/desproteger, metadatos)

### Fase 5 - Interfaz
- [x] Interfaz de ventanas con pantalla de Inicio
- [x] Agregar páginas a un PDF desde otros PDF o fotos
- [x] Word/Excel/PowerPoint a PDF por lote

### En veremos
- Transformador de Texto
- Compresor PDF (dependencia Ghostscript)
- OCR Básico (dependencia Tesseract)

## Bugs, sugerencias o ideas

¿Encontraste un error o quieres pedir una funcionalidad nueva? Abre un [issue](https://github.com/ElBecerril/salva-godinez/issues) o déjalo en los comentarios de cualquiera de mis redes:

- [YouTube — @el_becerril](https://www.youtube.com/@el_becerril)
- [Facebook — El Becerril](https://www.facebook.com/elbecerrilslim)

## Apoyar el proyecto

SalvaGodinez es gratis y de código abierto, y va a seguir así. No tiene
anuncios, no pide registro y no manda datos a ningún lado.

Lo mantengo yo solo en mis ratos libres. Si te salvo un archivo o te destrabo
la impresora un lunes por la mañana, puedes invitarme un café:

- [Ko-fi — elbecerril](https://ko-fi.com/elbecerril)
- Botón **Sponsor** aquí arriba en GitHub

Es completamente opcional: la herramienta funciona igual con o sin eso.

## Autor

**El_Becerril**
