"""On-demand calculation on a separate ROS node. No motion publishers."""
import json
import sys

from rclpy.node import Node
from std_msgs.msg import String
from half_control.node import run
from .trials import evaluate, VERSION


class Experiments(Node):
    def __init__(self):
        super().__init__('half_experiments')
        self.report = self.create_publisher(String, 'half/trials/report', 3)
        self.create_subscription(String, 'half/trials/request', self.compute, 3)

    def compute(self, message):
        try:
            if len(message.data) > 4096:
                raise ValueError('Request too large')
            report = evaluate(json.loads(message.data))
        except (ValueError, TypeError, OverflowError, RecursionError):
            report = dict(version=VERSION, error='invalid_trial')
        self.report.publish(String(data=json.dumps(report, allow_nan=False, separators=(',', ':'))))


def main():
    run(Experiments)


def replay():
    """Read only inputs, never trust computed values in a received report."""
    content = sys.stdin.read(131073)
    if len(content) > 131072:
        raise SystemExit('Expected a trial smaller than 128 KiB')
    try:
        data = json.loads(content)
        request = {key: data[key] for key in ('version', 'case', 'inputs')}
        if (data.get('model_version') == '0.3.0' and request['case'] == 'approach'
                and isinstance(request['inputs'], dict)):
            request['inputs']['drive'] = 'ideal'
        result = evaluate(request)
    except (KeyError, ValueError, TypeError, OverflowError, RecursionError):
        raise SystemExit('Invalid HALF trial')
    print(json.dumps(result, allow_nan=False, separators=(',', ':')))
