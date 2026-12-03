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

Herramientas para resolver los problemas mas comunes del godinez: archivos perdidos, impresoras trabadas, USBs infectadas, PDFs imposibles y mas.

**by El_Becerril** | v2.9.5

[![GitHub Release](https://img.shields.io/github/v/release/ElBecerril/salva-godinez)](https://github.com/ElBecerril/salva-godinez/releases/latest)

## Modulos

### Recuperar y arreglar archivos (Word/Excel)

- **Recuperar archivos perdidos** - Busqueda automatica de archivos temporales (.asd, .tmp, .xlb) de Word, Excel y PowerPoint tras cierres inesperados
- **Quitar espacios que rompen formulas** - Eliminacion de espacios dobles o invisibles que rompen las formulas de Excel
- **Unir varios Excel en uno** - Unir varias hojas o archivos de Excel en uno solo de forma automatica
- **Comparar dos archivos de Excel** - Comparar dos versiones de un archivo y marcar las diferencias celda por celda
- **Desbloquear archivo en uso** - Detectar que proceso tiene abierto un archivo y ofrecer cerrarlo

### Arreglar impresoras

- **Destrabar impresora atascada** `admin` - Boton de panico para limpiar documentos trabados y reiniciar el servicio de impresion
- **Quitar impresoras duplicadas** `admin` - Identificacion y eliminacion de impresoras duplicadas o inactivas (Copia 1, Copia 2, etc.)
- **Probar si la impresora responde** - Prueba de comunicacion (Ping) para saber si la impresora de red responde
- **Compartir impresora en red** `admin` - Compartir o dejar de compartir impresoras en la red local

### USB, WiFi y Red

- **Quitar virus de la USB** - Eliminacion de virus de "acceso directo" y recuperacion de carpetas ocultas por malware
- **Revisar estado de la USB** - Diagnostico de estado: filesystem corrupto, deteccion de USBs falsas, errores de lectura/escritura
- **Respaldar archivos a USB** - Copiar carpetas importantes (Escritorio, Documentos) a USB con barra de progreso
- **Ver contrasenas WiFi guardadas** `admin` - Mostrar las claves WiFi guardadas en el equipo
- **Expulsar USB con seguridad** - Expulsar unidades USB de forma segura (mismo mecanismo que el Explorador de Windows)
- **Conectar carpetas de red** - Ver, conectar y desconectar carpetas de red compartidas

### Limpieza y mantenimiento

- **Ver datos del equipo (nombre e IP)** - Muestra rapida del nombre del equipo y la direccion IP (datos que siempre pide el area de Sistemas)
- **Liberar espacio en disco** `admin` - Limpiar temporales, cache de Windows Update y descargas viejas para liberar disco

### Calculadoras y herramientas

- **Editar PDF** - 13 operaciones sobre PDF (ver la tabla de abajo); nunca se sobrescribe el original
- **Generar contrasenas seguras** - Crear contrasenas seguras y copiarlas al portapapeles
- **Calcular finiquito y prestaciones** - Estimacion de aguinaldo, vacaciones, finiquito y liquidacion segun la LFT
- **Convertir imagenes (JPG, PNG, etc.)** - Convertir imagenes entre PNG, JPG, BMP, WEBP e ICO con barra de progreso
- **Calcular sueldo neto** - Desglose de deducciones IMSS e ISR para calcular el sueldo neto mensual
- **Retenciones de honorarios** - Calculo de retenciones para Honorarios y regimen RESICO

> `admin` = Requiere ejecutar como administrador. Sin permisos de admin la herramienta lo indica y funciona de forma limitada o se omite.

### Que hace Editar PDF

| Operacion | Que hace |
|-----------|----------|
| Unir PDFs | Junta varios PDF en uno, en el orden de la lista |
| Agregar paginas (beta) | Inserta otros PDF o fotos donde elijas |
| Dividir PDF | Separa en paginas sueltas o saca un rango |
| Rotar paginas | Gira todas o algunas paginas |
| Eliminar paginas | Quita las paginas que indiques (por ejemplo `1,3-5`) |
| Reordenar paginas | Cambia el orden |
| Extraer texto | Guarda el texto en un `.txt` |
| Imagenes a PDF | Convierte JPG, PNG, BMP o WEBP en un PDF |
| PDF a imagenes | Cada pagina a PNG o JPG |
| PDF a Word | Pasa el texto a un `.docx` editable (sin imagenes ni formato; no sirve para escaneos) |
| Word/Excel/PowerPoint a PDF | Usa el Office instalado, asi que el formato queda exacto (necesita Office) |
| Proteger / desproteger | Pone o quita la contrasena |
| Ver / limpiar metadatos | Muestra y borra autor, titulo, fechas, etc. |

## Descarga

Baja el `.exe` de la [ultima release](https://github.com/ElBecerril/salva-godinez/releases/latest) y ejecutalo directamente, no requiere instalacion. Se abre en una ventana; si prefieres menus de texto, usa el boton **Volver al modo texto** o ejecutalo con `--consola`. Al abrir, SalvaGodinez verifica automaticamente si hay una version nueva disponible.

### Version de prueba (beta)

En [beta 2.10.0 (3)](https://github.com/ElBecerril/salva-godinez/releases/tag/beta-2.10.0-3) estan en prueba, y todavia **no** en la version oficial:

- **Agregar paginas** a un PDF desde otros PDF o fotos.
- **Word/Excel/PowerPoint a PDF** con varios documentos a la vez.

Puede tener errores. El avance de las pruebas esta en el [issue #10](https://github.com/ElBecerril/salva-godinez/issues/10).

### Verificar que la descarga es autentica (opcional)

Cada release trae el SHA-256 en sus notas y, desde v2.9.0, una firma digital
([minisign](https://jedisct1.github.io/minisign/)) en el archivo
`SalvaGodinez.exe.minisig`. La firma se hace con una llave privada que no vive
en GitHub, asi que comprueba que el `.exe` lo publico el autor y no alguien mas.

```
minisign -Vm SalvaGodinez.exe -P RWQwK6GtS+MRF6SeD1s+jwKuGr9dv6nXhN3uhmzyM21fxZPtCFmjD7K4
```

El auto-updater hace esta misma verificacion solo, antes de dejar la version
nueva en tu Escritorio: si la firma no cuadra, no instala nada.

### "Windows protegio tu PC" — como abrirlo la primera vez

La primera vez que lo abras, Windows te puede mostrar una pantalla azul que dice
**"Windows protegio tu PC"** y parece que bloqueo el programa. **Es normal y no
significa que tenga virus.** Sale porque SalvaGodinez es una app nueva y todavia
no tiene "firma" digital pagada — a Windows le pasa lo mismo con casi cualquier
programa gratuito recien salido. Para abrirlo:

1. En esa ventana azul, haz clic en **"Mas informacion"** (el texto chico, abajo
   del mensaje).
2. Aparece un boton nuevo: **"Ejecutar de todas formas"**. Haz clic ahi.
3. Listo, el programa abre. Windows ya no te lo vuelve a preguntar.

> Si en vez de eso tu antivirus te dice que "elimino" o "puso en cuarentena" el
> archivo, es un **falso positivo** (le pasa a muchos programas empaquetados en un
> solo `.exe`). Puedes restaurarlo desde el propio antivirus y agregarlo a la lista
> de permitidos. Si quieres estar 100% seguro de que el archivo es el original,
> compara su codigo **SHA-256** con el que aparece en las notas de cada release.

## Estado actual

Version oficial: **v2.9.5**. 23 herramientas en 5 categorias, con interfaz de ventanas, modo texto y auto-updater con verificacion de SHA-256 y firma digital.

Lo ultimo: **Word a PDF** vuelve a funcionar y los archivos de Office con contrasena ya no cuelgan la app (v2.9.5). **Editar PDF** ya no congela la ventana al elegir un PDF grande o en una unidad de red (v2.9.4), y abre los PDF cifrados con AES o protegidos solo contra edicion (v2.9.3). El historial completo esta en el [CHANGELOG](CHANGELOG.md).

### Uso rapido (desde codigo)

```bash
pip install -r requirements.txt
python main.py              # ventanas
python main.py --consola    # menus de texto
```

### Menu principal (modo texto)

| # | Categoria | Herramientas |
|---|-----------|--------------|
| 1 | Recuperar y arreglar archivos (Word/Excel) | Recuperar archivos perdidos, Quitar espacios en celdas, Unir Excel, Comparar Excel, Desbloquear archivo |
| 2 | Arreglar impresoras | Destrabar impresora `admin`, Quitar duplicadas `admin`, Probar conexion, Compartir en red `admin` |
| 3 | USB, WiFi y Red | Quitar virus USB, Revisar USB, Respaldar a USB, Ver claves WiFi `admin`, Expulsar USB, Conectar carpetas de red |
| 4 | Limpieza y mantenimiento | Ver datos del equipo, Liberar espacio `admin` |
| 5 | Calculadoras y herramientas | Editar PDF, Generar contrasenas, Finiquito y prestaciones, Convertir imagenes, Sueldo neto, Retenciones |
| 6 | Volver a la version con ventanas | Las mismas 23 herramientas, con mouse en vez de numeros de menu |

### Buscar archivos de Office perdidos (modo texto)

| # | Opcion | Que busca |
|---|--------|-----------|
| 1 | Buscar mi archivo por nombre (recomendado) | Todo: papelera, temporales, recientes, discos y copias de seguridad de Windows |
| 2 | Office recientes (30 dias) | Archivos Office modificados en el ultimo mes en todos los discos |
| 3 | Solo papelera de reciclaje | Archivos Office eliminados |
| 4 | Solo temporales / autorecuperacion | Archivos que Office guarda automaticamente |
| 5 | Solo recientes de Windows | Historial de archivos Office abiertos recientemente |

#### Donde busca

- Papelera de reciclaje (via PowerShell COM object)
- Todos los discos (C:\, D:\, etc.)
- Autorecuperacion de Office (`%APPDATA%\Microsoft\{Excel,Word,PowerPoint}\`, `%LOCALAPPDATA%\Microsoft\Office\UnsavedFiles\`, `%TEMP%\`)
- Archivos recientes de Windows (shortcuts `.lnk`)
- Shadow Copies VSS (requiere ejecutar como administrador)

## Requisitos

- **Para usar el `.exe`:** Windows 10 / 11. No hace falta instalar Python.
- **Para correrlo desde el codigo:** Python 3.10+ y las dependencias con las versiones fijadas en [requirements.txt](requirements.txt).
- Word/Excel/PowerPoint a PDF necesita Microsoft Office instalado.
- Para las copias de seguridad de Windows (shadow copies), reset de spooler y limpieza de impresoras: ejecutar como administrador.

## Troubleshooting

**"Se requieren permisos de administrador"**
Clic derecho en la terminal o acceso directo > "Ejecutar como administrador". Las herramientas marcadas con `admin` necesitan esto para funcionar completamente.

**No encuentra archivos que se que existen**
El buscador omite carpetas del sistema (`$Recycle.Bin`, `Windows`, `Recovery`). Si el archivo esta en una USB, asegurate de que este conectada antes de buscar.

**El spooler no reinicia**
Si `net start spooler` falla, abre `services.msc`, busca "Print Spooler" y reinicialo manualmente. Si sigue fallando, puede haber un driver de impresora corrupto.

**"ModuleNotFoundError: No module named 'rich'"**
Ejecuta `pip install -r requirements.txt` desde la carpeta del proyecto. Si tienes varias versiones de Python, usa `python -m pip install -r requirements.txt`.

**El comparador de Excel tarda mucho**
Archivos muy grandes (>50,000 celdas) pueden tardar. Considera comparar hojas especificas en lugar del libro completo.

**La USB no aparece en el desinfectante**
Solo detecta unidades removibles. Discos duros externos pueden no aparecer si Windows los reconoce como "disco fijo".

## Licencia

Este proyecto esta bajo la licencia GPL v3. Ver [LICENSE](LICENSE) para mas detalles.

El `.exe` empaqueta componentes de terceros (entre ellos PyMuPDF/MuPDF bajo
AGPL-3.0, para "PDF a imagenes"). Ver [NOTICE](NOTICE) para la lista completa y
sus licencias. El codigo fuente completo esta en este mismo repositorio, como
exigen la GPL y la AGPL.

## Roadmap

### Fase 1 - Quick wins
- [x] Recuperacion de Archivos Excel
- [x] Ampliar recuperacion a Word y PowerPoint
- [x] Reset de Spooler
- [x] Info del Sistema
- [x] Desinfectante de USB
- [x] Unir/Dividir PDFs
- [x] Recuperador de Contrasena WiFi
- [x] Generador de Contrasenas

### Fase 2 - Alto valor
- [x] Limpiador de Celdas
- [x] Consolidador de Libros
- [x] Comparador de Excel
- [x] Desbloquear Archivos en Uso
- [x] Limpiador de Impresoras Fantasma
- [x] Verificador de Conexion (Ping)
- [x] Verificador de USB
- [x] Respaldo Rapido a USB
- [x] Liberador de Espacio
- [x] Simulador de Prestaciones

### Fase 3 - Evaluar
- [x] Compartir Impresora en Red
- [x] Expulsion Segura USB
- [x] Mapeo de Unidades de Red
- [x] Conversor de Imagenes
- [x] Calculadora de Sueldo Neto (ISR/IMSS)
- [x] Calculadora de Retenciones (Honorarios/RESICO)

### Fase 4 - Infraestructura
- [x] Auto-updater desde GitHub Releases
- [x] Version visible en banner
- [x] Editor de PDF expandido (rotar, eliminar, reordenar, extraer texto, imagenes a PDF, PDF a imagenes, PDF a Word, Word/Excel/PowerPoint a PDF, proteger/desproteger, metadatos)

### En veremos
- Transformador de Texto (cuando haya GUI)
- Compresor PDF (dependencia Ghostscript)
- OCR Basico (dependencia Tesseract)

## Bugs, sugerencias o ideas

Encontraste un error o quieres pedir una funcionalidad nueva? Abre un [issue](https://github.com/ElBecerril/salva-godinez/issues) o dejalo en los comentarios de cualquiera de mis redes:

- [YouTube — @el_becerril](https://www.youtube.com/@el_becerril)
- [Facebook — El Becerril](https://www.facebook.com/elbecerrilslim)

## Apoyar el proyecto

SalvaGodinez es gratis y de codigo abierto, y va a seguir asi. No tiene
anuncios, no pide registro y no manda datos a ningun lado.

Lo mantengo yo solo en mis ratos libres. Si te salvo un archivo o te destrabo
la impresora un lunes por la manana, puedes invitarme un cafe:

- [Ko-fi — elbecerril](https://ko-fi.com/elbecerril)
- Boton **Sponsor** aqui arriba en GitHub

Es completamente opcional: la herramienta funciona igual con o sin eso.

## Autor

**El_Becerril**
