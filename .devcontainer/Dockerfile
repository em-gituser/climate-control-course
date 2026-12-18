# Course toolchain: Zephyr, the Arm compiler and Renode, all at pinned versions.
FROM ubuntu:24.04

ARG ZEPHYR_SDK_VERSION=1.0.1
ARG RENODE_VERSION=1.17.1

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ca-certificates git wget xz-utils file \
      make cmake ninja-build ccache device-tree-compiler \
      gcc g++ libgtest-dev clang-format libicu74 \
      python3 python3-venv python3-dev \
 && rm -rf /var/lib/apt/lists/*

# Zephyr SDK: the minimal bundle plus the Arm toolchain only
RUN cd /tmp \
 && wget -q https://github.com/zephyrproject-rtos/sdk-ng/releases/download/v${ZEPHYR_SDK_VERSION}/zephyr-sdk-${ZEPHYR_SDK_VERSION}_linux-x86_64_minimal.tar.xz \
 && tar -xf zephyr-sdk-${ZEPHYR_SDK_VERSION}_linux-x86_64_minimal.tar.xz -C /opt \
 && /opt/zephyr-sdk-${ZEPHYR_SDK_VERSION}/setup.sh -t arm-zephyr-eabi \
 && rm -f /tmp/zephyr-sdk-*

RUN mkdir -p /opt/renode \
 && wget -qO /tmp/renode.tar.gz https://github.com/renode/renode/releases/download/v${RENODE_VERSION}/renode-${RENODE_VERSION}.linux-portable.tar.gz \
 && tar -xzf /tmp/renode.tar.gz -C /opt/renode --strip-components=1 \
 && rm /tmp/renode.tar.gz

# Zephyr sources and Python packages
COPY west.yml /opt/zephyrproject/manifest/west.yml
RUN python3 -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir west==1.5.0 \
 && cd /opt/zephyrproject \
 && chmod 644 manifest/west.yml \
 && /opt/venv/bin/west init -l manifest \
 && /opt/venv/bin/west update --narrow --fetch-opt=--depth=1 \
 && /opt/venv/bin/west config zephyr.base zephyr \
 && /opt/venv/bin/pip install --no-cache-dir \
      -r zephyr/scripts/requirements-base.txt \
      -r /opt/renode/tests/requirements.txt \
 # Keep only the STM32F4 parts of the ST HAL to save space
 && find modules/hal/stm32/stm32cube -mindepth 1 -maxdepth 1 -type d \
      ! -name stm32f4xx ! -name common_ll -exec rm -rf {} +

ENV ZEPHYR_BASE=/opt/zephyrproject/zephyr \
    ZEPHYR_SDK_INSTALL_DIR=/opt/zephyr-sdk-${ZEPHYR_SDK_VERSION} \
    ZEPHYR_TOOLCHAIN_VARIANT=zephyr \
    PATH=/opt/venv/bin:/opt/renode:${PATH}

# The sources above belong to root but are used by other users.
# Zephyr and ccache need a cache folder that any user can write to.
ENV XDG_CACHE_HOME=/opt/cache
RUN git config --system --add safe.directory '*' \
 && mkdir -m 1777 /opt/cache \
 && { userdel --remove ubuntu 2>/dev/null || true; } \
 && useradd --create-home --uid 1000 --shell /bin/bash dev
USER dev
