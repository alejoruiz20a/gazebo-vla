#!/usr/bin/env bash
# install.sh - Instala ROS 2 Humble + Gazebo Classic 11 + TurtleBot3 + dependencias VLA
# Ubuntu 22.04 (WSL2). Todo gratis.
# Uso:  bash install.sh
set -e

SUDO="sudo"
USER_HOME="${HOME:-/home/$(whoami)}"
WS="${USER_HOME}/gazebo-vla/ros2_ws"

echo "==> [1/9] Apt update y utilidades base"
$SUDO apt-get update
$SUDO apt-get install -y curl gnupg lsb-release software-properties-common \
    locales git wget python3-pip build-essential

echo "==> [2/9] Locale UTF-8"
$SUDO locale-gen en_US en_US.UTF-8
$SUDO update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8

echo "==> [3/9] Repos ROS 2"
$SUDO add-apt-repository universe -y
$SUDO curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
    -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] \
http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" \
    | $SUDO tee /etc/apt/sources.list.d/ros2.list > /dev/null
$SUDO apt-get update

echo "==> [4/9] ROS 2 Humble Desktop + herramientas"
$SUDO apt-get install -y ros-humble-desktop \
    python3-colcon-common-extensions python3-rosdep python3-vcstool \
    ros-dev-tools

if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then
  $SUDO rosdep init || true
fi
rosdep update

echo "==> [5/9] Gazebo Classic 11 + integración ROS 2"
$SUDO apt-get install -y gazebo libgazebo-dev \
    ros-humble-gazebo-ros-pkgs ros-humble-gazebo-ros2-control

echo "==> [6/9] TurtleBot3 (paquetes oficiales) + nav2/slam"
$SUDO apt-get install -y \
    ros-humble-turtlebot3 \
    ros-humble-turtlebot3-msgs \
    ros-humble-turtlebot3-simulations \
    ros-humble-turtlebot3-gazebo \
    ros-humble-navigation2 \
    ros-humble-nav2-bringup \
    ros-humble-cv-bridge \
    ros-humble-image-transport \
    ros-humble-rmw-cyclonedds-cpp

echo "==> [7/9] Dependencias Python (VLA: Moondream2 / transformers / torch GPU)"
# torch CUDA 12.1 (compatible con drivers WSL recientes)
pip3 install --upgrade pip
pip3 install --index-url https://download.pytorch.org/whl/cu121 \
    torch==2.3.1 torchvision==0.18.1
pip3 install \
    transformers==4.44.2 \
    accelerate==0.33.0 \
    pillow \
    einops \
    opencv-python \
    huggingface_hub \
    sentencepiece \
    protobuf

echo "==> [8/9] Workspace ROS 2"
mkdir -p "${WS}/src"
# Si el paquete del proyecto está en gazebo-vla/ros2_ws/src/vla_turtlebot, ya está dentro.
cd "${WS}"
source /opt/ros/humble/setup.bash
rosdep install --from-paths src --ignore-src -r -y || true
colcon build --symlink-install || true

echo "==> [9/9] bashrc"
BRC="${USER_HOME}/.bashrc"
grep -q "source /opt/ros/humble/setup.bash" "$BRC" || \
    echo "source /opt/ros/humble/setup.bash" >> "$BRC"
grep -q "source ${WS}/install/setup.bash" "$BRC" || \
    echo "[ -f ${WS}/install/setup.bash ] && source ${WS}/install/setup.bash" >> "$BRC"
grep -q "TURTLEBOT3_MODEL" "$BRC" || \
    echo "export TURTLEBOT3_MODEL=burger" >> "$BRC"
grep -q "GAZEBO_MODEL_PATH" "$BRC" || \
    echo "export GAZEBO_MODEL_PATH=\$GAZEBO_MODEL_PATH:/opt/ros/humble/share/turtlebot3_gazebo/models" >> "$BRC"
# DISPLAY para WSLg (Win11 ya lo provee, pero por si acaso)
grep -q "LIBGL_ALWAYS_SOFTWARE" "$BRC" || \
    echo "# export LIBGL_ALWAYS_SOFTWARE=1   # descomenta si Gazebo no abre" >> "$BRC"

echo ""
echo "===================================================================="
echo " Instalación lista. Abre una NUEVA terminal o haz: source ~/.bashrc"
echo " Modelo TurtleBot3 por defecto: burger (tiene cámara en waffle_pi)."
echo " Para tener cámara cambia a: export TURTLEBOT3_MODEL=waffle_pi"
echo "===================================================================="
