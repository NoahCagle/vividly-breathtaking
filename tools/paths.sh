# Shared paths for the bash tools. Override any of them in the environment.
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
horizon=${HORIZON_CHECKOUT:-$repo/../horizon}
runs=${RTX_RUNS:-$repo/../rtx-runs}
resources=${HORIZON_RESOURCES:-$horizon/.local/horizon-client/26.3}
stock_pack=${STOCK_PACK:-$runs/packs/vivid_horizon_raytracing-0.9.1.hshader}
