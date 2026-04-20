"""
Global Configuration variables for Cellular Network Simulation
"""

# Radio Params
PTX = 35.0       # Power Transmit (dBm)
GTX = 2.0        # Gain Transmit
GRX = 2.0        # Gain Receive

SENSITIVITY = -110.0
FC = 2.1e9  # 2.1 GHz (aligned with Vienna dataset)
HOM = 3.0

MAX_BS_RANGE = 600.0
MAX_CANDIDATE_BS = 6

H_BS = 30.0     # Height of BS_ground (m) - matched with MATLAB Vienna (30m)
H_UT = 1.5      # Height of UE (m)

# Path Loss Exponents (3GPP UMa)
PLE_NLOS = 3.908  # From 39.08*log10(d) coefficient in NLOS formula
PLE_UAV_LOS = 2.8  # (UAV tắt, không dùng)

# Shadow Fading (3GPP UMa: LOS σ=4.0 dB, NLOS σ=8.0 dB)
SF_SIGMA = {'LOS': 4.0, 'NLOS': 8.0}
SF_SIGMA_UAV = 14.0
SF_DECORR = 13.86  # 20*log(2) meters - decorrelation distance from MATLAB Vienna

# UE Stop-and-Go config after turns
TURNS_BEFORE_STOP = 3
STOP_DURATION_STEPS = 9
RAMP_DURATION_STEPS = 2

# Noise power
N_DBM = -100.0
