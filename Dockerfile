FROM ros:humble-ros-base-jammy

RUN curl -fL --retry 3 https://github.com/cyberbotics/webots/releases/download/R2025a/webots_2025a_amd64.deb -o /tmp/webots.deb \
    && apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        /tmp/webots.deb xvfb libgl1-mesa-dri fonts-dejavu-core \
        python3-opencv python3-scipy python3-pip \
    && rm -f /tmp/webots.deb \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.11.6 /uv /usr/local/bin/uv
