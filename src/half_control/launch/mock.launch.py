"""Linux mock hardware bench. Never launch alongside half_sim on the same domain."""
from ament_index_python.packages import get_package_share_path
from launch import LaunchDescription
from launch_ros.actions import Node
from half_description.model import model


def generate_launch_description():
    params = str(get_package_share_path('half_control')/'config/mock.yaml')
    return LaunchDescription([
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             parameters=[{'robot_description': model(mock=True)}],
             remappings=[('joint_states', 'half/display_states')]),
        Node(package='controller_manager', executable='ros2_control_node',
             parameters=[params], output='screen'),
        Node(package='controller_manager', executable='spawner',
             arguments=['joint_state_broadcaster', 'position_group', 'velocity_group',
                        '--param-file', params, '--activate-as-group']),
        Node(package='half_control', executable='controller', output='screen'),
    ])
