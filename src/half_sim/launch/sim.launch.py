from ament_index_python.packages import get_package_share_path
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument as Arg, OpaqueFunction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration as Config
from launch_ros.actions import Node

from half_description.geometry import PROFILES
from half_description.model import model
from half_sim.equipment import catalog


def nodes(context):
    key = Config('profile').perform(context)
    module = Config('upper').perform(context)
    if module != 'default' and key != 'v20':
        raise ValueError('This four-point interface requires the V20 mule')
    catalog(get_package_share_path('half_description')/'modules', module)
    description = model(PROFILES[key])
    share = get_package_share_path('half_sim')
    return [
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             parameters=[{'robot_description': description, 'publish_frequency': 50.0}]),
        Node(package='half_sim', executable='simulator', parameters=[{
            'profile': key, 'upper': module, 'energy_config': Config('energy_config').perform(context),
            'packs': int(Config('packs').perform(context)), 'pack_wh': int(Config('pack_wh').perform(context))}],
             output='screen'),
        Node(package='half_sim', executable='equipment', parameters=[{'upper': module}],
             condition=IfCondition(Config('emulator'))),
        Node(package='half_sim', executable='electronics', condition=IfCondition(Config('electronics'))),
        Node(package='half_sim', executable='console', condition=IfCondition(Config('web')),
             parameters=[{'profile': key, 'port': int(Config('port').perform(context)),
                          'upper': str(module)}], output='screen'),
        Node(package='rviz2', executable='rviz2', arguments=['-d', str(share/'rviz/half.rviz')],
             condition=IfCondition(Config('rviz'))),
    ]


def generate_launch_description():
    return LaunchDescription([
        Arg('profile', default_value='v20', choices=list(PROFILES)),
        Arg('upper', default_value='default', description='default, V20 module ID or manifest path'),
        Arg('emulator', default_value='true', description='Run the simulated UpperHALF device'),
        Arg('electronics', default_value='true', description='Emulate the four monitored links'),
        Arg('packs', default_value='0', description='Number of active packs, 0 for profile default'),
        Arg('pack_wh', default_value='1000', choices=['1000', '1300']),
        Arg('energy_config', default_value=str(get_package_share_path('half_sim')/'config/energy.json')),
        Arg('web', default_value='false'), Arg('port', default_value='8848'),
        Arg('rviz', default_value='false'), OpaqueFunction(function=nodes),
    ])
