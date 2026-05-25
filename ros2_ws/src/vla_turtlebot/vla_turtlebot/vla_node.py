#!/usr/bin/env python3
"""
vla_node.py — VLA ligero para TurtleBot3 (waffle_pi) en Gazebo.

Mejoras respecto a v1:
  * Fusiona cámara + LIDAR (/scan) en el prompt del VLM. El LIDAR se resume
    como distancias mínimas en 3 sectores (izquierda, centro, derecha) más
    "muy cerca" si algo está por debajo de un umbral.
  * Capa reactiva de seguridad: si hay un obstáculo a < SAFE_DIST en el
    sector frontal, se ignora la salida del VLM y se gira hacia el sector
    más despejado. Esto evita choques aunque el VLM se equivoque.
  * Prompt estilo chain-of-thought corto: "describe brevemente, luego elige".
  * max_new_tokens más alto para permitir razonar y luego se extrae la
    acción con regex sobre la última línea / la última palabra acción.
  * Velocidades algo más conservadoras y antitón ("smoothing") para que el
    robot no rebote entre giros opuestos.
"""
import re
import threading
import math
from dataclasses import dataclass

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy

from sensor_msgs.msg import Image, LaserScan
from geometry_msgs.msg import Twist
from std_msgs.msg import String
from cv_bridge import CvBridge

import numpy as np
import torch
from PIL import Image as PILImage
from transformers import AutoModelForCausalLM, AutoTokenizer


VLM_MODEL_ID = "vikhyatk/moondream2"
VLM_REVISION = "2024-08-26"

# acciones válidas y mapping a velocidades
@dataclass
class ActionSpec:
    linear: float
    angular: float

ACTION_TABLE = {
    "forward":  ActionSpec(0.12,  0.0),
    "backward": ActionSpec(-0.08, 0.0),
    "left":     ActionSpec(0.04,  0.7),
    "right":    ActionSpec(0.04, -0.7),
    "stop":     ActionSpec(0.0,   0.0),
}

# Busca la ÚLTIMA acción mencionada en la respuesta (no la primera)
ACTION_RE = re.compile(r"(forward|left|right|backward|stop)", re.IGNORECASE)

# Capa reactiva
SAFE_DIST_FRONT = 0.45   # m. Por debajo de esto, el reactivo toma el control.
HARD_STOP_DIST  = 0.25   # m. Por debajo: stop y back.
SECTOR_HALF_DEG = 30     # ancho de cada sector (izq/centro/der) = 2*30 = 60°


SYSTEM_PROMPT = (
    "You are the controller of a small mobile robot (TurtleBot3) navigating "
    "indoors with a forward RGB camera and a 2D lidar.\n"
    "You will receive:\n"
    " - one image from the robot's camera (forward view)\n"
    " - a short text summary of lidar distances in three frontal sectors\n"
    " - a high level user instruction\n"
    "Decide the next short action from EXACTLY this set: "
    "forward, left, right, backward, stop.\n"
    "Reasoning rules:\n"
    " * If the lidar says 'front <0.6 m' the path is blocked — do NOT go forward.\n"
    " * Prefer turning toward the sector with the largest free distance.\n"
    " * If the user instruction names a visible object/colour/landmark, "
    "   turn so it is centred in the view, then go forward.\n"
    " * Use 'stop' only when the user goal seems achieved.\n"
    "Answer format (IMPORTANT, two lines):\n"
    "  Scene: <one short sentence about what you see and where free space is>\n"
    "  Action: <one of forward|left|right|backward|stop>"
)


