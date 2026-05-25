#!/usr/bin/env bash
# warmup_gazebo.sh — precachea modelos de TurtleBot3 en ~/.gazebo/models y prueba
# que gzserver arranca con el mundo. Úsalo UNA vez tras instalar, y cada vez que
# Gazebo se quede en negro: te dice si el problema es modelos, GL, o spawn.
set -e

TB3_GAZEBO_SHARE="/opt/ros/humble/share/turtlebot3_gazebo"

echo "==> Copiando modelos TurtleBot3 a ~/.gazebo/models (evita descargas online)"
mkdir -p ~/.gazebo/models
cp -rn "${TB3_GAZEBO_SHARE}/models/." ~/.gazebo/models/
ls ~/.gazebo/models/ | head

echo ""
echo "==> Variables de entorno recomendadas para WSL2 + Gazebo:"
cat <<'EOF'
  export TURTLEBOT3_MODEL=waffle_pi
  export __GL_THREADED_OPTIMIZATIONS=0   # estabiliza driver NVIDIA en WSLg
  export GAZEBO_MODEL_PATH=$HOME/.gazebo/models:/opt/ros/humble/share/turtlebot3_gazebo/models
  # Si TODO falla en negro, descomenta esta y reintenta (renderizado software, lento):
  # export LIBGL_ALWAYS_SOFTWARE=1
EOF

echo ""
echo "==> Test 1: ¿Funciona OpenGL en este WSL?"
if command -v glxinfo >/dev/null 2>&1; then
    glxinfo -B 2>/dev/null | grep -E "OpenGL renderer|OpenGL version" || echo "  (glxinfo no devolvió info)"
else
    echo "  glxinfo no instalado. Para instalar:  sudo apt install mesa-utils"
fi

echo ""
echo "==> Test 2: arrancando gzserver con turtlebot3_world.world (5 s)..."
export TURTLEBOT3_MODEL=waffle_pi
export __GL_THREADED_OPTIMIZATIONS=0
timeout 5 gzserver --verbose \
    -s libgazebo_ros_init.so -s libgazebo_ros_factory.so \
    "${TB3_GAZEBO_SHARE}/worlds/turtlebot3_world.world" \
    > /tmp/gzserver_warmup.log 2>&1 || true

if grep -q "Gazebo multi-robot simulator" /tmp/gzserver_warmup.log; then
    echo "  OK: gzserver arrancó."
else
    echo "  FALLO: revisa /tmp/gzserver_warmup.log"
    tail -20 /tmp/gzserver_warmup.log
fi

echo ""
echo "==> Listo. Si gzserver arrancó OK pero gzclient se queda en negro,"
echo "    es problema de GL/WSLg. Soluciones por orden:"
echo "      1) cierra todo Gazebo:   pkill -9 gzserver; pkill -9 gzclient"
echo "      2) wsl --shutdown desde PowerShell, reabre WSL"
echo "      3) export LIBGL_ALWAYS_SOFTWARE=1 antes del launch"
echo "      4) lanza headless y mira por rqt:"
echo "         ros2 launch vla_turtlebot vla_world.launch.py headless:=true"
echo "         ros2 run rqt_image_view rqt_image_view /camera/image_raw"
