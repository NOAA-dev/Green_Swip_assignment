# GREENSWIP Autonomy Sprint: ROS 2 Workspace

A ROS 2 workspace with three independently launched modules:

| Module | What it does | Launch file |
|---|---|---|
| A | Sensor fusion: mock wheel odometry and IMU filtered by a `robot_localization` EKF | `module_A.launch.xml` |
| B | Vision control: follows a green target in a video and publishes `/cmd_vel` | `module_B.launch.xml` |
| C | Waypoint navigation against a **mock** Nav2 `FollowWaypoints` server | `module_C.launch.xml` |

> **Before running Module B:** the video path is hardcoded to one machine. You must change it or override it. See [Module B](#module-b-vision-control).

## Repository structure

```
<workspace_root>/
└── src/
    ├── helpers/                          # ament_python package: all Python nodes
    │   ├── helpers/
    │   │   ├── __init__.py
    │   │   ├── mock_sensors.py           # Mock odometry + IMU publisher (A)
    │   │   ├── Vision_control_starter.py # Vision-based controller (B)
    │   │   ├── mock_nav2_server.py       # Mock FollowWaypoints action server (C)
    │   │   └── nav2_commander_task.py    # Waypoint mission client (C)
    │   ├── resource/
    │   │   └── helpers                   # ament index marker
    │   ├── test/
    │   ├── package.xml
    │   ├── setup.cfg
    │   └── setup.py                      # Defines the executables
    │
    └── program_bringup/                  # ament_cmake package: launch and config
        ├── config/
        │   ├── default.rviz              # RViz layout (A and C)
        │   ├── ekf_buggy.yaml            # EKF parameters (A)
        │   └── nav2_params_snippet.yaml  # Planner, controller, footprint (C)
        ├── launch/
        │   ├── module_A.launch.xml
        │   ├── module_B.launch.xml
        │   └── module_C.launch.xml
        ├── CMakeLists.txt
        └── package.xml
```

Module B also needs an input video. The default path expects it at `src/sample_path.mp4`.

 
## Node reference: Modules B and C
 
| Item | `Vision_control_starter.py` (B) | `nav2_commander_task.py` (C) |
|---|---|---|
| Executable | `vision_control` | `nav2_commander_task` |
| Node name | `vision_control_node` | `basic_navigator` (`BasicNavigator` default) |
| Purpose | Follows a green target in a video | Sends a 3-waypoint mission and handles aborts |
| Input | Video file, `/manual_override` | Waypoint parameters, `/pause_nav` |
| Subscribes | `/manual_override` (`std_msgs/Bool`) | `/pause_nav` (`std_msgs/Bool`) |
| Publishes | `/cmd_vel` (`geometry_msgs/Twist`) | No application topics of its own |
| Action client | None | `follow_waypoints` (`nav2_msgs/action/FollowWaypoints`), through `BasicNavigator` |
| Parameters (code defaults) | `video_path` = `sample_path.mp4`, `max_linear_vel` = 0.5, `max_angular_vel` = 0.8 | `waypoint_1` to `waypoint_3` = `[0.0, 0.0, 0.0]` as `[x, y, yaw]`; overridden by the launch file |
| Execution | Frame timer at 30 Hz, watchdog timer every 0.05 s | Loops until the task completes |
| Control logic | Deadband 0.08, `KP` 1.5, speed reduces with turn rate, per-frame change limited | Builds poses in the `map` frame and starts waypoint following |
| Safety behaviour | Zero command on override, video end, lost target or 0.4 s frame timeout | Logs a warning and cancels the task on `/pause_nav` = `true` |
| Output | `/cmd_vel` and an annotated OpenCV window | Logs the waypoints and the result (succeeded, canceled or failed) |

## Prerequisites

- A ROS 2 installation with `colcon` and `rosdep`
- `robot_localization`, `tf2_ros`, `rviz2`
- `nav2_msgs`, `nav2_simple_commander`
- OpenCV, NumPy and PyYAML for Python
- A graphical display (RViz and the OpenCV window)

## Build

Run from the workspace root (the folder containing `src/`):

```bash
source /opt/ros/$ROS_DISTRO/setup.bash   # or use your distro name in place of $ROS_DISTRO
rosdep update
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

`program_bringup/package.xml` also lists simulation and control packages (for example `gazebo_ros2_control`, `ros_gz_sim`) that these three launch files do not start. Some may be unavailable on your distro. With `-r`, `rosdep` continues past failures, so check its output for anything the modules actually need.

Run `source install/setup.bash` in **every new terminal**.

## Launching

Run one module at a time. A and C each start their own RViz and `map -> odom` transform, and B and C are not connected to each other.

### Module A: sensor fusion

```bash
ros2 launch program_bringup module_A.launch.xml
```

Starts:

- `mock_sensors`: publishes `/wheel/odom` and `/imu/data` at 20 Hz, plus the static transform `base_footprint -> base_link`
- Static transforms `base_link -> imu_link` and `map -> odom`
- `ekf_node` (publishes filtered odometry and `odom -> base_footprint`)
- RViz

| Launch argument | Default |
|---|---|
| `ekf_config` | `config/ekf_buggy.yaml` from the installed package |
| `rviz_config` | `config/default.rviz` from the installed package |

Despite its name, the active section of `ekf_buggy.yaml` is the revised configuration. The earlier version is kept commented out above it.

| Source | Fused states |
|---|---|
| `/wheel/odom` | x, y, vx, vy, yaw rate |
| `/imu/data` | yaw rate |

Check the output:

```bash
ros2 topic echo /odometry/filtered
ros2 run tf2_ros tf2_echo odom base_footprint
```

### Module B: vision control

#### Set the video path first

`module_B.launch.xml` contains this machine-specific default:

```xml
<arg name="video_path" default="/home/chirag/Greenswip_autonomy_sprint/src/sample_path.mp4"/>
```

Either override it at launch (no file edit needed):

```bash
ros2 launch program_bringup module_B.launch.xml video_path:=/absolute/path/to/your_video.mp4
```

Or change the `default` value in `src/program_bringup/launch/module_B.launch.xml`, rebuild if you did not use `--symlink-install`, and run:

```bash
ros2 launch program_bringup module_B.launch.xml
```

If the path is wrong, the node does not report an error. It only publishes zero velocity and no video window appears.

#### Behaviour

- Detects green pixels (HSV `[35, 60, 60]` to `[85, 255, 255]`) and steers toward their centroid
- Slows down as the turn rate increases, and rate-limits commands for smooth changes
- Stops if the target is not found, the video ends (it does not loop), or no frame arrives for more than 0.4 s
- Shows an OpenCV window with the current command

| Node parameter | Default |
|---|---|
| `max_linear_vel` | 0.5 m/s |
| `max_angular_vel` | 0.8 rad/s |

Monitor and override from another terminal:

```bash
ros2 topic echo /cmd_vel

# Stop the vehicle
ros2 topic pub --once /manual_override std_msgs/msg/Bool "{data: true}"

# Resume
ros2 topic pub --once /manual_override std_msgs/msg/Bool "{data: false}"
```

### Module C: waypoint navigation (mock)

```bash
ros2 launch program_bringup module_C.launch.xml
```

Starts RViz, the `map -> odom` static transform, `mock_nav2_server` and `nav2_commander_task`.

| Waypoint | x (m) | y (m) | yaw (rad) |
|---|---|---|---|
| 1 | -4.0 | 4.0 | 1.57 |
| 2 | 5.0 | 7.0 | -1.57 |
| 3 | -4.0 | -3.0 | 0.0 |

To change them, edit the `waypoint_N` parameters in `module_C.launch.xml`.

| Launch argument | Default |
|---|---|
| `params_file` | `config/nav2_params_snippet.yaml` from the installed package |
| `rviz_config` | `config/default.rviz` from the installed package |

| Topic | Content |
|---|---|
| `/nav2_visual_markers` | Waypoint markers |
| `/simulated_nav_pose` | Simulated robot position |
| `/local_costmap/published_footprint` | Robot footprint (0.8 m x 0.6 m) |

Abort the mission from another terminal:

```bash
ros2 topic pub --once /pause_nav std_msgs/msg/Bool "{data: true}"
```

The mission takes only about 7.5 s, so have this command ready before launching. Despite the topic name, it **cancels** the mission and there is no resume. Relaunch to start again.

#### Limitations of the mock server

- It does not run the Smac Hybrid-A* planner or Regulated Pure Pursuit controller. It reads the YAML and logs the plugin names and footprint.
- Motion is a simple interpolation toward each waypoint, with a fixed time per waypoint. There is no obstacle avoidance, kinematic constraint or arrival tolerance check.
- Waypoint yaw is shown on the markers' pose but is not simulated in the robot motion.
- The footprint moves with the simulated position but does not rotate.

#### Assumptions
- The footprint is centred on the base frame. If the base frame is the rear axle, shift the x values.
- The Smac plugin name uses the Humble/Jazzy form, nav2_smac_planner/SmacPlannerHybrid. Newer releases use ::.
- The mock server only moves a simulated pose toward each waypoint, ignores heading and stops about 1.7 % short of each target. That is how the provided mock works.
