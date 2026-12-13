#!/bin/bash
#
# Run another pair's agent on your own dialogues, on PACE-ICE (login node: it submits one Slurm job).
#
#   python3 prepare_recordings.py --dialogues <folder with your 10 dialogues> --output peer_input
#   bash run_peer_test.sh <agent code> [peer_input]          # for example: bash run_peer_test.sh T07
#
# The agent was already built by the TAs and sits in $PEER_ROOT/<agent code>/. You do not build anything and you
# do not need the other pair's repository. When the job has ended, run the `summarize_peer_run.py` command this
# script printed. Your own scratch folder is $PEER_WORK (default: $HOME/scratch/peer_test); keep it off your home
# quota if you have a bigger one.

set -euo pipefail

AGENT="${1:?Usage: bash run_peer_test.sh <agent code> [peer_input]}"
INPUT="${2:-peer_input}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# The TAs fill PEER_ROOT in `peer_config.sh` before this kit is released.
source "${HERE}/peer_config.sh"
PEER_ROOT="${PEER_ROOT:-}"
PEER_WORK="${PEER_WORK:-${HOME}/scratch/peer_test}"

if [ -z "${PEER_ROOT}" ] || [ "${PEER_ROOT}" = "SET_BY_TAS" ]; then
    echo "PEER_ROOT is not set. Ask a TA, or export PEER_ROOT=<the folder with the agents>."
    exit 1
fi

AGENT_DIRECTORY="${PEER_ROOT}/${AGENT}"

if [ ! -f "${AGENT_DIRECTORY}/agent.env" ] || [ ! -f "${AGENT_DIRECTORY}/agent.sif" ]; then
    echo "No agent ${AGENT} in ${PEER_ROOT}. Check the code in the pairing list."
    exit 1
fi

if [ ! -f "${INPUT}/index.json" ]; then
    echo "${INPUT} is not a prepared folder: run prepare_recordings.py first."
    exit 1
fi

# Your own shell must not decide where the models are: agent.env names the shared cache.
unset HF_HOME HF_HUB_CACHE TRANSFORMERS_CACHE HF_HUB_OFFLINE

# The model, the layout of the recordings and any setting the TAs had to add for this agent.
set -a
source "${AGENT_DIRECTORY}/agent.env"
set +a

LAYOUT="${PEER_LAYOUT:-flat}"
STAMP="$(date +%Y%m%d-%H%M%S)"
RUN_ROOT="${PEER_WORK}/${AGENT}/run-${STAMP}"
mkdir -p "${RUN_ROOT}"

# A fresh copy of the agent's code each time, so that no run reads or appends to an earlier trace.
cp -R "${AGENT_DIRECTORY}/repo/." "${RUN_ROOT}/"
cp -R "${INPUT}/${LAYOUT}" "${RUN_ROOT}/peer_recordings"
mkdir -p "${RUN_ROOT}/peer_input"
cp "${INPUT}/index.json" "${RUN_ROOT}/peer_input/index.json"

SCRIPT="peer_run.sbatch"
tr -d '\r' < "${AGENT_DIRECTORY}/run.sbatch" > "${RUN_ROOT}/${SCRIPT}"
LOGS="${RUN_ROOT}/logs"
mkdir -p "${LOGS}"

if job=$(
    cd "${RUN_ROOT}" &&
    env SCRATCH_DIR="${PEER_WORK}" IMAGE="${AGENT_DIRECTORY}/agent.sif" LLM_MODEL="${LLM_MODEL}" \
        RECORDINGS_DIR=peer_recordings OUTPUT_DIR=run_output/peer \
        APPTAINER_NO_MOUNT=home PYTHONNOUSERSITE=1 \
        APPTAINERENV_SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \
        sbatch --parsable --export=ALL --job-name="peer-${AGENT}" \
        --gres=gpu:H100:1 --cpus-per-task=8 --mem=64G --time=00:45:00 \
        ${EXTRA_SBATCH_ARGUMENTS:-} \
        --output="${LOGS}/job-%j.out" --error="${LOGS}/job-%j.err" "${SCRIPT}" < /dev/null
); then
    echo "Submitted job ${job} for agent ${AGENT}. Check it with:  squeue -u \$USER"
    echo "When it has ended (a few minutes to load, then your dialogues in real time):"
    echo "  python3 ${HERE}/summarize_peer_run.py --run ${RUN_ROOT}"
    echo "If it failed, the output is in ${LOGS}/ ; send those files to a TA."

else
    echo "sbatch refused the job, see its message above."
    exit 1
fi
