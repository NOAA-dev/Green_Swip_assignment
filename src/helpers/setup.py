from setuptools import find_packages, setup

package_name = 'helpers'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='chirag',
    maintainer_email='chiraggujrathi1313@gmail.com',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'mock_sensors = helpers.mock_sensors:main',
            'mock_nav2_server = helpers.mock_nav2_server:main',
            'nav2_commander_task = helpers.nav2_commander_task:main',
            'vision_control = helpers.Vision_control_starter:main',
        ],
    },
)
