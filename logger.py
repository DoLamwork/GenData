import os
import pandas as pd
from datetime import datetime

class SimulationLogger:
    def __init__(self, sim):
        self.sim = sim

    def setup_log(self):
        """Initialize data_log dict: Step, per-UE serving BS, and RSRP from all BSs."""
        self.sim.data_log = {'Step': []}
        for i in range(self.sim.num_ues):
            # connected_bs as 6-digit one-hot string (e.g., '000001' for BS0)
            self.sim.data_log[f'ue{i}_connected_bs'] = []
            # RSRP from every BS
            for j in range(self.sim.num_bs):
                self.sim.data_log[f'ue{i}_rsrp_bs{j}'] = []

    def log_step(self, frame):
        self.sim.data_log['Step'].append(frame)

    def log_ue_data(self, ue_idx, bs, rsrp_dbm, handover_flag=None, all_rsrp=None):
        """Log Step, connected_bs (one-hot 6-digit), and RSRP for all BSs.

        Parameters
        ----------
        ue_idx : int
            Index of the UE.
        bs : int or None
            Index of the serving BS.
        rsrp_dbm : float
            RSRP of the serving BS (used as fallback when all_rsrp is None).
        handover_flag : bool, optional
            Unused, kept for backward compatibility.
        all_rsrp : array-like of float, optional
            RSRP values for every BS (length == num_bs). When provided, each
            value is logged to the corresponding ue{i}_rsrp_bs{j} column.
            When None, the serving BS gets rsrp_dbm and other BSs get None.
        """
        # Convert bs index to zero-padded 6-digit decimal string
        if bs is None:
            bs_label = '000000'
        else:
            # Format: 000000 for bs0, 000001 for bs1, 000002 for bs2, etc.
            bs_label = f'{bs:06d}'

        self.sim.data_log[f'ue{ue_idx}_connected_bs'].append(bs_label)

        # Log RSRP for every BS
        for j in range(self.sim.num_bs):
            if all_rsrp is not None:
                val = float(all_rsrp[j]) if all_rsrp[j] is not None else None
            else:
                # Fallback: only serving BS value is known
                val = rsrp_dbm if (bs is not None and j == bs) else None
            self.sim.data_log[f'ue{ue_idx}_rsrp_bs{j}'].append(val)

    def save_data_to_csv(self):
        try:
            os.makedirs("data", exist_ok=True)
            max_len = max((len(v) for v in self.sim.data_log.values()), default=0)
            print(f"[DEBUG] Saving CSV: max_len={max_len}, num_columns={len(self.sim.data_log)}")

            for k in self.sim.data_log:
                while len(self.sim.data_log[k]) < max_len:
                    self.sim.data_log[k].append(None)

            df = pd.DataFrame(self.sim.data_log)

            # Round all RSRP columns
            for col in df.columns:
                if 'rsrp' in col:
                    df[col] = pd.to_numeric(df[col], errors='coerce').round(2)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

            # Build filename with UE speeds
            speeds_str = ','.join([str(int(round(s))) for s in self.sim.ue_speeds])
            filename = f"{self.sim.num_ues}_UE_Data_speed[{speeds_str}]_{timestamp}.csv"
            filepath = os.path.join("data", filename)

            df.to_csv(filepath, index=False, sep=',', decimal='.', encoding='utf-8-sig', float_format='%.2f')
            print(f"✓ Saved CSV: {filepath} ({df.shape[0]} rows, {df.shape[1]} columns)")
        except Exception as e:
            import traceback
            print(f"✗ CSV save failed: {e}")
            traceback.print_exc()
