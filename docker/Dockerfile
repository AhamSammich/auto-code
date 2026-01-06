# Base image for auto-code containerized execution
# Provides isolated environment with Python, Node.js, and common build tools

FROM python:3.12-slim-bookworm

# Build arguments for customization
ARG NODE_VERSION=20
ARG PNPM_VERSION=9

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    curl \
    build-essential \
    openssh-client \
    ca-certificates \
    ripgrep \
    && rm -rf /var/lib/apt/lists/*

# Install Node.js via NodeSource
RUN curl -fsSL https://deb.nodesource.com/setup_${NODE_VERSION}.x | bash - \
    && apt-get install -y nodejs \
    && rm -rf /var/lib/apt/lists/*

# Install pnpm globally
RUN npm install -g pnpm@${PNPM_VERSION}

# Install Bun
RUN curl -fsSL https://bun.sh/install | bash \
    && mv /root/.bun/bin/bun /usr/local/bin/ \
    && mv /root/.bun/bin/bunx /usr/local/bin/ \
    && rm -rf /root/.bun

# Create non-root user for security
RUN useradd -m -s /bin/bash autocode

# Create directories for mounts (as root, then chown)
RUN mkdir -p /home/autocode/worktree \
    /home/autocode/repo \
    /home/autocode/.ssh \
    /home/autocode/.config \
    && chown -R autocode:autocode /home/autocode

# Copy auto-code source (done before switching user for proper permissions)
COPY --chown=autocode:autocode . /home/autocode/auto-code-src

# Switch to non-root user
USER autocode
WORKDIR /home/autocode

# Set up Python virtual environment
ENV VIRTUAL_ENV=/home/autocode/.venv
RUN python -m venv $VIRTUAL_ENV
ENV PATH="$VIRTUAL_ENV/bin:$PATH"

# Install auto-code from source
RUN pip install --no-cache-dir /home/autocode/auto-code-src[rich]

# Set working directory to worktree mount point
WORKDIR /home/autocode/worktree

# Environment variables
ENV AUTO_CODE_SOURCE=/home/autocode/auto-code-src
ENV PYTHONUNBUFFERED=1

# Default entrypoint runs auto-code
ENTRYPOINT ["auto-code"]
CMD ["--help"]
