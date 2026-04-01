from glob import glob

from setuptools import find_packages, setup

package_name = "labjack_ati"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{package_name}"]),
        (f"share/{package_name}", ["package.xml"]),
        (f"share/{package_name}/resource", ["resource/ati_calibrations.json"]),
        (f"share/{package_name}/launch", glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="ATI Data Maintainer",
    maintainer_email="you@example.com",
    description="ROS 2 publisher package for ATI Nano17 force/torque data via LabJack.",
    license="MIT",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "publisher = labjack_ati.ati_publisher:main",
            "gui = labjack_ati.gui:main",
        ],
    },
)
