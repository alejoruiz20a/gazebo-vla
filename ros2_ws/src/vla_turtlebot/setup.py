from setuptools import setup
import os
from glob import glob

package_name = 'vla_turtlebot'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='aleam',
    maintainer_email='user@example.com',
    description='VLA controller for TurtleBot3',
    license='MIT',
    entry_points={
        'console_scripts': [
            'vla_node = vla_turtlebot.vla_node:main',
            'instruction_pub = vla_turtlebot.instruction_pub:main',
        ],
    },
)
