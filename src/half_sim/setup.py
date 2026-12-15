from glob import glob
from setuptools import setup

name = 'half_sim'
setup(
    name=name, version='0.3.0', packages=[name],
    description='ROS 2 simulation and development tools for HALF',
    maintainer='HALF maintainers',
    maintainer_email='226322189+dcarvalho-maker@users.noreply.github.com',
    license='Apache-2.0 AND MIT',
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + name]),
        ('share/' + name, ['package.xml']),
        ('share/' + name + '/launch', glob('launch/*.launch.py')),
        ('share/' + name + '/rviz', glob('rviz/*.rviz')),
        ('share/' + name + '/config', glob('config/*.json')),
        ('share/' + name + '/web', glob('web/*')),
    ],
    entry_points={'console_scripts': [
        'simulator = half_sim.node:main',
        'approach = half_sim.approach:main',
        'trials = half_sim.trial_node:main',
        'replay = half_sim.trial_node:replay',
        'console = half_sim.console:main',
        'equipment = half_sim.equipment:main',
        'electronics = half_sim.systems:main',
    ]},
)
