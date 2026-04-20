import numpy as np
import config

class RadioModel:
    def __init__(self, sim):
        self.sim = sim

    def calculate_distance_idx(self, ue_x, ue_y, bs_idx: int):
        bs_x, bs_y = self.sim.bs_positions[bs_idx]
        d2 = float(np.hypot(ue_x - bs_x, ue_y - bs_y))
        dz = float(self.sim.bs_heights[bs_idx] - self.sim.h_ut)
        return max(float(np.hypot(d2, dz)), 1.0)

    def calculate_path_loss_idx(self, ue_x, ue_y, bs_idx: int):
        """
        Calculate path loss using 3GPP UMa model (TR 38.901).
        Ground BS always uses NLOS model.
        UAV BS uses LOS model.
        """
        bs_x, bs_y = self.sim.bs_positions[bs_idx]
        d2 = float(np.hypot(ue_x - bs_x, ue_y - bs_y))  # 2D distance (horizontal)
        dz = float(self.sim.bs_heights[bs_idx] - self.sim.h_ut)
        d3 = max(float(np.hypot(d2, dz)), 1.0)  # 3D distance

        fc_ghz = self.sim.fc / 1e9
        d0 = 10.0  # reference distance
        pl_d0 = 28.0 + 20.0 * np.log10(fc_ghz)  # PL at d0 for LOS

        # LOS path loss (using d2 as per 3GPP)
        n_los = 2.1
        pl_los = pl_d0 + 10.0 * n_los * np.log10(d2 / d0)

        if self.sim.bs_is_uav[bs_idx]:
            # UAV is always LOS
            los = True
            pl = pl_los
        else:
            # Ground BS: use NLOS formula with d2 (2D distance)
            los = False
            h_ut = self.sim.h_ut
            pl_nlos = (13.82 + 39.08 * np.log10(d2) + 20.0 * np.log10(fc_ghz)
                       - 0.6 * (h_ut - 1.5))
            pl = max(pl_los, pl_nlos)

        return float(pl), los

    def shadow_fading(self, ue_idx, bs_idx, los, ue_pos):
        if self.sim.bs_is_uav[bs_idx]:
            sigma = self.sim.sf_sigma_uav
        else:
            sigma = self.sim.sf_sigma['LOS'] if los else self.sim.sf_sigma['NLOS']

        key = (ue_idx, bs_idx)
        state = self.sim.sf_cache.get(key)
        if state is None:
            val = float(np.random.normal(0.0, sigma))
            val = float(np.clip(val, -3 * sigma, 3 * sigma))
            self.sim.sf_cache[key] = {'x': ue_pos[0], 'y': ue_pos[1], 'val': val, 'los': bool(los)}
            return val

        oldx, oldy = state['x'], state['y']
        oldval = state['val']

        dx = float(abs(ue_pos[0] - oldx))
        dy = float(abs(ue_pos[1] - oldy))
        delta = dx + dy

        turns = int(self.sim.ue_turns_in_step[ue_idx]) if hasattr(self.sim, 'ue_turns_in_step') else 0
        if turns > 0:
            delta += float(turns) * float(self.sim.sf_turn_penalty_m)

        rho = 0.0 if self.sim.sf_decorr <= 0 else float(np.exp(-delta / self.sim.sf_decorr))
        innov = float(np.random.normal(0.0, sigma))
        newval = rho * oldval + (np.sqrt(max(0.0, 1.0 - rho ** 2)) * innov)
        newval = float(np.clip(newval, -3 * sigma, 3 * sigma))
        self.sim.sf_cache[key] = {'x': ue_pos[0], 'y': ue_pos[1], 'val': newval, 'los': bool(los)}
        return newval

    def calculate_rsrp(self, bs_idx: int, path_loss_db: float):
        """Calculate RSRP (Reference Signal Received Power) in dBm."""
        ptx = float(self.sim.bs_ptx[bs_idx])
        return ptx + self.sim.gtx + self.sim.grx - float(path_loss_db)

    def get_serving_bs(self, ue_x, ue_y, ue_idx):
        dist_list = []
        for i, (bs_x, bs_y) in enumerate(self.sim.bs_positions):
            if self.sim.max_bs_range is not None:
                d2 = float(np.hypot(ue_x - bs_x, ue_y - bs_y))
                if d2 > self.sim.max_bs_range:
                    continue
            d3 = self.calculate_distance_idx(ue_x, ue_y, i)
            dist_list.append((i, d3))

        if not dist_list:
            for i in range(len(self.sim.bs_positions)):
                d3 = self.calculate_distance_idx(ue_x, ue_y, i)
                dist_list.append((i, d3))
            if not dist_list:
                self.sim.ue_serving_bs[ue_idx] = None
                return None, None, None

        dist_list.sort(key=lambda x: x[1])
        candidate_indices = [i for i, _ in dist_list[:max(1, int(self.sim.max_candidate_bs))]]

        current_bs = self.sim.ue_serving_bs[ue_idx]
        if current_bs is not None and current_bs not in candidate_indices:
            candidate_indices.append(current_bs)

        cand = []
        for i in candidate_indices:
            pl_base, los_i = self.calculate_path_loss_idx(ue_x, ue_y, i)
            sf_db = self.shadow_fading(ue_idx, i, los_i, (ue_x, ue_y))
            pl = pl_base + sf_db
            rsrp = self.calculate_rsrp(i, pl)
            d3 = self.calculate_distance_idx(ue_x, ue_y, i)
            cand.append((i, float(rsrp), float(d3)))

        if not cand:
            self.sim.ue_serving_bs[ue_idx] = None
            return None, None, None

        cand.sort(key=lambda x: x[1], reverse=True)
        if current_bs is None:
            best_bs, best_rsrp, best_d = cand[0]
            self.sim.ue_serving_bs[ue_idx] = best_bs
            return best_bs, best_rsrp, best_d

        cur = next((t for t in cand if t[0] == current_bs), None)
        if cur is None:
            best_bs, best_rsrp, best_d = cand[0]
            self.sim.ue_serving_bs[ue_idx] = best_bs
            return best_bs, best_rsrp, best_d

        cur_rsrp, cur_d = float(cur[1]), float(cur[2])
        for bs_idx, bs_rsrp, bs_d in cand:
            if bs_idx == current_bs:
                continue
            if float(bs_rsrp) > cur_rsrp + float(self.sim.hom):
                self.sim.ue_serving_bs[ue_idx] = bs_idx
                return bs_idx, float(bs_rsrp), float(bs_d)

        return current_bs, cur_rsrp, cur_d

    def calculate_sinr(self, ue_idx, serving_bs_idx, rsrp_dbm):
        """Calculate SINR for a given serving BS."""
        N_mw = 10 ** (config.N_DBM / 10.0)
        interf = 0.0
        ue_x, ue_y = self.sim.ue_positions[ue_idx]
        for i, (bs_x, bs_y) in enumerate(self.sim.bs_positions):
            if i == serving_bs_idx:
                continue
            pl, los_i = self.calculate_path_loss_idx(ue_x, ue_y, i)
            sf_i = self.shadow_fading(ue_idx, i, los_i, (ue_x, ue_y))
            rsrp_i = self.calculate_rsrp(i, pl + sf_i)
            if rsrp_i >= self.sim.sensitivity:
                interf += 10 ** (rsrp_i / 10.0)
        rsrp_mw = 10 ** (rsrp_dbm / 10.0)
        sinr_lin = rsrp_mw / (interf + N_mw)
        sinr_db = 10.0 * np.log10(sinr_lin) if sinr_lin > 0 else -np.inf
        return float(sinr_db)

    def get_all_bs_measurements(self, ue_x, ue_y, ue_idx):
        """
        Compute RSRP and SINR for all BS at the given UE location.

        Returns
        -------
        rsrp_all : np.ndarray, shape (n_bs,)
            RSRP in dBm for each BS.
        sinr_all : np.ndarray, shape (n_bs,)
            SINR in dB for each BS (assuming that BS is the serving cell).
        """
        n_bs = len(self.sim.bs_positions)
        rsrp_all = np.full(n_bs, -np.inf, dtype=float)
        sinr_all = np.full(n_bs, -np.inf, dtype=float)

        # First pass: compute RSRP for all BS
        rsrp_mw_list = np.zeros(n_bs)
        for i in range(n_bs):
            pl, los_i = self.calculate_path_loss_idx(ue_x, ue_y, i)
            sf_db = self.shadow_fading(ue_idx, i, los_i, (ue_x, ue_y))
            rsrp_dbm = self.calculate_rsrp(i, pl + sf_db)
            rsrp_all[i] = rsrp_dbm
            rsrp_mw_list[i] = 10 ** (rsrp_dbm / 10.0) if rsrp_dbm >= self.sim.sensitivity else 0.0

        # Second pass: compute SINR for each BS as serving
        N_mw = 10 ** (config.N_DBM / 10.0)
        for i in range(n_bs):
            if rsrp_all[i] < self.sim.sensitivity:
                sinr_all[i] = -np.inf
            else:
                # Sum interference from all other BS
                interf_mw = np.sum(rsrp_mw_list) - rsrp_mw_list[i]
                sinr_lin = rsrp_mw_list[i] / (interf_mw + N_mw)
                sinr_all[i] = float(10.0 * np.log10(sinr_lin))

        return rsrp_all, sinr_all
