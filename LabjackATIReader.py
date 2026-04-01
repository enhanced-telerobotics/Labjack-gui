from labjack import ljm
import numpy as np
import time
import json
from pathlib import Path
import logging
import argparse
from tqdm import trange


class LabjackATIReader(object):
    def __init__(self, 
                 sensor_num: int,
                 scan_rate: int = 500) -> None:
        root_dir = Path(__file__).parent
        calibration_path = root_dir / 'ati_calibrations.json'
        with open(calibration_path, 'r', encoding='utf-8') as file:
            calibration_data = json.load(file)

        # Retrieve calibration matrix for the specified sensor number
        sensor_key = str(sensor_num)
        if sensor_key not in calibration_data:
            raise ValueError(
                f"No calibration found for sensor {sensor_key} in {calibration_path}")
        self.calibration_matrix = np.array(
            calibration_data[sensor_key], dtype=float)

        # Initialize bias
        self.bias_save_path = root_dir / 'ati_bias.npy'
        if self.bias_save_path.exists():
            self.bias = np.load(self.bias_save_path).astype(float)
        else:
            self.bias = np.zeros(3, dtype=float)

        # Open T7 device
        self.handle = ljm.openS("T7", "ANY", "ANY")

        # Differential channels
        ljm.eWriteName(self.handle, "AIN0_NEGATIVE_CH",
                       1)   # AIN0 - AIN1 (Fx)
        ljm.eWriteName(self.handle, "AIN2_NEGATIVE_CH",
                       3)   # AIN2 - AIN3 (Fy)
        ljm.eWriteName(self.handle, "AIN4_NEGATIVE_CH",
                       5)   # AIN4 - AIN5 (Fz)
        ljm.eWriteName(self.handle, "AIN6_NEGATIVE_CH",
                       7)   # AIN6 - AIN7 (Tx)
        ljm.eWriteName(self.handle, "AIN8_NEGATIVE_CH",
                       9)   # AIN8 - AIN9 (Ty)
        ljm.eWriteName(self.handle, "AIN10_NEGATIVE_CH",
                       11)  # AIN10 - AIN11 (Tz)

        # Read channels
        self.channels = ["AIN0", "AIN2", "AIN4", "AIN6", "AIN8", "AIN10"]
        self.num_channels = len(self.channels)
        self.channel_address = ljm.namesToAddresses(
            self.num_channels, self.channels)[0]

        self.scan_rate = scan_rate
        self.scans_per_read = 1
        try:
            ljm.eStreamStop(self.handle)
        except ljm.LJMError as e:
            if e.errorCode != 2620:
                raise

        actual_rate = ljm.eStreamStart(
            self.handle, self.scans_per_read, self.num_channels, self.channel_address, self.scan_rate)
        logging.info("Stream started at %.2f Hz", actual_rate)

    def bias_ft(self) -> np.ndarray:
        force, torque = self.get_ft()
        force -= self.bias[:3]
        torque -= self.bias[3:]
        return force, torque

    def get_ft(self) -> np.ndarray:
        data = ljm.eStreamRead(self.handle)
        voltages = np.array(data[0]).reshape(
            (self.num_channels, self.scans_per_read))

        # Calculate forces and torques
        forces_torques = np.dot(self.calibration_matrix, voltages)

        # Assign forces and torques
        force, torque = np.split(forces_torques.flatten(), 2)

        if np.any(np.abs(force) >= 24):
            logging.warning("Force approaching limit")
        elif np.any(np.abs(torque) >= 240):
            logging.warning("Torque approaching limit")

        return force, torque

    def bias_calibration(self, bias_time: int = 30, bias_freq: int = 500) -> np.ndarray:
        total_frame = int(bias_time * bias_freq)
        logging.info(
            'Bias Calibration Start | Bias Time: %ss | Bias Frequency: %sHz',
            bias_time,
            bias_freq,
        )
        bias_samples = np.empty((total_frame, 6), dtype=float)
        for i in trange(total_frame):
            force, toque = self.get_ft()
            bias_samples[i] = np.concatenate((force, toque))
            time.sleep(1 / bias_freq)
        logging.info('Bias Calibration End')

        # Calculate bias as the mean of the collected samples
        self.bias = np.mean(bias_samples, axis=0)
        logging.info('Calculated Bias: %s', self.bias)
        np.save(self.bias_save_path, self.bias)
        return self.bias


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ATI force sensor reader")
    parser.add_argument(
        "-s", "--sensor-num",
        type=int,
        default=44297,
        help="ATI sensor number (for example: 44297)",
    )
    parser.add_argument(
        "-f", "--frequency",
        type=int,
        default=500,
        help="Data streaming frequency in Hz",
    )
    parser.add_argument(
        "-b", "--bias",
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
        format='%(asctime)s | %(levelname)s | %(name)s | %(message)s',
    )

    ati_reader = LabjackATIReader(args.sensor_num, args.frequency)
    if args.bias:
        ati_reader.bias_calibration(args.bias_time, args.bias_freq)
        logging.info('Bias written successfully: %s',
                     ati_reader.bias_save_path)
        ljm.eStreamStop(ati_reader.handle)
    else:
        while True:
            start = time.time()
            ati_reader.bias_ft()
            elapsed = time.time() - start
            logging.debug('FPS: %.2f', 1 / elapsed)
