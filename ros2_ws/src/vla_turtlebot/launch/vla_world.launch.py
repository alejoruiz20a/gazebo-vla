"""Lanza Gazebo (server primero, cliente después) + spawn TurtleBot3 + VLA.

Por qué este launch no es el típico include:
  En WSL2 + Gazebo Classic la GUI (gzclient) suele iniciar lento y compite
  con spawn_entity por la GPU/CPU. Resultado: pantalla negra o robot que
  no aparece. Aquí arrancamos:
    1) gzserver (headless)
    2) robot_state_publisher (+ TF estática)
    3) spawn_entity, sólo cuando gzserver está vivo (delay)
    4) gzclient, después de que el robot esté en el mundo
    5) vla_node
"""
import os
from launch import LaunchDescription
from launch.actions import (
    ExecuteProcess, DeclareLaunchArgument, SetEnvironmentVariable,
    TimerAction, RegisterEventHandler,
)
from launch.event_handlers import OnProcessStart
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    tb3_gazebo = get_package_share_directory("turtlebot3_gazebo")

    world_arg = DeclareLaunchArgument(
        "world", default_value="turtlebot3_world.world",
        description="Nombre del .world dentro de turtlebot3_gazebo/worlds/"
    )
    headless_arg = DeclareLaunchArgument(
        "headless", default_value="false",
        description="Si 'true', no arranca gzclient (útil para depurar)."
    )
    instr_arg = DeclareLaunchArgument(
        "instruction",
        default_value="explore the room and avoid obstacles",
    )
    x_arg = DeclareLaunchArgument("x", default_value="-2.0")
    y_arg = DeclareLaunchArgument("y", default_value="-0.5")
    yaw_arg = DeclareLaunchArgument("yaw", default_value="0.0")

    world_path = PathJoinSubstitution([tb3_gazebo, "worlds", LaunchConfiguration("world")])
    sdf_path = os.path.join(tb3_gazebo, "models", "turtlebot3_waffle_pi", "model.sdf")
    urdf_path = os.path.join(tb3_gazebo, "..", "turtlebot3_description", "urdf",
                             "turtlebot3_waffle_pi.urdf")
    # robot_state_publisher mejor lee el URDF directamente del paquete description
    urdf_path = os.path.join(
        get_package_share_directory("turtlebot3_description"),
        "urdf", "turtlebot3_waffle_pi.urdf"
    )
    with open(urdf_path, "r") as f:
        robot_desc = f.read()

    set_model = SetEnvironmentVariable("TURTLEBOT3_MODEL", "waffle_pi")
    # Estabilidad WSLg / NVIDIA
    set_gpu_thread = SetEnvironmentVariable("__GL_THREADED_OPTIMIZATIONS", "0")
    # Aseguramos que Gazebo encuentre los modelos sin tirar de internet
    extra_models = os.pathsep.join([
        os.path.join(tb3_gazebo, "models"),
        os.path.expanduser("~/.gazebo/models"),
    ])
    set_models = SetEnvironmentVariable("GAZEBO_MODEL_PATH", extra_models)

    # 1) gzserver — siempre
    gzserver = ExecuteProcess(
        cmd=["gzserver", "--verbose",
             "-s", "libgazebo_ros_init.so",
             "-s", "libgazebo_ros_factory.so",
             world_path],
        output="screen",
    )

    # 2) robot_state_publisher
    rsp = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        output="screen",
        parameters=[{"use_sim_time": True, "robot_description": robot_desc}],
    )

    # 3) spawn_entity — esperamos 4 s a que gzserver esté listo
    spawn = TimerAction(period=4.0, actions=[
        Node(
            package="gazebo_ros",
            executable="spawn_entity.py",
            arguments=[
                "-entity", "waffle_pi",
                "-file", sdf_path,
                "-x", LaunchConfiguration("x"),
                "-y", LaunchConfiguration("y"),
                "-Y", LaunchConfiguration("yaw"),
            ],
            output="screen",
        ),
    ])

    # 4) gzclient — sólo si no es headless, y después de que se spawnee
    gzclient = TimerAction(period=8.0, actions=[
        ExecuteProcess(
            cmd=["gzclient", "--verbose"],
            output="screen",
            condition=None,  # se controla con LaunchConfiguration abajo
        )
    ])

    # 5) VLA node — después del spawn
    vla = TimerAction(period=10.0, actions=[
        Node(
            package="vla_turtlebot",
            executable="vla_node",
            name="vla_node",
            output="screen",
            parameters=[{
                "use_sim_time": True,
                "instruction": LaunchConfiguration("instruction"),
                "control_period_s": 1.8,
                "camera_topic": "/camera/image_raw",
                "scan_topic": "/scan",
                "cmd_vel_topic": "/cmd_vel",
            }],
        ),
    ])

    # Para soportar headless de forma simple, condicionamos gzclient con OpaqueFunction
    from launch.actions import OpaqueFunction

    def maybe_gzclient(context, *args, **kwargs):
        if context.launch_configurations.get("headless", "false").lower() == "true":
            return []
        return [gzclient]

    return LaunchDescription([
        world_arg, headless_arg, instr_arg, x_arg, y_arg, yaw_arg,
        set_model, set_gpu_thread, set_models,
        gzserver, rsp, spawn,
        OpaqueFunction(function=maybe_gzclient),
        vla,
    ])
