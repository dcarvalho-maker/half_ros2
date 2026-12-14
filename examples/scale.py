"""An external ROS 2 UpperHALF device. Needs only rclpy and std_msgs."""
import json
import rclpy
from std_msgs.msg import String


def response(q):
    if (q.get('id') != 'scale' or q.get('protocol') != 'half.sim/1' or q.get('revision') != 1
            or q.get('action') not in ('identify', 'idle', 'weigh')):
        return
    # Match the request and its job, so replies from an old visit cannot rearm it.
    reply = {k: q[k] for k in ('session', 'seq', 'job', 'action', 'id', 'revision', 'protocol')}
    reading = {}
    if q['action'] == 'weigh':
        # Replace this ideal virtual measurement with a simulated sensor model.
        reading = {'kg': round(float(q['payload_kg']), 1)}
    draw = {'identify': 0, 'idle': 2, 'weigh': 24}[q['action']]
    return dict(reply, capability='weigh', draw_w=draw, reading=reading, done=False)


def main():
    rclpy.init()
    node = rclpy.create_node('scale_example')
    out = node.create_publisher(String, 'upper/feedback', 5)

    def handle(msg):
        if len(msg.data) > 1024:
            return
        try:
            q = json.loads(msg.data)
            reply = response(q) if isinstance(q, dict) else None
            if reply:
                out.publish(String(data=json.dumps(reply, allow_nan=False)))
        except (ValueError, KeyError, TypeError, RecursionError, OverflowError):
            return

    node.create_subscription(String, 'upper/request', handle, 5)
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
