#!/usr/bin/env bash

if [ -z "$1" ];
then
    echo "Usage: docker-build-local.sh version"
    echo "Example: docker-build-local.sh 3.4.0"
    exit 1
fi

uv version $1

BUILD_IMAGE_VERSION=$(uv version | awk '{print $2}')
BUILD_IMAGE_NAME="mi50-metrics-exporter"

# Execute build process for both images.
DOCKER_BUILDKIT=1 docker build -t ${BUILD_IMAGE_NAME}:"$BUILD_IMAGE_VERSION" --build-arg BUILD_IMAGE_VERSION="$BUILD_IMAGE_VERSION" -f ./docker/Dockerfile .
docker image tag ${BUILD_IMAGE_NAME}:"$BUILD_IMAGE_VERSION" ${BUILD_IMAGE_NAME}:latest