"""Shared tray geometry and moving frames. Keep one TF parent per child."""
from math import cos, sin
from xml.etree import ElementTree as ET

from geometry_msgs.msg import TransformStamped
from visualization_msgs.msg import Marker, MarkerArray

from half_description.geometry import V20
from half_description.model import COLORS, upper


def shapes(module):
    root = ET.Element('robot')
    upper(root, V20, module)
    items = []
    for frame in ('upper_tray', 'upper_load'):
        for visual in root.findall(f"./link[@name='{frame}']/visual"):
            geometry = visual.find('geometry')[0]
            box = geometry.tag == 'box'
            size = (list(map(float, geometry.get('size').split())) if box else
                    [2*float(geometry.get('radius'))]*2+[float(geometry.get('length'))])
            items.append(dict(frame=frame, box=box, size=size,
                              xyz=list(map(float, visual.find('origin').get('xyz').split())),
                              color=list(map(float, COLORS[visual.find('material').get('name')].split()))))
    return items


def transform(stamp, parent, child, x, y, z, yaw):
    tf = TransformStamped()
    tf.header.stamp, tf.header.frame_id, tf.child_frame_id = stamp, parent, child
    t = tf.transform
    t.translation.x, t.translation.y, t.translation.z = x, y, z
    t.rotation.z, t.rotation.w = sin(yaw/2), cos(yaw/2)
    return tf


class TrayDisplay:
    def __init__(self, node):
        self.pub = node.create_publisher(MarkerArray, 'upper/markers', 2)
        self.key = None
        self.markers = MarkerArray()

    def update(self, module, tray, stamp, broadcaster):
        if tray is None and self.key is None:
            return
        if tray:
            x, y, yaw, z = tray
            broadcaster.sendTransform([
                transform(stamp, 'odom', 'upper_tray', x, y, z, yaw),
                transform(stamp, 'upper_tray', 'upper_load', 0., 0., module['tray_m'][2], 0.)])
        key = module['id'] if tray else None
        if key != self.key:
            self.key = key
            self.markers = MarkerArray()
            clear = Marker()
            clear.action = Marker.DELETEALL
            clear.header.frame_id, clear.header.stamp = 'odom', stamp
            if tray:
                for i, shape in enumerate(shapes(module)):
                    m = Marker()
                    m.header.frame_id = shape['frame']
                    m.ns, m.id, m.frame_locked = 'upper', i, True
                    m.type = Marker.CUBE if shape['box'] else Marker.CYLINDER
                    m.pose.position.x, m.pose.position.y, m.pose.position.z = shape['xyz']
                    m.pose.orientation.w = 1.
                    m.scale.x, m.scale.y, m.scale.z = shape['size']
                    m.color.r, m.color.g, m.color.b = shape['color']
                    m.color.a = 1.
                    m.lifetime.nanosec = 600000000
                    self.markers.markers.append(m)
            self.pub.publish(MarkerArray(markers=[clear]))
        if tray:
            for m in self.markers.markers:
                m.header.stamp = stamp
            self.pub.publish(self.markers)
