from glob import glob

from setuptools import setup

package_name = 'dynnav_bringup'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
        ('share/' + package_name + '/rviz', glob('rviz/*.rviz')),
    ],
    scripts=glob('scripts/*.py'),
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Panagiota Grosdouli',
    maintainer_email='75089541+panagiotagrosdouli@users.noreply.github.com',
    description='Unified Gazebo, SLAM and Nav2 bringup for DynNav.',
    license='Apache-2.0',
)
