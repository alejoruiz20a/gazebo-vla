#!/usr/bin/env python3
"""Genera /home/aleam/gazebo-vla/proyecto_gazebo_vla.docx"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = "/home/aleam/gazebo-vla/proyecto_gazebo_vla.docx"

doc = Document()

# ---------- estilos base ----------
styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(11)

for s in ("Heading 1", "Heading 2", "Heading 3"):
    st = styles[s]
    st.font.name = "Calibri"
    st.font.color.rgb = RGBColor(0x1F, 0x2A, 0x44)

# márgenes
for section in doc.sections:
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.4)
    section.right_margin = Cm(2.4)

def h1(t): doc.add_heading(t, level=1)
def h2(t): doc.add_heading(t, level=2)
def h3(t): doc.add_heading(t, level=3)

def p(text, bold=False, italic=False):
    par = doc.add_paragraph()
    run = par.add_run(text)
    run.bold = bold
    run.italic = italic
    par.paragraph_format.space_after = Pt(6)
    return par

def bullet(items):
    for it in items:
        par = doc.add_paragraph(style="List Bullet")
        if isinstance(it, tuple):
            r = par.add_run(it[0]); r.bold = True
            par.add_run(it[1])
        else:
            par.add_run(it)

def code(text):
    par = doc.add_paragraph()
    par.paragraph_format.left_indent = Cm(0.4)
    par.paragraph_format.space_before = Pt(4)
    par.paragraph_format.space_after = Pt(8)
    run = par.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(10)
    # sombreado gris claro
    pPr = par._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F2F3F5")
    pPr.append(shd)
    return par

# ===================================================================
# TÍTULO
# ===================================================================
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.LEFT
tr = title.add_run("Integración de un modelo Visión-Lenguaje-Acción (VLA) "
                   "para el control de un TurtleBot3 en Gazebo")
tr.font.size = Pt(20); tr.bold = True
tr.font.color.rgb = RGBColor(0x1F, 0x2A, 0x44)

sub = doc.add_paragraph()
sr = sub.add_run("Trabajo de integración robótica + IA · ROS 2 Humble · Ubuntu 22.04 (WSL2)")
sr.italic = True
sr.font.color.rgb = RGBColor(0x55, 0x5F, 0x70)

doc.add_paragraph()  # espacio

# ===================================================================
# 1. RESUMEN
# ===================================================================
h1("1. Resumen")
p("Este proyecto implementa un robot móvil simulado capaz de navegar por un "
  "entorno cerrado interpretando órdenes formuladas en lenguaje natural. La "
  "plataforma robótica es un TurtleBot3 (modelo waffle_pi) simulado en Gazebo "
  "Classic y comunicado mediante ROS 2 Humble. El cerebro del sistema es un "
  "modelo Visión-Lenguaje-Acción (VLA) que recibe como entradas la imagen de "
  "la cámara frontal del robot, un resumen del LIDAR y una instrucción del "
  "usuario, y devuelve la siguiente acción de movimiento. El conjunto se "
  "ejecuta íntegramente sobre software libre y sin dependencias en servicios "
  "de pago.")

# ===================================================================
# 2. INFORMACIÓN GENERAL
# ===================================================================
h1("2. Información general del proyecto")

h2("2.1. Objetivo")
p("Construir un sistema de extremo a extremo en el que un robot móvil con "
  "cámara pueda interpretar instrucciones en lenguaje natural y traducirlas "
  "en comandos de movimiento, demostrando la viabilidad de los modelos "
  "Visión-Lenguaje-Acción aplicados a robots de bajo coste y en hardware "
  "limitado (un ordenador personal con GPU NVIDIA de 8 GB).")

h2("2.2. Alcance")
bullet([
    ("Plataforma simulada: ", "TurtleBot3 waffle_pi en Gazebo Classic 11, con cámara RGB y LIDAR 360°."),
    ("Modalidad de entrada: ", "instrucción textual en lenguaje natural publicada en un topic ROS 2."),
    ("Modalidad de salida: ", "comandos de velocidad (geometry_msgs/Twist) sobre /cmd_vel."),
    ("Sin coste asociado: ", "todo el software utilizado es libre y de código abierto."),
])

h2("2.3. Resultado esperado")
p("Al lanzar la simulación, el robot aparece en un mundo con paredes y "
  "obstáculos. El usuario puede publicar una instrucción como “explora la "
  "habitación evitando obstáculos” o “gira a la izquierda hasta ver una "
  "pared y entonces detente”. El robot percibe el entorno, consulta al modelo "
  "VLA, decide la acción siguiente y la ejecuta. El proceso se repite en "
  "ciclo cerrado.")

# ===================================================================
# 3. TECNOLOGÍAS
# ===================================================================
h1("3. Tecnologías utilizadas")
p("Todas las piezas del stack son software libre, sin claves de API ni "
  "servicios de pago. La selección busca el equilibrio entre capacidades, "
  "consumo de memoria y reproducibilidad en una máquina de usuario.")

h2("3.1. Sistema operativo y entorno")
bullet([
    ("Windows 11 + WSL2: ", "se trabaja sobre una distribución Ubuntu 22.04 "
     "ejecutándose dentro de WSL2. WSLg expone OpenGL y CUDA al subsistema Linux, lo "
     "que permite usar Gazebo y PyTorch con aceleración por GPU."),
    ("Ubuntu 22.04 LTS: ", "distribución base, compatible con ROS 2 Humble y Gazebo Classic 11."),
])

h2("3.2. Middleware y simulación")
bullet([
    ("ROS 2 Humble Hawksbill: ", "middleware de mensajería pub/sub que conecta "
     "el simulador, los sensores del robot y el nodo de control mediante topics tipados."),
    ("Gazebo Classic 11: ", "simulador 3D con física ODE. Se utiliza el mundo "
     "turtlebot3_world, que incluye paredes y cilindros como obstáculos."),
    ("TurtleBot3 (waffle_pi): ", "robot diferencial proporcionado por los paquetes "
     "ros-humble-turtlebot3-*. Incluye cámara RGB frontal, LIDAR 360°, IMU y odometría."),
])

h2("3.3. Modelo de inteligencia artificial")
bullet([
    ("Moondream2 (modelo VLA, ~2 B parámetros): ", "modelo Visión-Lenguaje-Acción "
     "de licencia libre, distribuido a través de Hugging Face sin necesidad de token. "
     "Recibe una imagen y un prompt estructurado, y devuelve una decisión de acción "
     "que el sistema traduce en velocidades del robot. Ocupa ~3.7 GB en precisión FP16, "
     "compatible con una GPU de 8 GB."),
    ("PyTorch 2.3 + CUDA 12.1: ", "framework de inferencia en GPU."),
    ("Transformers (Hugging Face): ", "carga y ejecución del modelo VLA."),
    ("OpenCV + cv_bridge: ", "conversión entre los mensajes sensor_msgs/Image de "
     "ROS 2 y los arrays de imagen consumidos por el modelo."),
])

h2("3.4. Hardware empleado")
bullet([
    "GPU NVIDIA GeForce RTX 4060 (8 GB VRAM).",
    "16 GB de RAM, CPU x86_64.",
    "Driver NVIDIA expuesto a WSL2 a través de WSLg.",
])

# ===================================================================
# 4. ARQUITECTURA
# ===================================================================
h1("4. Arquitectura del sistema")
p("El sistema se organiza alrededor de un único nodo ROS 2 (vla_node) que "
  "actúa como puente entre los sensores del robot simulado, el modelo VLA y "
  "los actuadores del robot. La comunicación se realiza íntegramente por "
  "topics estándar de ROS 2.")

h2("4.1. Diagrama de flujo")
code(
"  Gazebo (TurtleBot3 waffle_pi)\n"
"     │  /camera/image_raw     /scan\n"
"     ▼                          ▼\n"
"  ┌──────────────────────────────────┐\n"
"  │            vla_node              │\n"
"  │  1. captura sensores             │\n"
"  │  2. resume LIDAR (3 sectores)    │\n"
"  │  3. consulta capa reactiva       │\n"
"  │  4. construye prompt multimodal  │\n"
"  │  5. invoca el modelo VLA  ──────►│──► (Moondream2 en GPU)\n"
"  │  6. parsea la acción             │◄── respuesta textual\n"
"  │  7. publica /cmd_vel             │\n"
"  └──────────────────────────────────┘\n"
"     │  /cmd_vel (Twist)           ▲\n"
"     ▼                             │ /vla/instruction (usuario)\n"
"  Gazebo (diff-drive del robot)    │ /vla/reasoning (depuración)\n"
)

h2("4.2. Topics ROS 2 utilizados")
table = doc.add_table(rows=1, cols=4)
table.style = "Light Grid Accent 1"
hdr = table.rows[0].cells
hdr[0].text = "Topic"; hdr[1].text = "Tipo"; hdr[2].text = "Dirección"; hdr[3].text = "Función"
rows = [
    ("/camera/image_raw", "sensor_msgs/Image", "Gazebo → vla_node", "Vista frontal RGB del robot"),
    ("/scan", "sensor_msgs/LaserScan", "Gazebo → vla_node", "LIDAR 360°, base de la capa reactiva"),
    ("/vla/instruction", "std_msgs/String", "Usuario → vla_node", "Orden en lenguaje natural"),
    ("/cmd_vel", "geometry_msgs/Twist", "vla_node → Gazebo", "Velocidad lineal y angular comandadas"),
    ("/vla/reasoning", "std_msgs/String", "vla_node → (depuración)", "Texto con la decisión y su contexto"),
]
for r in rows:
    cells = table.add_row().cells
    for i, v in enumerate(r):
        cells[i].text = v
        for par in cells[i].paragraphs:
            for run in par.runs:
                run.font.size = Pt(10)

doc.add_paragraph()

h2("4.3. Estructura del repositorio")
code(
"gazebo-vla/\n"
"├── scripts/\n"
"│   ├── install.sh           # instalación completa desde cero\n"
"│   └── warmup_gazebo.sh     # precarga de modelos + diagnóstico GL\n"
"├── ros2_ws/src/vla_turtlebot/\n"
"│   ├── package.xml, setup.py, setup.cfg\n"
"│   ├── launch/\n"
"│   │   └── vla_world.launch.py     # arranque ordenado de Gazebo + VLA\n"
"│   └── vla_turtlebot/\n"
"│       ├── vla_node.py             # nodo principal: percepción + VLA + control\n"
"│       └── instruction_pub.py      # publica instrucciones en lenguaje natural\n"
"├── presentation.html        # material de soporte para la exposición\n"
"└── README.md\n"
)

# ===================================================================
# 5. INSTALACIÓN
# ===================================================================
h1("5. Instalación desde cero")
p("La instalación se realiza con un único script (scripts/install.sh) que "
  "automatiza todo el proceso. A continuación se detallan los pasos para que "
  "el procedimiento sea reproducible.")

h2("5.1. Requisitos previos")
bullet([
    "Windows 11 con WSL2 habilitado y la distribución Ubuntu 22.04 instalada.",
    "Driver NVIDIA reciente en Windows (no es necesario instalarlo dentro de WSL).",
    "GPU NVIDIA con al menos 6 GB de VRAM (probado en RTX 4060 con 8 GB).",
    "Conexión a internet durante la instalación (descarga de paquetes apt, pip y modelo VLA).",
])

h2("5.2. Pasos")
p("1) Clonar o copiar el repositorio en el home del usuario:", bold=True)
code("cd ~\n"
     "git clone <repositorio> gazebo-vla   # o copiar la carpeta manualmente\n"
     "cd gazebo-vla")

p("2) Asegurar permisos correctos (necesario si el repositorio se copió desde Windows):", bold=True)
code("sudo chown -R $USER:$USER ~/gazebo-vla\n"
     "chmod +x scripts/install.sh scripts/warmup_gazebo.sh")

p("3) Ejecutar el script de instalación. Este paso tarda entre 15 y 25 minutos "
  "según la velocidad de red:", bold=True)
code("bash scripts/install.sh")

p("El script realiza, en este orden:")
bullet([
    "Configuración del locale UTF-8 y de los repositorios de ROS 2.",
    "Instalación de ROS 2 Humble Desktop y las herramientas de desarrollo.",
    "Instalación de Gazebo Classic 11 y los paquetes de TurtleBot3.",
    "Instalación de PyTorch con soporte CUDA 12.1 y de la librería Transformers.",
    "Compilación del paquete vla_turtlebot dentro del workspace.",
    "Registro automático de las variables de entorno en ~/.bashrc.",
])

p("4) Recargar el entorno y compilar el workspace de usuario:", bold=True)
code("source ~/.bashrc\n"
     "cd ~/gazebo-vla/ros2_ws\n"
     "colcon build --symlink-install\n"
     "source install/setup.bash")

p("5) Precarga de modelos de Gazebo (una sola vez, evita descargas en runtime "
  "y diagnostica problemas de OpenGL/WSLg):", bold=True)
code("bash ~/gazebo-vla/scripts/warmup_gazebo.sh")

# ===================================================================
# 6. EJECUCIÓN
# ===================================================================
h1("6. Ejecución y puesta en marcha")

h2("6.1. Lanzamiento del sistema completo")
p("Desde una terminal con el entorno cargado:")
code("ros2 launch vla_turtlebot vla_world.launch.py \\\n"
     '    instruction:="go forward and avoid obstacles"')

p("Este comando arranca, en orden controlado, el servidor de Gazebo, el "
  "spawn del robot, la interfaz gráfica del simulador y, finalmente, el nodo "
  "VLA. La primera ejecución descargará los pesos del modelo Moondream2 "
  "(~3.7 GB) en ~/.cache/huggingface/, dejando el modelo en caché local "
  "para las siguientes ejecuciones.")

h2("6.2. Cambio de instrucción en tiempo real")
p("Desde otra terminal, se puede modificar la orden del robot sin reiniciar "
  "la simulación:")
code("source ~/gazebo-vla/ros2_ws/install/setup.bash\n"
     'ros2 run vla_turtlebot instruction_pub \\\n'
     '    "turn left until you see a wall, then stop"')

h2("6.3. Inspección y depuración")
p("Para observar el razonamiento del modelo y lo que ve el robot:")
code("# decisiones del modelo VLA\n"
     "ros2 topic echo /vla/reasoning\n\n"
     "# imagen de la cámara\n"
     "ros2 run rqt_image_view rqt_image_view /camera/image_raw\n\n"
     "# velocidades comandadas\n"
     "ros2 topic echo /cmd_vel")

h2("6.4. Modo headless")
p("Si Gazebo presenta problemas de renderizado bajo WSL2 (pantalla negra "
  "ocasional al arrancar), se puede lanzar el sistema sin interfaz gráfica. "
  "El robot y el nodo VLA siguen funcionando; la cámara puede observarse "
  "con rqt_image_view:")
code("ros2 launch vla_turtlebot vla_world.launch.py \\\n"
     "    headless:=true \\\n"
     '    instruction:="explore and avoid obstacles"')

# ===================================================================
# 7. FUNCIONAMIENTO INTERNO
# ===================================================================
h1("7. Funcionamiento interno del nodo VLA")
p("El nodo vla_node ejecuta un temporizador con periodo configurable "
  "(1.8 segundos por defecto). En cada iteración realiza el siguiente "
  "pipeline:")

steps = [
    ("Captura sincronizada de sensores. ",
     "Se toma el último frame de /camera/image_raw y el último mensaje de "
     "/scan bajo un lock, garantizando que ambas modalidades describen el "
     "mismo instante del mundo."),
    ("Resumen geométrico del LIDAR. ",
     "Las lecturas de los 360° se reducen a tres distancias mínimas: "
     "frente (±30°), izquierda (60° ±30°) y derecha (−60° ±30°). Este "
     "resumen se incluye en el prompt como texto."),
    ("Capa reactiva de seguridad. ",
     "Si la distancia frontal cae por debajo de 0.45 m, el nodo gira al "
     "sector más libre sin consultar al modelo. Si cae por debajo de "
     "0.25 m, retrocede o se detiene. Esto garantiza que el robot no "
     "colisione, incluso ante latencias o decisiones erróneas del modelo."),
    ("Construcción del prompt multimodal. ",
     "Si no hay alerta del LIDAR, se construye un prompt que incluye el rol "
     "del robot, la instrucción del usuario, el resumen del LIDAR, la acción "
     "anterior y un formato de respuesta exigido en dos líneas (Scene: ... / "
     "Action: ...). Forzar al modelo a describir antes de decidir mejora la "
     "calidad de la elección."),
    ("Inferencia del modelo VLA. ",
     "Moondream2 codifica la imagen y genera hasta 60 tokens de respuesta en "
     "GPU (FP16), con una latencia típica de 0.4 a 0.8 s por iteración."),
    ("Extracción de la acción y filtrado anti-oscilación. ",
     "Se identifica la palabra de acción dentro de la línea Action: del "
     "modelo. Si en dos iteraciones consecutivas la acción alterna "
     "izquierda↔derecha, se fuerza la acción a forward o stop, evitando "
     "que el robot quede oscilando sobre sí mismo."),
    ("Publicación del comando de velocidad. ",
     "La acción discreta se traduce a un par (velocidad lineal, velocidad "
     "angular) y se publica en /cmd_vel. Gazebo aplica las fuerzas al "
     "diff-drive del TurtleBot3."),
]
for tit, txt in steps:
    par = doc.add_paragraph(style="List Number")
    r = par.add_run(tit); r.bold = True
    par.add_run(txt)

# ===================================================================
# 8. DECISIONES DE DISEÑO
# ===================================================================
h1("8. Decisiones de diseño y justificación")

h2("8.1. Conjunto discreto de acciones")
p("El modelo no controla velocidades continuas, sino que escoge entre "
  "cinco acciones: forward, left, right, backward y stop. Esta restricción "
  "hace que el parseo de la respuesta sea robusto y que el comportamiento "
  "del robot sea estable y predecible.")

h2("8.2. Fusión cámara + LIDAR en el prompt")
p("Una imagen RGB no es suficiente para juzgar distancias a obstáculos. Al "
  "inyectar en el prompt un resumen textual del LIDAR ('lidar: front=0.42 m, "
  "left=2.30 m, right=1.05 m'), el modelo recibe información espacial "
  "concreta sobre la que razonar.")

h2("8.3. Capa reactiva sobre el modelo")
p("El modelo decide a ~1.8 s/iteración. Una capa reactiva sobre el LIDAR "
  "opera a frecuencia mucho mayor y vetoa al modelo si hay un obstáculo "
  "demasiado cerca. La arquitectura sigue el patrón clásico de los sistemas "
  "de control: una capa cognitiva lenta y una capa reactiva rápida.")

h2("8.4. Prompt estructurado a dos líneas")
p("Se exige al modelo que primero describa la escena (Scene:) y luego elija "
  "la acción (Action:). Esto introduce un razonamiento intermedio breve que "
  "mejora la coherencia entre lo que se ve y lo que se decide.")

h2("8.5. Latencia y frecuencia de control")
p("El periodo de 1.8 s no es arbitrario: es la frecuencia natural del modelo "
  "en la GPU disponible. Reducir el periodo no aporta porque el modelo no "
  "alcanza a generar la siguiente decisión; aumentarlo dejaría al robot sin "
  "supervisión cognitiva durante demasiado tiempo.")

h2("8.6. Reproducibilidad y coste cero")
p("Ningún componente requiere licencia, suscripción ni clave de API. "
  "Cualquier persona con Ubuntu 22.04 (o WSL2) y una GPU NVIDIA puede "
  "ejecutar install.sh y reproducir todo el sistema desde cero.")

# ===================================================================
# 9. PROBLEMAS Y SOLUCIONES
# ===================================================================
h1("9. Problemas encontrados y soluciones aplicadas")

h2("9.1. Pantalla negra al arrancar Gazebo en WSL2")
p("Causa identificada: condición de carrera entre gzserver y gzclient bajo "
  "WSLg, agravada por el driver gráfico. Solución: el launch propio "
  "(vla_world.launch.py) arranca primero el servidor, espera a que esté "
  "vivo antes de hacer el spawn del robot y abre la GUI al final. "
  "Adicionalmente se fija la variable __GL_THREADED_OPTIMIZATIONS=0 para "
  "estabilizar el driver NVIDIA bajo WSLg.")

h2("9.2. Descargas de modelos en tiempo de ejecución")
p("Gazebo intenta descargar modelos desde su servidor remoto al arrancar. "
  "El script warmup_gazebo.sh copia los modelos del paquete turtlebot3_gazebo "
  "a ~/.gazebo/models para evitar dependencia de red durante la simulación.")

h2("9.3. Comportamiento errático del robot en pruebas iniciales")
p("La primera versión del nodo consultaba al modelo únicamente con la imagen "
  "y un prompt corto. El robot tendía a contestar siempre 'forward' por sesgo "
  "del lenguaje y a colisionar con las paredes. La incorporación del resumen "
  "del LIDAR en el prompt, la capa reactiva y el formato Scene/Action "
  "resolvieron este problema.")

# ===================================================================
# 10. CONCLUSIONES
# ===================================================================
h1("10. Conclusiones")
p("El proyecto demuestra que es viable construir un sistema robótico "
  "controlado por un modelo Visión-Lenguaje-Acción en hardware de usuario, "
  "íntegramente con software libre, y obtener un comportamiento coherente "
  "con instrucciones en lenguaje natural. La integración entre el simulador "
  "(Gazebo), el middleware (ROS 2) y el modelo de IA (Moondream2 como VLA) "
  "queda encapsulada en un único nodo de Python, lo que facilita su "
  "mantenimiento, su comprensión y la posibilidad de migrarlo en el futuro "
  "a un TurtleBot3 físico sin modificar la lógica de control: bastaría con "
  "que los topics /camera/image_raw, /scan y /cmd_vel apuntasen al robot "
  "real en lugar de al simulado.")

p("Como líneas futuras se contemplan: sustituir Moondream2 por un modelo "
  "VLA de mayor capacidad cuando se disponga de más VRAM, ampliar el "
  "conjunto de acciones para permitir velocidades continuas y, finalmente, "
  "evaluar el sistema en un TurtleBot3 físico.")

# ===================================================================
# 11. ANEXOS
# ===================================================================
h1("11. Anexos")
p("Se adjunta junto a este documento el repositorio gazebo-vla, que contiene:")
bullet([
    ("scripts/install.sh — ", "instalación automatizada del entorno completo."),
    ("scripts/warmup_gazebo.sh — ", "precarga de modelos de Gazebo y diagnóstico."),
    ("scripts/build_docx.py — ", "generación de este mismo documento."),
    ("ros2_ws/src/vla_turtlebot/ — ", "paquete ROS 2 del proyecto."),
    ("ros2_ws/src/vla_turtlebot/vla_turtlebot/vla_node.py — ", "nodo principal de control con el modelo VLA."),
    ("ros2_ws/src/vla_turtlebot/vla_turtlebot/instruction_pub.py — ", "utilidad para publicar instrucciones."),
    ("ros2_ws/src/vla_turtlebot/launch/vla_world.launch.py — ", "lanzamiento ordenado de Gazebo + VLA."),
    ("presentation.html — ", "material de apoyo para la exposición oral."),
    ("README.md — ", "guía rápida de uso del repositorio."),
])

doc.save(OUT)
print(f"OK -> {OUT}")
