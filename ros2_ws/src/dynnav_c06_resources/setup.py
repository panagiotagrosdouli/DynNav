from glob import glob

from setuptools import setup

package_name = "dynnav_c06_resources"
setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Panagiota Grosdouli",
    maintainer_email="75089541+panagiotagrosdouli@users.noreply.github.com",
    description="C06 passive resource telemetry",
    license="Apache-2.0",
    entry_points={"console_scripts": ["resources = dynnav_c06_resources.resources_node:main"]},
)