class VLANode(Node):
    def __init__(self):
        super().__init__("vla_node")

        self.declare_parameter("control_period_s", 1.8)
        self.declare_parameter("instruction", "explore the room and avoid obstacles")
        self.declare_parameter("camera_topic", "/camera/image_raw")
        self.declare_parameter("scan_topic", "/scan")
        self.declare_parameter("cmd_vel_topic", "/cmd_vel")
        self.declare_parameter("device", "cuda" if torch.cuda.is_available() else "cpu")

        self.control_period = float(self.get_parameter("control_period_s").value)
        self.instruction = str(self.get_parameter("instruction").value)
        cam_topic = str(self.get_parameter("camera_topic").value)
        scan_topic = str(self.get_parameter("scan_topic").value)
        cmd_topic = str(self.get_parameter("cmd_vel_topic").value)
        self.device = str(self.get_parameter("device").value)

        self.bridge = CvBridge()
        self._last_frame = None
        self._last_scan = None
        self._lock = threading.Lock()
        self._last_action = "stop"

        sensor_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=1,
        )
        self.create_subscription(Image, cam_topic, self._on_image, sensor_qos)
        self.create_subscription(LaserScan, scan_topic, self._on_scan, sensor_qos)
        self.create_subscription(String, "/vla/instruction", self._on_instr, 10)
        self.pub_cmd = self.create_publisher(Twist, cmd_topic, 10)
        self.pub_reason = self.create_publisher(String, "/vla/reasoning", 10)

        self.get_logger().info(f"Loading VLM {VLM_MODEL_ID} on {self.device} ...")
        torch_dtype = torch.float16 if self.device == "cuda" else torch.float32
        self.tokenizer = AutoTokenizer.from_pretrained(VLM_MODEL_ID, revision=VLM_REVISION)
        self.model = AutoModelForCausalLM.from_pretrained(
            VLM_MODEL_ID, revision=VLM_REVISION,
            trust_remote_code=True, torch_dtype=torch_dtype,
        ).to(self.device)
        self.model.eval()
        self.get_logger().info("VLM loaded. Starting control loop.")

        self.timer = self.create_timer(self.control_period, self._tick)

    # ---------- callbacks ----------
    def _on_image(self, msg: Image):
        try:
            cv = self.bridge.imgmsg_to_cv2(msg, desired_encoding="rgb8")
            with self._lock:
                self._last_frame = cv
        except Exception as e:
            self.get_logger().warn(f"cv_bridge error: {e}")

    def _on_scan(self, msg: LaserScan):
        with self._lock:
            self._last_scan = msg

    def _on_instr(self, msg: String):
        self.instruction = msg.data.strip()
        self.get_logger().info(f"New instruction: {self.instruction!r}")

    # ---------- lidar summary ----------
    def _sector_distances(self, scan: LaserScan):
        """Devuelve (front, left, right) en metros. None si no hay scan válido."""
        if scan is None:
            return None
        ranges = np.array(scan.ranges, dtype=np.float32)
        # filtrar inf/NaN/0
        ranges = np.where(np.isfinite(ranges) & (ranges > 0.05), ranges, np.inf)
        n = len(ranges)
        if n == 0:
            return None
        # Suponemos que el índice 0 corresponde a angle_min y el robot mira hacia +X.
        # En TurtleBot3 Gazebo, angle_min = -pi y angle_increment = 2*pi/360 (típicamente),
        # con el frontal alrededor del índice 0 (0 rad) sólo si angle_min=0. Para ser
        # robustos, calculamos a partir de angle_min/increment.
        angles = scan.angle_min + np.arange(n) * scan.angle_increment  # rad, en [-pi,pi]
        deg = np.degrees(angles)

        def min_in_sector(center_deg, half=SECTOR_HALF_DEG):
            mask = (deg >= center_deg - half) & (deg <= center_deg + half)
            if not np.any(mask):
                return float("inf")
            return float(np.min(ranges[mask]))

        front = min_in_sector(0.0)
        left  = min_in_sector(+60.0)   # 60° a la izquierda
        right = min_in_sector(-60.0)
        return front, left, right

    def _lidar_text(self, dists):
        if dists is None:
            return "lidar: unavailable"
        f, l, r = dists
        def fmt(x): return f"{x:.2f} m" if math.isfinite(x) else ">3.5 m"
        return f"lidar: front={fmt(f)}, left={fmt(l)}, right={fmt(r)}"

    # ---------- reactive safety ----------
    def _reactive_override(self, dists):
        """Si el frontal está peligrosamente cerca, decidimos sin VLM."""
        if dists is None:
            return None
        f, l, r = dists
        if f < HARD_STOP_DIST:
            return ("backward" if (f < HARD_STOP_DIST * 0.8) else "stop"), "hard-stop: obstacle very close"
        if f < SAFE_DIST_FRONT:
            # gira hacia el lado más libre
            if l >= r:
                return "left", f"reactive: front={f:.2f} blocked, left freer ({l:.2f} vs {r:.2f})"
            else:
                return "right", f"reactive: front={f:.2f} blocked, right freer ({r:.2f} vs {l:.2f})"
        return None

    # ---------- control loop ----------
    def _tick(self):
        with self._lock:
            frame = None if self._last_frame is None else self._last_frame.copy()
            scan = self._last_scan
        if frame is None:
            self.get_logger().warn("No camera frame yet.")
            return

        dists = self._sector_distances(scan)

        # 1) capa reactiva (seguridad)
        override = self._reactive_override(dists)
        if override is not None:
            action, why = override
            self._publish_action(action)
            self.pub_reason.publish(String(data=f"[REACTIVE] {why} -> {action}"))
            self.get_logger().info(f"[REACTIVE] {why} -> {action}")
            self._last_action = action
            return

        # 2) VLM
        pil = PILImage.fromarray(frame)
        lidar_txt = self._lidar_text(dists)
        user_block = (
            f"User instruction: {self.instruction}\n"
            f"Sensor: {lidar_txt}\n"
            f"Previous action: {self._last_action}\n"
            "Now follow the answer format strictly."
        )
        prompt = f"{SYSTEM_PROMPT}\n\n{user_block}"

        try:
            with torch.inference_mode():
                answer = self.model.answer_question(
                    self.model.encode_image(pil),
                    prompt,
                    self.tokenizer,
                    max_new_tokens=60,
                )
        except Exception as e:
            self.get_logger().error(f"VLM inference failed: {e}")
            self._publish_action("stop")
            return

        action = self._parse_action(answer)
        # anti-oscilación: si el VLM alterna left<->right cada tick, calmamos
        if {action, self._last_action} == {"left", "right"}:
            action = "forward" if (dists and math.isfinite(dists[0]) and dists[0] > 0.7) else "stop"

        msg = f"VLM raw={answer.strip()!r} | {lidar_txt} -> {action}"
        self.pub_reason.publish(String(data=msg))
        self.get_logger().info(msg)
        self._publish_action(action)
        self._last_action = action

    # ---------- parsing ----------
    def _parse_action(self, text: str) -> str:
        if not text:
            return "stop"
        # prioridad: línea que empiece por "Action:"
        for line in text.splitlines()[::-1]:
            if "action" in line.lower():
                m = ACTION_RE.search(line)
                if m:
                    return m.group(1).lower()
        # fallback: última coincidencia en todo el texto
        matches = ACTION_RE.findall(text)
        return matches[-1].lower() if matches else "stop"

    def _publish_action(self, action: str):
        spec = ACTION_TABLE.get(action, ACTION_TABLE["stop"])
        t = Twist()
        t.linear.x = spec.linear
        t.angular.z = spec.angular
        self.pub_cmd.publish(t)


def main(args=None):
    rclpy.init(args=args)
    node = VLANode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            node.pub_cmd.publish(Twist())
        except Exception:
            pass
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
