import argparse
import json
import logging
import time
from pathlib import Path
from typing import Tuple

import numpy as np
from ament_index_python.packages import PackageNotFoundError, get_package_share_directory
from labjack import ljm
from tqdm import trange


class LabjackATIReader(object):
    def __init__(self, sensor_num: int, scan_rate: int = 500) -> None:
        package_resource_dir = self._resolve_resource_dir()
        calibration_path = package_resource_dir / "ati_calibrations.json"
        with calibration_path.open("r", encoding="utf-8") as file:
            calibration_data = json.load(file)

        sensor_key = str(sensor_num)
        if sensor_key not in calibration_data:
            raise ValueError(
                f"No calibration found for sensor {sensor_key} in {calibration_path}"
            )
        self.calibration_matrix = np.array(calibration_data[sensor_key], dtype=float)

        self.bias_save_path = package_resource_dir / "ati_bias.npy"
        if not self._is_writable(self.bias_save_path.parent):
            # Fallback if install space is read-only.
            bias_dir = Path.home() / ".ros" / "labjack_ati"
            bias_dir.mkdir(parents=True, exist_ok=True)
            self.bias_save_path = bias_dir / "ati_bias.npy"

        if self.bias_save_path.exists():
            loaded_bias = np.load(self.bias_save_path).astype(float)
            self.bias = loaded_bias if loaded_bias.shape == (6,) else np.zeros(6, dtype=float)
        else:
            self.bias = np.zeros(6, dtype=float)

        self.handle = ljm.openS("T7", "ANY", "ANY")

        ljm.eWriteName(self.handle, "AIN0_NEGATIVE_CH", 1)
        ljm.eWriteName(self.handle, "AIN2_NEGATIVE_CH", 3)
        ljm.eWriteName(self.handle, "AIN4_NEGATIVE_CH", 5)
        ljm.eWriteName(self.handle, "AIN6_NEGATIVE_CH", 7)
        ljm.eWriteName(self.handle, "AIN8_NEGATIVE_CH", 9)
        ljm.eWriteName(self.handle, "AIN10_NEGATIVE_CH", 11)

        self.channels = ["AIN0", "AIN2", "AIN4", "AIN6", "AIN8", "AIN10"]
        self.num_channels = len(self.channels)
        self.channel_address = ljm.namesToAddresses(self.num_channels, self.channels)[0]

        self.scan_rate = scan_rate
        self.scans_per_read = 1
        try:
            ljm.eStreamStop(self.handle)
        except ljm.LJMError as e:
            if e.errorCode != 2620:
                raise

        actual_rate = ljm.eStreamStart(
            self.handle,
            self.scans_per_read,
            self.num_channels,
            self.channel_address,
            self.scan_rate,
        )
        logging.info("Stream started at %.2f Hz", actual_rate)

    @staticmethod
    def _resolve_resource_dir() -> Path:
        try:
            share_dir = Path(get_package_share_directory("labjack_ati"))
            resource_dir = share_dir / "resource"
            if resource_dir.exists():
                return resource_dir
        except PackageNotFoundError:
            pass

        # Fallback for running from source tree without installation.
        source_resource_dir = Path(__file__).resolve().parents[1] / "resource"
        if source_resource_dir.exists():
            return source_resource_dir
        raise FileNotFoundError("Could not locate labjack_ati resource directory")

    @staticmethod
    def _is_writable(path: Path) -> bool:
        try:
            path.mkdir(parents=True, exist_ok=True)
            test_file = path / ".write_test"
            test_file.write_text("ok", encoding="utf-8")
            test_file.unlink()
            return True
        except OSError:
            return False

    def close(self) -> None:
        try:
            ljm.eStreamStop(self.handle)
        except ljm.LJMError:
            pass
        finally:
            ljm.close(self.handle)

    def bias_ft(self) -> Tuple[np.ndarray, np.ndarray]:
        force, torque = self.get_ft()
        force -= self.bias[:3]
        torque -= self.bias[3:]
        return force, torque

    def get_ft(self) -> Tuple[np.ndarray, np.ndarray]:
        data = ljm.eStreamRead(self.handle)
        voltages = np.array(data[0]).reshape((self.num_channels, self.scans_per_read))

        forces_torques = np.dot(self.calibration_matrix, voltages)
        force, torque = np.split(forces_torques.flatten(), 2)

        if np.any(np.abs(force) >= 24):
            logging.warning("Force approaching limit")
        elif np.any(np.abs(torque) >= 240):
            logging.warning("Torque approaching limit")

        return force, torque

    def bias_calibration(self, bias_time: int = 30, bias_freq: int = 500) -> np.ndarray:
        total_frame = int(bias_time * bias_freq)
        logging.info(
            "Bias Calibration Start | Bias Time: %ss | Bias Frequency: %sHz",
            bias_time,
            bias_freq,
        )
        bias_samples = np.empty((total_frame, 6), dtype=float)
        for i in trange(total_frame):
            force, torque = self.get_ft()
            bias_samples[i] = np.concatenate((force, torque))
            time.sleep(1 / bias_freq)
        logging.info("Bias Calibration End")

        self.bias = np.mean(bias_samples, axis=0)
        logging.info("Calculated Bias: %s", self.bias)
        np.save(self.bias_save_path, self.bias)
        return self.bias


def main() -> None:
    parser = argparse.ArgumentParser(description="ATI force sensor reader")
    parser.add_argument(
        "-s",
        "--sensor-num",
        type=int,
        default=44297,
        help="ATI sensor number (for example: 44297)",
    )
    parser.add_argument(
        "-f",
        "--frequency",
        type=int,
        default=500,
        help="Data streaming frequency in Hz",
    )
    parser.add_argument(
        "-b",
        "--bias",
        action="store_true",
        help="Run bias calibration mode; otherwise run continuous force read",
    )
    parser.add_argument(
        "--bias-time",
        type=int,
        default=30,
        help="Bias calibration duration in seconds",
    )
    parser.add_argument(
        "--bias-freq",
        type=int,
        default=500,
        help="Bias calibration sampling frequency in Hz",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    ati_reader = LabjackATIReader(args.sensor_num, args.frequency)
    try:
        if args.bias:
            ati_reader.bias_calibration(args.bias_time, args.bias_freq)
            logging.info("Bias written successfully: %s", ati_reader.bias_save_path)
        else:
            while True:
                start = time.time()
                ati_reader.bias_ft()
                elapsed = time.time() - start
                logging.debug("FPS: %.2f", 1 / elapsed)
    finally:
        ati_reader.close()


if __name__ == "__main__":
    main()
