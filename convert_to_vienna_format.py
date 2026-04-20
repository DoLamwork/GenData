"""Converter script to transform simulation output to Vienna format for HandoverOptimDRL."""

import argparse
import os
import glob
import numpy as np
import scipy.io


def convert_npz_to_mat(npz_path: str, output_dir: str):
    """
    Convert a single .npz file to multiple .mat files (one per UE).

    Parameters
    ----------
    npz_path : str
        Path to input .npz file containing:
          - 'rsrp': shape (steps, n_ues, n_bs)
          - 'sinr': shape (steps, n_ues, n_bs)
          - 'speeds': shape (n_ues,)
    output_dir : str
        Directory to save .mat files.
    """
    data = np.load(npz_path)
    rsrp_all = data['rsrp']  # shape: (steps, n_ues, n_bs)
    sinr_all = data['sinr']
    speeds = data['speeds']

    steps, n_ues, n_bs = rsrp_all.shape
    print(f"[INFO] Loaded {npz_path}: steps={steps}, n_ues={n_ues}, n_bs={n_bs}")

    os.makedirs(output_dir, exist_ok=True)

    # For each UE, save separate .mat files
    for ue_idx in range(n_ues):
        speed_kmh = speeds[ue_idx]
        speed_int = int(round(speed_kmh))

        # Extract this UE's data: shape (steps, n_bs)
        rsrp_ue = rsrp_all[:, ue_idx, :]
        sinr_ue = sinr_all[:, ue_idx, :]

        # Save RSRP: shape (steps, n_bs)
        rsrp_path = os.path.join(output_dir, f"rsrp_ue{ue_idx}_speed{speed_int}.mat")
        scipy.io.savemat(rsrp_path, {'rsrp': rsrp_ue})

        # Save SINR: shape (steps, n_bs)
        sinr_path = os.path.join(output_dir, f"sinr_ue{ue_idx}_speed{speed_int}.mat")
        scipy.io.savemat(sinr_path, {'sinr': sinr_ue})

        print(f"  Saved: rsrp_ue{ue_idx}_speed{speed_int}.mat (shape={rsrp_ue.shape})")
        print(f"  Saved: sinr_ue{ue_idx}_speed{speed_int}.mat (shape={sinr_ue.shape})")

    print(f"[INFO] Conversion complete. {n_ues} UE(s) processed.")


def main():
    parser = argparse.ArgumentParser(
        description="Convert simulation .npz output to HandoverOptimDRL .mat format."
    )
    parser.add_argument(
        "--input",
        type=str,
        required=True,
        help="Input .npz file path or glob pattern (e.g., 'data/raw/all_measurements_*.npz')"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="data/processed",
        help="Output directory for .mat files (default: data/processed)"
    )

    args = parser.parse_args()

    # Find all matching .npz files
    npz_files = sorted(glob.glob(args.input))
    if not npz_files:
        print(f"[ERROR] No files found matching: {args.input}")
        return

    print(f"[INFO] Found {len(npz_files)} file(s) to convert.")

    for npz_path in npz_files:
        print(f"\n[INFO] Converting: {npz_path}")
        try:
            convert_npz_to_mat(npz_path, args.output_dir)
        except Exception as e:
            print(f"[ERROR] Failed to convert {npz_path}: {e}")


if __name__ == "__main__":
    main()
