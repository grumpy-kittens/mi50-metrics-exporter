#!/bin/sh

# Set a default value for $ARG environment variable if it was empty.
if [ -z "${ARGS+x}" ]; then
    ARGS=""
fi

exporter
