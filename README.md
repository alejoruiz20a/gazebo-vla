# gazebo-vla — TurtleBot3 controlado por un modelo VLA en Gazebo

Integración de un modelo **Visión-Lenguaje-Acción (VLA)** sobre un
**TurtleBot3 waffle_pi** simulado en **Gazebo Classic 11** y comunicado
mediante **ROS 2 Humble**. El robot interpreta órdenes en lenguaje natural
(p. ej. *"explora la habitación evitando obstáculos"*), las combina con la
imagen de su cámara frontal y un resumen del LIDAR, y produce comandos de
velocidad sobre `/cmd_vel`.

Todo el stack es **100 % software libre**, sin claves de API ni servicios
de pago. Probado en **Ubuntu 22.04 dentro de WSL2** con **RTX 4060 (8 GB)**.

> Para una descripción extensa del proyecto (objetivos, arquitectura,
> decisiones de diseño y conclusiones) ver el documento adjunto
> `proyecto_gazebo_vla.docx`. Para la versión web de presentación,
> `presentation.html`.

---

## Stack

| Componente | Versión | Función |
|---|---|---|
| Ubuntu | 22.04 LTS (WSL2) | Sistema base |
| ROS 2 | Humble Hawksbill | Middleware de mensajería pub/sub |
| Gazebo | Classic 11 | Simulador 3D con física ODE |
| TurtleBot3 | waffle_pi | Robot diferencial con cámara RGB + LIDAR 360° |
| Modelo VLA | Moondream2 (~2 B) | Decide la acción a partir de imagen + texto |
| PyTorch | 2.3 + CUDA 12.1 | Inferencia en GPU |
| Transformers | 4.44 | Carga y ejecución del modelo |

---

## 1. Instalación desde cero

Requisitos previos: Windows 11 con WSL2 + Ubuntu 22.04, driver NVIDIA en
Windows, GPU con ≥ 6 GB de VRAM, conexión a internet.

```bash
# 1) Permisos (sólo si el repo se copió desde Windows)
sudo chown -R $USER:$USER ~/gazebo-vla
chmod +x ~/gazebo-vla/scripts/*.sh

# 2) Instalación completa (15–25 min)
cd ~/gazebo-vla
bash scripts/install.sh

# 3) Cargar entorno
source ~/.bashrc
```

El script instala ROS 2 Humble Desktop, Gazebo Classic 11, los paquetes
de TurtleBot3 + Nav2, PyTorch con CUDA 12.1, `transformers`, `cv_bridge`,
y deja registradas las variables de entorno en `~/.bashrc`.

## 2. Compilar el paquete del proyecto

```bash
cd ~/gazebo-vla/ros2_ws
colcon build --symlink-install
source install/setup.bash
```

## 3. Precarga de modelos de Gazebo (una sola vez)

Evita descargas en tiempo de ejecución y diagnostica problemas de OpenGL
bajo WSLg:

```bash
bash ~/gazebo-vla/scripts/warmup_gazebo.sh
```

## 4. Lanzar la simulación

```bash
ros2 launch vla_turtlebot vla_world.launch.py \
    instruction:="go forward and avoid obstacles"
```

Esto arranca, en orden controlado: `gzserver` → `robot_state_publisher`
→ spawn del TurtleBot3 → `gzclient` (GUI) → `vla_node`. La primera vez
descarga los pesos del modelo VLA (~3.7 GB) en `~/.cache/huggingface/`.

### Cambiar la instrucción en caliente

En otra terminal:

```bash
source ~/gazebo-vla/ros2_ws/install/setup.bash
ros2 run vla_turtlebot instruction_pub \
    "turn left until you see a wall, then stop"
```

### Inspección y depuración

```bash
# Decisiones del modelo VLA
ros2 topic echo /vla/reasoning

# Imagen que ve el robot
ros2 run rqt_image_view rqt_image_view /camera/image_raw

# Velocidades comandadas
ros2 topic echo /cmd_vel
```

### Modo headless (sin GUI de Gazebo)

Útil si la GUI presenta problemas en WSL2:

