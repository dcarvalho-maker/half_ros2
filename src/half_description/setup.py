from glob import glob
from setuptools import setup

name = 'half_description'
setup(
    name=name, version='0.2.0', packages=[name],
    description='HALF mobile base URDF and geometry',
    maintainer='HALF maintainers',
    maintainer_email='226322189+dcarvalho-maker@users.noreply.github.com',
    license='Apache-2.0',
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + name]),
        ('share/' + name, ['package.xml']),
        ('share/' + name + '/urdf', ['urdf/half.urdf']),
        ('share/' + name + '/meshes', glob('meshes/*.stl')),
        ('share/' + name + '/modules', glob('modules/*.json')),
    ],
)
