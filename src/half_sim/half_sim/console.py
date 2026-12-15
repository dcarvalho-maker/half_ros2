"""Small local-only simulation console. No general ROS bridge, no file uploads."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from math import atan2, isfinite
from queue import Queue, Empty, Full
from threading import Thread
from time import monotonic
from urllib.parse import urlsplit

from ament_index_python.packages import get_package_share_path
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import JointState, LaserScan
from std_msgs.msg import String, Float64
from std_srvs.srv import Trigger

from half_control.node import run
from half_description.geometry import PROFILES
from half_description.skin import triangles
from half_description.model import model
from .companion import ALIASES, CUES
from .signature import MAX_DOCUMENT, document
from .posture import order
from .trials import evaluate
from .display import shapes
from .equipment import catalog as equipment_catalog
from .lab import valid_command
from .systems import inventory


def dimensions(p):
    if p.family == 'steer4':
        arm = p.arm(0)
        return dict(length=arm.length, reach=arm.reach, dz=arm.delta[2],
                    limits=[arm.angle(x) for x in p.lift], offset=p.offset)
    if p.family == 'swing4':
        return dict(swing=p.offset)
    if p.offset:
        return dict(front=p.track/2-abs(p.pivots[0][1]) if p.pivots else 0., trail=p.offset)
    return {}


def handler(console, port):
    host = f'127.0.0.1:{port}'

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, body, mime='application/json'):
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get('Host') != host:
                return self.send_error(403)
            if self.path == '/state':
                now = monotonic()
                snapshot = dict(console.state, live=now-console.last < .6,
                                scan_age_s=(now-console.last_scan if console.last_scan else None),
                                state_age_s=(now-console.last if console.last else None))
                return self.reply(json.dumps(snapshot, allow_nan=False).encode())
            path = urlsplit(self.path).path if self.path.startswith('/?') else self.path
            if path in console.pages:
                return self.reply(*console.pages[path])
            self.send_error(404)

        def do_POST(self):
            if (self.path not in ('/input', '/study') or self.headers.get('Host') != host or
                    self.headers.get('Origin') != 'http://'+host or
                    self.headers.get('Content-Type') != 'application/json'):
                return self.send_error(403)
            try:
                size = int(self.headers.get('Content-Length', 0))
                if not 0 < size <= (MAX_DOCUMENT if self.path == '/input' else 4096):
                    return self.send_error(413)
                cmd = json.loads(self.rfile.read(size))
                if self.path == '/study':
                    return self.reply(json.dumps(evaluate(cmd), allow_nan=False).encode())
                if len(str(cmd)) > 512 and not (isinstance(cmd, list) and cmd[:1] == ['signature']):
                    return self.send_error(413)
                if not isinstance(cmd, list) or not valid(cmd):
                    return self.send_error(400)
                console.inputs.put_nowait((monotonic(), cmd))
            except (TypeError, ValueError, OverflowError, RecursionError, Full):
                return self.send_error(400)
            self.reply(b'{}')
    return Handler


def valid(cmd):
    if cmd == ['reset']:
        return True
    if len(cmd) == 2 and cmd[0] == 'lab':
        return valid_command(cmd[1])
    if len(cmd) == 2 and cmd[0] == 'signature':
        try:
            return bool(document(cmd[1]))
        except (ValueError, TypeError):
            return False
    if len(cmd) == 2 and cmd[0] == 'cue':
        if not isinstance(cmd[1], str) or not 1 <= len(cmd[1]) <= 80:
            return False
        key = cmd[1].strip().casefold().rstrip('!.。 ').strip()
        return key in CUES or key in ALIASES or bool(order(cmd[1]))
    if (len(cmd) == 4 and cmd[0] == 'drive') or (len(cmd) == 2 and cmd[0] == 'lift'):
        return all(type(x) in (float, int) and isfinite(x) and abs(x) <= 1 for x in cmd[1:])
    return False


class Console(Node):
    def __init__(self):
        super().__init__('half_console')
        root = get_package_share_path('half_sim')/'web'
        port = self.declare_parameter('port', 8848).value
        key = self.declare_parameter('profile', 'v20').value
        source = self.declare_parameter('upper', 'default').value
        modules, _ = equipment_catalog(get_package_share_path('half_description')/'modules', source)
        equipment = {k: dict(id=k, title=m.get('title', k), task=m['capabilities'][0],
                             watts=m.get('power_w'), mass=m.get('mass_kg'),
                             thickness=m['tray_m'][2], shapes=shapes(m)) for k, m in modules.items()}
        catalog = {k: dict(name=p.title, wheels=len(p.wheels), lift=p.lift, family=p.family,
                           width=p.track, span=p.span, radius=p.radius, upper=p.upper,
                           arms=dimensions(p), deck=p.deck, seat_z=p.seat_z,
                           xml=model(p))
                   for k, p in PROFILES.items()}
        metadata = dict(current=key, models=catalog, equipment=equipment, devices=inventory(),
                        plate=list(triangles()))
        self.pages = {'/profiles': (json.dumps(metadata).encode(), 'application/json')}
        for path in root.iterdir():
            if path.suffix in ('.js', '.html', '.css', '.txt'):
                mime = {'.js': 'text/javascript', '.html': 'text/html',
                        '.css': 'text/css', '.txt': 'text/plain'}[path.suffix]
                url = '/' if path.name == 'index.html' else '/'+path.name
                self.pages[url] = (path.read_bytes(), mime+'; charset=utf-8')
        self.state = {}
        self.last = self.last_scan = 0.
        self.inputs = Queue(10)
        self.create_subscription(JointState, 'joint_states', self.joints, 1)
        self.create_subscription(Odometry, 'odom', self.odom, 1)
        self.create_subscription(LaserScan, 'scan', self.laser, 1)
        self.create_subscription(String, 'companion/state', lambda m: self.state.update(cue=json.loads(m.data)), 1)
        self.create_subscription(String, 'half/status', lambda m: self.state.update(status=m.data), 1)
        self.lab = self.create_publisher(String, 'half/lab', 5)
        for topic, field in [('upper/state', 'upper'), ('half/power', 'power'), ('half/io/state', 'io'),
                             ('half/lab_result', 'result'), ('half/timeline', 'timeline'),
                             ('half/approach/state', 'approach'), ('companion/result', 'artist')]:
            self.create_subscription(String, topic, lambda m, f=field: self.packet(f, m), 5)
        self.drive = self.create_publisher(Twist, 'cmd_vel', 1)
        self.height = self.create_publisher(Float64, 'deck_target', 1)
        self.cue = self.create_publisher(String, 'companion/event', 1)
        self.signature = self.create_publisher(String, 'companion/signature', 1)
        self.reset = self.create_client(Trigger, 'reset_pose')
        self.create_timer(.02, self.process)
        self.server = ThreadingHTTPServer(('127.0.0.1', port), handler(self, port))
        Thread(target=self.server.serve_forever, daemon=True).start()
        self.get_logger().info(f'Open http://127.0.0.1:{port}/')

    def laser(self, msg):
        if (len(msg.ranges) >= 360 and all(isfinite(v) and msg.range_min <= v <= msg.range_max
                                           for v in (msg.ranges[0], msg.ranges[180]))):
            self.state.update(scan=[v if isfinite(v) else None for v in msg.ranges])
            self.last_scan = monotonic()

    def packet(self, field, msg):
        try:
            data = json.loads(msg.data)
            if isinstance(data, dict):
                if field == 'artist':
                    data['reply'] = self.state.get(field, {}).get('reply', 0)+1
                self.state[field] = data
        except (ValueError, RecursionError):
            return

    def joints(self, msg):
        self.state['joints'] = dict(zip(msg.name, msg.position))

    def odom(self, msg):
        p, q, v = msg.pose.pose.position, msg.pose.pose.orientation, msg.twist.twist
        self.state.update(pose=[p.x, p.y, 2*atan2(q.z, q.w)], speed=[v.linear.x, v.linear.y, v.angular.z])
        self.last = monotonic()

    def process(self):
        while True:
            try:
                stamp, cmd = self.inputs.get_nowait()
            except Empty:
                return
            if monotonic()-stamp > .18 or monotonic()-self.last > .6:
                continue
            if cmd[0] == 'drive':
                msg = Twist()
                msg.linear.x, msg.linear.y, msg.angular.z = map(float, cmd[1:])
                self.drive.publish(msg)
            elif cmd[0] == 'lift':
                self.height.publish(Float64(data=float(cmd[1])))
            elif cmd[0] == 'cue':
                self.cue.publish(String(data=cmd[1]))
            elif cmd[0] == 'signature':
                self.signature.publish(String(data=json.dumps(cmd[1], ensure_ascii=False,
                                                               allow_nan=False, separators=(',', ':'))))
            elif cmd[0] == 'reset':
                self.reset.call_async(Trigger.Request())
            elif cmd[0] == 'lab':
                self.lab.publish(String(data=json.dumps(cmd[1], allow_nan=False)))

    def destroy_node(self):
        self.server.shutdown()
        self.server.server_close()
        return super().destroy_node()


def main():
    run(Console)
