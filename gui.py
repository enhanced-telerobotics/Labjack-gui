import tkinter as tk
import numpy as np
from labjack import ljm
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from LabjackATIReader import LabjackATIReader


sensor_num = 44298
reader = LabjackATIReader(sensor_num)

AXIS_LABEL_FONT_SIZE = 14
TICK_FONT_SIZE = 14
VALUE_FONT_SIZE = 14
BUTTON_FONT = ("TkDefaultFont", 12, "bold")

# Defensive guard for legacy bias files with incorrect shape.
if reader.bias.shape != (6,):
    reader.bias = np.zeros(6, dtype=float)
    np.save(reader.bias_save_path, reader.bias)

root = tk.Tk()
root.title(f"Force-Torque Sensor GUI (Sensor {sensor_num})")
root.minsize(700, 500)
root.rowconfigure(1, weight=1)
root.columnconfigure(0, weight=1)

fig, axes = plt.subplots(6, 1, figsize=(8, 6), constrained_layout=True)

limits = [25, 25, 35, 250, 250, 250]
labels = ["Fx (N)", "Fy (N)", "Fz (N)", "Tx (N-mm)", "Ty (N-mm)", "Tz (N-mm)"]

bars = []
text_labels = []
for i, ax in enumerate(axes):
    bars.append(ax.barh([labels[i]], [0], color='green', align='center')[0])
    ax.set_xlim(0, limits[i])
    ax.set_xlabel(labels[i], fontsize=AXIS_LABEL_FONT_SIZE)
    ax.tick_params(axis='both', labelsize=TICK_FONT_SIZE)
    text_labels.append(
        ax.text(0, 0, "0.0", va='center', ha='left',
                fontsize=VALUE_FONT_SIZE, fontweight='bold')
    )

controls_frame = tk.Frame(root)
controls_frame.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
controls_frame.columnconfigure(2, weight=1)

canvas = FigureCanvasTkAgg(fig, master=root)
canvas_widget = canvas.get_tk_widget()
canvas_widget.grid(row=1, column=0, sticky="nsew", padx=8, pady=(4, 8))

_resize_after_id = None


def set_bias() -> None:
    bias = reader.bias_calibration()
    print("Bias set to:", bias)


def unbias_values() -> None:
    reader.bias = np.zeros(6, dtype=float)
    print("Bias removed, values reset to original readings.")


def update_graph() -> None:
    try:
        force, torque = reader.bias_ft()
        forces_torques = np.concatenate((force, torque))

        for i, bar in enumerate(bars):
            abs_value = abs(forces_torques[i])
            bar.set_width(abs_value)
            bar.set_color('blue' if forces_torques[i] > 0 else 'green')
            text_labels[i].set_x(abs_value)
            text_labels[i].set_text(f"{forces_torques[i]:.4f}")
            text_labels[i].set_ha("left")

        canvas.draw()
        root.after(1, update_graph)
    except (KeyboardInterrupt, tk.TclError):
        on_close()


def on_close() -> None:
    try:
        ljm.eStreamStop(reader.handle)
    except ljm.LJMError:
        pass
    finally:
        ljm.close(reader.handle)
        root.quit()
        root.destroy()


def _apply_figure_size() -> None:
    width = max(canvas_widget.winfo_width(), 320)
    height = max(canvas_widget.winfo_height(), 240)
    dpi = fig.dpi if fig.dpi > 0 else 100
    fig.set_size_inches(width / dpi, height / dpi, forward=True)
    canvas.draw_idle()


def on_window_resize(event: tk.Event) -> None:
    global _resize_after_id
    if event.widget is not root:
        return
    if _resize_after_id is not None:
        root.after_cancel(_resize_after_id)
    _resize_after_id = root.after(80, _apply_figure_size)


bias_button = tk.Button(controls_frame, text="Set Bias",
                        command=set_bias, font=BUTTON_FONT)
bias_button.grid(row=0, column=0, padx=(0, 8))

unbias_button = tk.Button(controls_frame, text="Unbias",
                          command=unbias_values, font=BUTTON_FONT)
unbias_button.grid(row=0, column=1)

root.protocol("WM_DELETE_WINDOW", on_close)
root.bind("<Configure>", on_window_resize)
root.after(100, _apply_figure_size)
update_graph()
root.mainloop()
