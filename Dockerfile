ARG ROS_BASE=ros:humble-ros-base-jammy
FROM ${ROS_BASE}

RUN curl -fsSL --retry 3 https://github.com/cyberbotics/webots/releases/download/R2025a/webots_2025a_amd64.deb -o /tmp/webots.deb \
    && apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
       /tmp/webots.deb xvfb libgl1-mesa-dri libglx-mesa0 fonts-dejavu-core \
       python3-opencv python3-scipy python3-pip \
    && rm -f /tmp/webots.deb && rm -rf /var/lib/apt/lists/*
RUN python3 -m pip install --no-cache-dir --no-deps filterpy==1.4.5

WORKDIR /project
COPY scripts/setup /tmp/setup
RUN bash /tmp/setup
COPY src/ros/recovery_interfaces src/ros/recovery_interfaces
RUN . /opt/ros/humble/setup.sh && colcon build --base-paths src/ros --cmake-args -DBUILD_TESTING=OFF
COPY src/follow src/follow
COPY models models
COPY sim sim
COPY scripts/container scripts/container
ENV WEBOTS_HOME=/usr/local/webots PYTHONPATH=/project/src \
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 LP_NUM_THREADS=2 \
    LIBGL_ALWAYS_SOFTWARE=1 ALSOFT_DRIVERS=null ROS_LOCALHOST_ONLY=1
ENTRYPOINT ["/project/scripts/container"]
CMD ["right", "M2"]
