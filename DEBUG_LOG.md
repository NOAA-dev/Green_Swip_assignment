# Debug and Prompt Log

## 1. AI tools and usage

The only AI tool I used was **Claude**. I wrote the code myself, so I used no code-generation prompts.

| Stage | What I used Claude for |
|---|---|
| Understanding the task | A brief analysis and summary of the provided resource files, to clarify the problem statement |
| Code review | Checking consistency, syntax errors and compliance with the assignment PDF for the Module A, B and C launch files, `nav2_commander_task.py` and the vision control starter |
| Documentation | Drafting `README.md` and this log |
| Final check | Reviewing the repository structure, cleanliness and reproducibility on other devices |

### Prompts

Initial prompts (analysis and code review):

1. TODO: paste from chat history

Later prompts (documentation and final check):

1. "crreat a detailed readme for the repo" (with structure, launch steps and video path note)
2. "see if my workspace is easily reproducable on other devices"
3. "is this repo complient with whatever they have asked"

## 2. AI mistakes and limitations

| Issue | How I handled it |
|---|---|
| Claude kept adding material I had not asked for, which pulled attention from the main task. | I went through its suggestions and separated what the task needed from extras. |
| Claude repeatedly flagged my Module B controller as needing an Ackermann turning limit. The Module B requirements do not mention Ackermann; the 1.2 m radius is detailed under Module C. The brief's Project Overview does list Ackermann as the vehicle kinematics. | I kept a differential-drive assumption for Module B, noted in the code comments with an alternative Ackermann speed formula. This does not enforce the 1.2 m turning radius. |
| Claude's README said waypoint yaw is shown on the markers. The markers are spheres, so yaw is not visible. | Found in a recheck I asked for. TODO: confirm removed from README. |
| Claude's first compliance review missed that `prev_v` and `prev_w` are not reset when the target is lost, so smoothing can be bypassed on reacquisition. | Found in the same recheck. TODO: fixed or left as a known limitation. |

## 3. Runtime diagnosis (Module A)

### Measurements

| | Before fix | After fix |
|---|---|---|
| `ros2 topic hz /odometry/filtered` | TODO | TODO |
| Terminal message | Repeated RViz `[INFO]` message (below) | Not present in the captured output |
| Launch file | `ekf_mock.launch.xml` | `module_A.launch.xml` |
| Captured | 5 Dec 2026, 08:06 | 6 Dec 2026, 00:12 |

Message before the fix (one instance, repeated roughly every 2.5 s):

```
[rviz2-3] [INFO] [1796438161.513131961] [rviz]: Message Filter dropping message: frame 'imu_link' at time 1796438160.982 for reason 'discarding message because the queue is full'
```

The earlier launch started no static transform publishers. The later one publishes `base_link -> imu_link` and `map -> odom`. My interpretation is that RViz could not transform `imu_link` messages without the first of these.

![Before fix](docs/module_a_before.png)

![After fix](docs/module_a_after.png)

### Changes

| Item | Before | After | Symptom observed and how verified |
|---|---|---|---|
| EKF `frequency` | 30.0 | 25.0 | TODO |
| EKF `sensor_timeout` | 0.01 | 0.1 | Timeout errors. TODO: exact text and verification |
| `/wheel/odom` absolute yaw | fused | not fused (yaw rate only) | Intended to stop yaw jumps. TODO: verification |
| `/imu/data` x acceleration | fused | not fused | TODO |
| `base_link -> imu_link` | missing | static transform in launch file | TODO |
| `map -> odom` | TODO | static transform in launch file | TODO |

## 4. Other modules

| Module | Test | Expected | Observed |
|---|---|---|---|
| B | Publish `/manual_override` True | Immediate zero `/cmd_vel` | TODO |
| B | Let the video end | Zero `/cmd_vel` within 0.5 s | TODO |
| C | Publish `/pause_nav` True mid-mission | Warning logged, goal canceled | TODO |

`mock_nav2_server.py` was changed to use a `ReentrantCallbackGroup` and `MultiThreadedExecutor`. The earlier version is commented out in the file.

- Symptom that led to this change: TODO
- How the fix was verified: TODO

## 5. How I isolated errors

TODO: the order I checked things in, the commands I used, and what each one told me.
