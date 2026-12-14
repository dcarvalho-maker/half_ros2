from ament_index_python.packages import get_package_share_path
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument as Arg, OpaqueFunction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration as Config
from launch_ros.actions import Node

from half_description.geometry import PROFILES
from half_description.model import model, read_module


def nodes(context):
    key = Config('profile').perform(context)
    module = Config('upper').perform(context)
    if module == 'cargo':
        module = get_package_share_path('half_description')/'modules/cargo.json'
    data = None if module == 'default' else read_module(module)
    description = model(PROFILES[key], data)
    share = get_package_share_path('half_sim')
    return [
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             parameters=[{'robot_description': description, 'publish_frequency': 50.0}]),
        Node(package='half_sim', executable='simulator', parameters=[{'profile': key}],
             output='screen'),
        Node(package='half_sim', executable='console', condition=IfCondition(Config('web')),
             parameters=[{'profile': key, 'port': int(Config('port').perform(context)),
                          'upper': str(module)}], output='screen'),
        Node(package='rviz2', executable='rviz2', arguments=['-d', str(share/'rviz/half.rviz')],
             condition=IfCondition(Config('rviz'))),
    ]


def generate_launch_description():
    return LaunchDescription([
        Arg('profile', default_value='v20', choices=list(PROFILES)),
        Arg('upper', default_value='default', description='default, cargo or V20 manifest path'),
        Arg('web', default_value='false'), Arg('port', default_value='8848'),
        Arg('rviz', default_value='false'), OpaqueFunction(function=nodes),
    ])
