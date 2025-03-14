import tkinter as tk
import numpy as np
import time
from labjack import ljm
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Set up LabJack T7 device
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

# Define calibration matrix for sensor 44297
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

# Tkinter setup
root = tk.Tk()
root.title("Force-Torque Sensor GUI")

# Matplotlib figure setup with horizontal bars
fig, axes = plt.subplots(6, 1, figsize=(8, 6), constrained_layout=True)

# Limits for each force/torque
limits = [25, 25, 35, 250, 250, 250]
labels = ["Fx (N)", "Fy (N)", "Fz (N)", "Tx (N-mm)", "Ty (N-mm)", "Tz (N-mm)"]

# Create horizontal bars and text labels
bars = []
text_labels = []
for i, ax in enumerate(axes):
    bars.append(ax.barh([labels[i]], [0], color='green', align='center')[0])
    ax.set_xlim(0, limits[i])  # Set x-axis to start from 0
    ax.set_xlabel(labels[i])
    text_labels.append(ax.text(0, 0, "0.0", va='center', ha='left', fontsize=10, fontweight='bold'))

# Attach canvas to Tkinter
canvas = FigureCanvasTkAgg(fig, master=root)
canvas.get_tk_widget().pack()

# Bias values (initialized to zero)
bias_values = np.zeros(6)

def set_bias():
    """Sets the bias based on the current sensor readings."""
    global bias_values
    voltages = ljm.eReadNames(handle, len(channels), channels)
    voltages = np.array(voltages).reshape((6, 1))
    bias_values = np.dot(calibration_matrix, voltages).flatten()
    print("Bias set to:", bias_values)

def unbias_values():
    """Resets the bias to zero (removes bias effect)."""
    global bias_values
    bias_values = np.zeros(6)
    print("Bias removed, values reset to original readings.")

# Function to update the graph
def update_graph():
    try:
        # Read voltages
        voltages = ljm.eReadNames(handle, len(channels), channels)
        voltages = np.array(voltages).reshape((6, 1))

        # Compute forces and torques
        forces_torques = np.dot(calibration_matrix, voltages).flatten() - bias_values
        
        # Update each bar and text label
        for i, bar in enumerate(bars):
            abs_value = abs(forces_torques[i])
            bar.set_width(abs_value)  # Update bar length
            bar.set_color('blue' if forces_torques[i] > 0 else 'green')  # Update color
            text_labels[i].set_x(abs_value)  # Move text to bar position
            text_labels[i].set_text(f"{forces_torques[i]:.4f}")  # Update displayed value
            text_labels[i].set_ha("left")  # Align text to the left

        # Redraw plot
        canvas.draw()

        # Repeat after 100ms
        root.after(100, update_graph)
    except KeyboardInterrupt:
        print("Stopped by user.")
        ljm.close(handle)
        root.quit()

# Bias button
bias_button = tk.Button(root, text="Set Bias", command=set_bias)
bias_button.pack()

# Unbias button
unbias_button = tk.Button(root, text="Unbias", command=unbias_values)
unbias_button.pack()

# Start updating graph
update_graph()

# Run Tkinter main loop
root.mainloop()

# Close LabJack device when GUI is closed
ljm.close(handle)