```bash
ros2 launch vla_turtlebot vla_world.launch.py \
    headless:=true \
    instruction:="explore and avoid obstacles"
```

---

## Topics ROS 2

| Topic | Tipo | Dirección | Función |
|---|---|---|---|
| `/camera/image_raw` | `sensor_msgs/Image` | Gazebo → vla_node | Vista frontal RGB |
| `/scan` | `sensor_msgs/LaserScan` | Gazebo → vla_node | LIDAR 360°, base de la capa reactiva |
| `/vla/instruction` | `std_msgs/String` | Usuario → vla_node | Orden en lenguaje natural |
| `/cmd_vel` | `geometry_msgs/Twist` | vla_node → Gazebo | Velocidad lineal y angular |
| `/vla/reasoning` | `std_msgs/String` | vla_node → (debug) | Decisión y contexto |

---

## Cómo funciona el nodo `vla_node`

Cada ~1.8 segundos:

1. **Captura sincronizada** del último frame de cámara y del último `LaserScan`.
2. **Resumen del LIDAR** en 3 sectores: frente (±30°), izquierda (60° ±30°),
   derecha (−60° ±30°).
3. **Capa reactiva de seguridad**: si `front < 0.45 m` gira al sector más
   libre; si `front < 0.25 m` retrocede o se detiene. Esta capa vetoa al
   modelo cuando es necesario, garantizando que no haya colisiones.
4. **Prompt multimodal**: rol del robot + instrucción del usuario + resumen
   del LIDAR + acción anterior + formato exigido (`Scene: ... / Action: ...`).
5. **Inferencia del modelo VLA** (Moondream2 en FP16, GPU).
6. **Parseo y filtro anti-oscilación**: si la acción alterna
   `left ↔ right` entre iteraciones, se fuerza `forward` o `stop`.
7. **Publicación de `Twist`** en `/cmd_vel`.

---

## Estructura del repositorio

```
gazebo-vla/
├── scripts/
│   ├── install.sh           # instalación automatizada del entorno completo
│   ├── warmup_gazebo.sh     # precarga de modelos + diagnóstico GL
│   └── build_docx.py        # genera el documento de proyecto (.docx)
├── ros2_ws/src/vla_turtlebot/
│   ├── package.xml, setup.py, setup.cfg
│   ├── launch/
│   │   └── vla_world.launch.py     # arranque ordenado de Gazebo + VLA
│   └── vla_turtlebot/
│       ├── vla_node.py             # nodo principal: percepción + VLA + control
│       └── instruction_pub.py      # publica instrucciones en lenguaje natural
├── proyecto_gazebo_vla.docx        # documento académico del proyecto
├── presentation.html               # material de apoyo para la exposición
└── README.md
```

---

## Resolución de problemas

- **Gazebo se queda en negro al arrancar (WSL2).** Causa habitual: condición
  de carrera entre `gzserver` y `gzclient` bajo WSLg. El launch propio ya
  arranca los procesos en orden y con esperas. Si aun así pasa:
  ```bash
  pkill -9 gzserver gzclient 2>/dev/null
  bash ~/gazebo-vla/scripts/warmup_gazebo.sh
  # último recurso (renderizado software, lento):
  export LIBGL_ALWAYS_SOFTWARE=1
  ```
  o usa el modo `headless:=true`.
- **Sin GPU disponible.** El nodo cae a CPU automáticamente, pero la
  inferencia será muy lenta (>10 s). Sube `control_period_s` a 5.0.
- **El robot no se mueve.** Comprueba que llegan mensajes a
  `/cmd_vel` y mira `/vla/reasoning`. Si el modelo siempre dice `stop`,
  prueba una instrucción más explícita (*"move forward"*).
- **`TURTLEBOT3_MODEL` sin cámara.** Asegúrate de usar `waffle_pi`, no
  `burger` (este último no tiene cámara).

---

## Documentación adicional

- `proyecto_gazebo_vla.docx` — documento académico completo: objetivos,
  arquitectura, instalación, ejecución, decisiones de diseño y conclusiones.
- `presentation.html` — versión web para exposición oral del proyecto.
