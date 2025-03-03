from labjack import ljm
import numpy as np
import time

sensor_num = '44297'
if sensor_num == '44297':
    calibration_matrix = np.array([
        [-0.01852,  0.00308,  0.09314, -3.31759, -0.12893,  3.29239],
        [-0.17355,  4.01776,  0.04887, -1.93428,  0.09601, -1.89484],
        [ 3.76588, -0.07868,  3.76932, -0.06560,  3.81053, -0.07751],
        [-0.90533, 24.69259, 21.32183, -12.20765, -20.54142, -11.25907],
        [-24.54141,  0.43180, 11.58321, 20.15249, 12.91280, -20.36288],
        [-0.46556, 15.48853, -0.45853, 14.80759, -0.61616, 14.36472]
    ])
elif sensor_num == '44298':
    calibration_matrix = np.array([
        [ 0.02023,  0.09133, -0.06271, -3.37843,  0.10388,  3.45523],
        [-0.05780,  3.92989, -0.00098, -1.85396, -0.08598, -2.10499],
        [ 3.84106, -0.03460,  3.82438, -0.07386,  3.83271, -0.17920],
        [-0.92585, 24.07110, 20.98591, -11.99680, -22.19816, -11.63771],
        [-25.34569, -0.13776, 11.73755, 20.41884, 11.56503, -21.88444],
        [-0.08462, 15.04212, 0.25775, 14.23111, 0.22923, 15.15714]
    ])

# Open T7 device
handle = ljm.openS("T7", "ANY", "ANY") 

# Differential channels
ljm.eWriteName(handle, "AIN0_NEGATIVE_CH", 1)  # AIN0 - AIN1 (Fx)
ljm.eWriteName(handle, "AIN2_NEGATIVE_CH", 3)  # AIN2 - AIN3 (Fy)
ljm.eWriteName(handle, "AIN4_NEGATIVE_CH", 5)  # AIN4 - AIN5 (Fz)
ljm.eWriteName(handle, "AIN6_NEGATIVE_CH", 7)  # AIN6 - AIN7 (Tx)
ljm.eWriteName(handle, "AIN8_NEGATIVE_CH", 9)  # AIN8 - AIN9 (Ty)
ljm.eWriteName(handle, "AIN10_NEGATIVE_CH", 11) # AIN10 - AIN11 (Tz)

# Read channels
channels = ["AIN0", "AIN2", "AIN4", "AIN6", "AIN8", "AIN10"]

try:
    print("Reading force-torque sensor data (press Ctrl+C to stop)...")
    
    while True:
        # Read voltages
        voltages = ljm.eReadNames(handle, len(channels), channels)
        voltages = np.array(voltages).reshape((6, 1))

        # Calculate forces and torques
        forces_torques = np.dot(calibration_matrix, voltages)

        # Assign forces and torques
        Fx, Fy, Fz, Tx, Ty, Tz = forces_torques.flatten()

        # Output data
        print(f"Force (N): Fx={Fx:.2f}, Fy={Fy:.2f}, Fz={Fz:.2f}")
        print(f"Torque (N-mm): Tx={Tx:.2f}, Ty={Ty:.2f}, Tz={Tz:.2f}")
        print("-" * 50)

        time.sleep(0.1)

except KeyboardInterrupt:
    print("Data collection stopped by user.")

# Close labjack
ljm.close(handle)


import numpy as np



print("Calibration Matrix:\n", calibration_matrix)
