FROM debian:bookworm-slim
ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential cmake ca-certificates git \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
COPY source.tar.gz /tmp/source.tar.gz
RUN tar -xzf /tmp/source.tar.gz -C /workspace --strip-components=1 \
    && rm /tmp/source.tar.gz \
    && cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DJSONCPP_WITH_TESTS=ON \
    && cmake --build build --parallel 2
ENV WORKSPACE_ROOT=/workspace
CMD ["/bin/bash"]
