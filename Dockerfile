FROM ros:jazzy-ros-base
WORKDIR /lab
COPY . /lab/src/clearance_demo/
RUN . /opt/ros/jazzy/setup.sh && colcon build --packages-select clearance_demo
ENTRYPOINT ["/lab/src/clearance_demo/tools/run.sh"]
CMD ["brake"]
