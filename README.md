# labjack_ati (ROS 2 Python Package)

ROS 2 package for reading ATI Nano17 force/torque data through a LabJack T7 and publishing it as `geometry_msgs/WrenchStamped`.

## Included Nodes

- `ati_publisher`: streams biased force/torque and publishes to ROS 2.
- `ati_reader`: standalone reader utility with optional bias calibration.

## Dependencies

- ROS 2 (`rclpy`, `geometry_msgs`)
- `numpy`
- `tqdm`
- LabJack LJM Python bindings (`labjack-ljm`)

Install LabJack LJM by following the vendor docs:
https://support.labjack.com/docs/python-for-ljm-windows-mac-linux

## Build (inside your ROS 2 workspace)

From your ROS 2 workspace root (the folder containing `src`):

```bash
colcon build --packages-select labjack_ati
source install/setup.bash
```

## Run

Run the publisher directly:

```bash
ros2 run labjack_ati ati_publisher --num 44298 --rate 500 --topic ati_data
```

Or use launch:

```bash
ros2 launch labjack_ati ati_publisher.launch.py sensor_num:=44298 scan_rate:=500 topic:=ati_data
```

Run bias calibration utility:

```bash
ros2 run labjack_ati ati_reader --sensor-num 44298 --bias --bias-time 10 --bias-freq 500
```

## Notes

- Calibration matrices for sensors `44297` and `44298` are installed to `share/labjack_ati/resource/ati_calibrations.json`.
- Bias is read/written at `share/labjack_ati/resource/ati_bias.npy` when writable, with fallback to `~/.ros/labjack_ati/ati_bias.npy`.
