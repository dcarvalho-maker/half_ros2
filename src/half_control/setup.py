from glob import glob
from setuptools import setup

name = 'half_control'
setup(
    name=name, version='0.4.0', packages=[name],
    description='HALF steering and command arbitration',
    maintainer='HALF maintainers',
    maintainer_email='226322189+dcarvalho-maker@users.noreply.github.com',
    license='Apache-2.0',
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + name]),
        ('share/' + name, ['package.xml']),
        ('share/' + name + '/launch', glob('launch/*.launch.py')),
        ('share/' + name + '/config', glob('config/*.yaml')),
    ],
    entry_points={'console_scripts': ['controller = half_control.node:main']},
)
