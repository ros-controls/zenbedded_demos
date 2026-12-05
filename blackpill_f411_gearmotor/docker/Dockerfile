FROM ghcr.io/ros-controls/zenbedded/zenbedded-dev:latest

RUN apt-get update \
    && apt-get install -y --no-install-recommends ros-lyrical-xacro \
    && rm -rf /var/lib/apt/lists/*
