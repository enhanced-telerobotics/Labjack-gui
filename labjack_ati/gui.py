import tkinter as tk
import numpy as np
import threading
from labjack import ljm
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from .labjack_ati_reader import LabjackATIReader


def main() -> None:
    sensor_num = 44298
    reader = LabjackATIReader(sensor_num, 100)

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

    resize_after_id = None
    stop_event = threading.Event()
    reader_lock = threading.Lock()
    values_lock = threading.Lock()
    latest_values = np.zeros(6, dtype=float)
    latest_error = None
    close_started = False

    def reader_loop() -> None:
        nonlocal latest_values, latest_error
        while not stop_event.is_set():
            try:
                with reader_lock:
                    force, torque = reader.bias_ft()
                latest = np.concatenate((force, torque))
                with values_lock:
                    latest_values = latest
                    latest_error = None
            except ljm.LJMError as exc:
                with values_lock:
                    latest_error = exc

    def set_bias() -> None:
        def run_bias() -> None:
            try:
                with reader_lock:
                    bias = reader.bias_calibration(10, 100)
                print("Bias set to:", bias)
            finally:
                root.after(0, lambda: bias_button.config(state=tk.NORMAL))

        bias_button.config(state=tk.DISABLED)
        threading.Thread(target=run_bias, daemon=True).start()

    def unbias_values() -> None:
        with reader_lock:
            reader.bias = np.zeros(6, dtype=float)
        print("Bias removed, values reset to original readings.")

    def on_close() -> None:
        nonlocal close_started
        if close_started:
            return
        close_started = True
        stop_event.set()
        if reader_thread.is_alive():
            reader_thread.join(timeout=1.0)
        try:
            with reader_lock:
                ljm.eStreamStop(reader.handle)
        except ljm.LJMError:
            pass
        finally:
            with reader_lock:
                ljm.close(reader.handle)
            root.quit()
            root.destroy()

    def update_graph() -> None:
        try:
            with values_lock:
                forces_torques = latest_values.copy()
                current_error = latest_error

            if current_error is not None:
                print(f"Reader error: {current_error}")
                root.after(50, update_graph)
                return

            for i, bar in enumerate(bars):
                abs_value = abs(forces_torques[i])
                bar.set_width(abs_value)
                bar.set_color('blue' if forces_torques[i] > 0 else 'green')
                text_labels[i].set_x(abs_value)
                text_labels[i].set_text(f"{forces_torques[i]:.4f}")
                text_labels[i].set_ha("left")

            canvas.draw_idle()
            root.after(16, update_graph)
        except (KeyboardInterrupt, tk.TclError):
            on_close()

    def apply_figure_size() -> None:
        width = max(canvas_widget.winfo_width(), 320)
        height = max(canvas_widget.winfo_height(), 240)
        dpi = fig.dpi if fig.dpi > 0 else 100
        fig.set_size_inches(width / dpi, height / dpi, forward=True)
        canvas.draw_idle()

    def on_window_resize(event: tk.Event) -> None:
        nonlocal resize_after_id
        if event.widget is not root:
            return
        if resize_after_id is not None:
            root.after_cancel(resize_after_id)
        resize_after_id = root.after(80, apply_figure_size)

    bias_button = tk.Button(controls_frame, text="Set Bias",
                            command=set_bias, font=BUTTON_FONT)
    bias_button.grid(row=0, column=0, padx=(0, 8))

    unbias_button = tk.Button(controls_frame, text="Unbias",
                              command=unbias_values, font=BUTTON_FONT)
    unbias_button.grid(row=0, column=1)

    reader_thread = threading.Thread(target=reader_loop, daemon=True)
    reader_thread.start()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.bind("<Configure>", on_window_resize)
    root.after(100, apply_figure_size)
    update_graph()
    root.mainloop()


if __name__ == "__main__":
    main()
