"""
Plot R_c vs I from existing CSV files produced by RvsI_SMU_DMM.py.

Reads one or more CSV files (each from a separate sweep, e.g. coarse and
fine sweeps, or repeats at different temperatures) and overlays R_c vs I_b
on a single plot. Handles the trailing compliance row (if present) by
plotting it as an X marker, in the SAME COLOR as its curve, at I_set
instead of I_b.

Also supports an optional R_c threshold to mark the transition current
with a vertical dotted line (same color as the curve), and per-curve
marker size configuration.
"""

import pathlib
import csv
import numpy as np
import matplotlib.pyplot as plt

############################
# USER CONFIGURATION
############################

# List of CSV files to plot. Each entry:
#   (filepath, label, color, markersize)
#   color      = None lets matplotlib auto-assign from the default cycle
#   markersize = marker size for the data points on this curve (default 4)
CSV_FILES = [
    (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Delft1b_heater6K_negPart_10uA_RvsI.csv",  "Delft 1b @ 6 K (CDL), -I", 'purple', 3),
    (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Delft1b_heater6K_posPart_10uA_RvsI.csv",  "Delft 1b @ 6 K (CDL), +I", 'purple', 3),
    (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Chip1b_5p8K_sweep_i_imposed_step10ua_delay0msTrue_mod.csv",  "Delft 1b @ 5.8 K (MWL), -I", 'dodgerblue', 2),
    (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Chip1b_5p8K_sweep_ni_imposed_step10ua_delay0msTrue_mod.csv",  "Delft 1b @ 5.8 K (MWL), +I", 'dodgerblue', 2),

    # (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Delft1b_heater5K_negPart_10uA_RvsI.csv",  "Delft 1b @ 5 K, -I", 'purple', 4),
    # (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Delft1b_heater5K_posPart_10uA_RvsI.csv",  "Delft 1b @ 5 K, +I", 'purple', 4),
    # (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Delft1b_heater6K_negPart_10uA_RvsI.csv",  "Delft 1b @ 6 K, -I", 'dodgerblue', 3.5),
    # (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Delft1b_heater6K_posPart_10uA_RvsI.csv",  "Delft 1b @ 6 K, +I", 'dodgerblue', 3.5),
    # (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Delft1b_heater7K_negPart_10uA_RvsI.csv",  "Delft 1b @ 7 K, -I", 'cyan', 3),
    # (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Delft1b_heater7K_posPart_10uA_RvsI.csv",  "Delft 1b @ 7 K, +I", 'cyan', 3),
    # (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Delft1b_heater8K_negPart_10uA_RvsI.csv",  "Delft 1b @ 8 K, -I", 'orange', 2.5),
    # (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Delft1b_heater8K_posPart_10uA_RvsI.csv",  "Delft 1b @ 8 K, +I", 'orange', 2.5),
    # (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Delft1b_heater9K_negPart_10uA_RvsI.csv",  "Delft 1b @ 9 K, -I", 'black', 2),
    # (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Delft1b_heater9K_posPart_10uA_RvsI.csv",  "Delft 1b @ 9 K, +I", 'black', 2),
    # (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Delft1b_heater10K_negPart_10uA_RvsI.csv", "Delft 1b @ 10 K, -I", 'chartreuse', 1.5),
    # (r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles\Delft1b_heater10K_posPart_10uA_RvsI.csv", "Delft 1b @ 10 K, +I", 'chartreuse', 1.5),

    # (r"C:\data\Camilo\Wafer UVA microstrip\microstrip E\currentSourceAutomated\8K 10 uA no VNA\copyOfHeatersData\microstripE_mK_wVNA_negPart_10uA_RvsI.csv",  "Microstrip E @ 180 mK, -I", 'purple', 2),
    # (r"C:\data\Camilo\Wafer UVA microstrip\microstrip E\currentSourceAutomated\8K 10 uA no VNA\copyOfHeatersData\microstripE_mK_wVNA_posPart_10uA_RvsI.csv",  "Microstrip E @ 180 mK, +I", 'purple', 2),
    # (r"C:\data\Camilo\Wafer UVA microstrip\microstrip E\currentSourceAutomated\8K 10 uA no VNA\copyOfHeatersData\microstripE_4K_wVNA_negPart_10uA_RvsI.csv",  "Microstrip E @ 4 K, -I", 'dodgerblue', 2),
    # (r"C:\data\Camilo\Wafer UVA microstrip\microstrip E\currentSourceAutomated\8K 10 uA no VNA\copyOfHeatersData\microstripE_4K_wVNA_posPart_10uA_RvsI.csv",  "Microstrip E @ 4 K, +I", 'dodgerblue', 2),
    # (r"C:\data\Camilo\Wafer UVA microstrip\microstrip E\currentSourceAutomated\8K 10 uA no VNA\copyOfHeatersData\microstripE_8K_noVNA_negPart_10uA_RvsI.csv", "Microstrip E @ 8 K, -I", 'black', 1.5),
    # (r"C:\data\Camilo\Wafer UVA microstrip\microstrip E\currentSourceAutomated\8K 10 uA no VNA\copyOfHeatersData\microstripE_8K_noVNA_posPart_10uA_RvsI.csv", "Microstrip E @ 8 K, +I", 'black', 1.5),
]

# Threshold for transition marker -- set to None to disable
RC_THRESHOLD_OHM = 20000   # Ohm

# ── Normalisation (set either to None to disable the normalised plot) ─────────
R1_OHM = None    # Ω  — resistance to normalise R_c by  (R/R1 on y-axis).
IC_UA  = 350.0  # µA — critical current to normalise I by  (I/Ic on x-axis)

# X-axis units
X_AXIS_UNIT = "uA"   # "uA" or "mA"

# Output
# PLOT_SAVE_DIR = pathlib.Path(r"C:\data\Camilo\Wafer UVA microstrip\microstrip E\currentSourceAutomated\8K 10 uA no VNA\copyOfHeatersData")
PLOT_SAVE_DIR = pathlib.Path(r"C:\data\Camilo\Wafer Delft 1st run 2023\1b\currentSourceAutomated_1b\coaxDCports_1b_1\copyOfHeaterFiles")
PLOT_SAVE_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_NAME = "Delft1b_heaters_MWLandCDL_6K.png"

# Y-axis limit -- set to None for auto, or a tuple (ymin, ymax) to clip
Y_LIM = (0,2500)   # e.g. (-5, 100)
# Y_LIM = None   # e.g. (-5, 100) or None

# Compliance marker size (separate from data marker size, since it's an X)
COMPLIANCE_MARKERSIZE = 50   # passed as `s` to ax.scatter

############################
# LOAD AND PLOT
############################

x_scale = 1e6 if X_AXIS_UNIT == "uA" else 1e3
x_label = r"I [$\mu$A]" if X_AXIS_UNIT == "uA" else "I [mA]"

fig, ax = plt.subplots(figsize=(14, 6)) # it was 8,6 originally

for entry in CSV_FILES:
    # Support both 3-tuple (backward compat) and 4-tuple with markersize
    if len(entry) == 4:
        csv_path_str, label, color, markersize = entry
    else:
        csv_path_str, label, color = entry
        markersize = 4

    csv_path = pathlib.Path(csv_path_str)
    if not csv_path.exists():
        print(f"WARNING: file not found, skipping: {csv_path}")
        continue

    rows = []
    with csv_path.open("r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    I_set = np.array([float(r["I_set_A"]) for r in rows]) * x_scale
    I_b   = np.array([float(r["I_b_uA"]) if r["I_b_uA"] not in ("", "nan") else np.nan
                       for r in rows]) / (1e6 / x_scale)
    Rc    = np.array([float(r["R_c_ohm"]) if r["R_c_ohm"] not in ("", "nan") else np.nan
                       for r in rows])
    comp  = np.array([int(r["compliance"]) for r in rows], dtype=bool)

    # Valid (non-compliance, non-nan) points
    valid = ~comp & ~np.isnan(Rc) & ~np.isnan(I_b)

    line, = ax.plot(I_b[valid], Rc[valid], marker="o", markersize=markersize,
                     linewidth=1.5, label=label, color=color)
    plot_color = line.get_color()   # resolves None -> actual assigned color

    print(f"{label}: {valid.sum()} valid points "
          f"(of {len(rows)} total, {comp.sum()} compliance, "
          f"{np.isnan(Rc).sum()} nan)")

    # Threshold marker -- first valid point where Rc exceeds threshold,
    # drawn in the same color as this curve
    comp_idxs = np.where(comp)[0]
    if RC_THRESHOLD_OHM is not None:
        # Use first compliance point as marker if available, else threshold crossing
        if len(comp_idxs) > 0:
            vline_x = I_set[comp_idxs[0]]
            vline_label = f"{label}: Ic @ {vline_x:.2f} $\mu$A"
            print(f"  Vertical marker at first compliance: I_set = {vline_x:.3f} {X_AXIS_UNIT}")
        else:
            above = valid & (Rc > RC_THRESHOLD_OHM)
            if np.any(above):
                vline_x = I_set[np.argmax(above)]
                vline_label = (f"{label}: R$_c$>{RC_THRESHOLD_OHM:.2f} $\\Omega$ "
                               f"@ {vline_x:.2f}")
                print(f"  Threshold crossed at I_set = {vline_x:.3f} {X_AXIS_UNIT}")
            else:
                vline_x = None
                print(f"  Threshold not crossed and no compliance in this dataset")

        if vline_x is not None:
            ax.axvline(vline_x, color=plot_color, linestyle=":",
                        linewidth=1.5, alpha=0.8, label=vline_label)

    ## Compliance points -- all flagged rows, X marker, SAME COLOR as curve
    comp_idxs = np.where(comp)[0]
    if len(comp_idxs) > 0:
        ax.scatter(I_set[comp_idxs], Rc[comp_idxs], color=plot_color, zorder=5,
                    s=COMPLIANCE_MARKERSIZE, marker="x", linewidths=2,)
                    # label=f"{label}: compliance ({len(comp_idxs)} pts)")
        for ci in comp_idxs:
            print(f"  Compliance point at I_set = {I_set[ci]:.3f} {X_AXIS_UNIT}, "
                  f"R_c = {Rc[ci]:.1f} Ohm")

ax.set_xlabel(x_label, fontsize=12)
ax.set_ylabel(r"R$_c$ [$\Omega$]", fontsize=12)
ax.set_title("DUT Resistance vs Current", fontsize=13)
ax.grid(True, linestyle="--", alpha=0.5)
ax.legend(fontsize=8)
ax.legend(loc='center left', bbox_to_anchor=(1, 0.5))
# plt.ylim(0, 2500)

if Y_LIM is not None:
    ax.set_ylim(Y_LIM)

fig.tight_layout()
out_path = PLOT_SAVE_DIR / OUTPUT_NAME
fig.savefig(out_path, dpi=150)
print(f"\nSaved: {out_path}")

############################
# NORMALISED PLOT  R/R1 vs I/Ic
############################

if R1_OHM is not None and IC_UA is not None:
    fig_n, ax_n = plt.subplots(figsize=(14, 6))

    for entry in CSV_FILES:
        if len(entry) == 4:
            csv_path_str, label, color, markersize = entry
        else:
            csv_path_str, label, color = entry
            markersize = 4

        csv_path = pathlib.Path(csv_path_str)
        if not csv_path.exists():
            continue

        rows = []
        with csv_path.open("r") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(row)

        I_set = np.array([float(r["I_set_A"]) for r in rows]) * x_scale
        I_b   = np.array([float(r["I_b_uA"]) if r["I_b_uA"] not in ("", "nan") else np.nan
                           for r in rows]) / (1e6 / x_scale)
        Rc    = np.array([float(r["R_c_ohm"]) if r["R_c_ohm"] not in ("", "nan") else np.nan
                           for r in rows])
        comp  = np.array([int(r["compliance"]) for r in rows], dtype=bool)

        valid = ~comp & ~np.isnan(Rc) & ~np.isnan(I_b)

        # Normalise — IC_UA is always in µA; I_b is already in x_scale units,
        # so convert IC_UA to the same unit before dividing.
        IC_xscale = IC_UA * (x_scale / 1e6)   # µA → current x-axis unit

        I_norm  = I_b[valid]  / IC_xscale
        Rc_norm = Rc[valid]   / R1_OHM

        line_n, = ax_n.plot(I_norm, Rc_norm, marker="o", markersize=markersize,
                             linewidth=1.5, label=label, color=color)
        plot_color_n = line_n.get_color()

        comp_idxs = np.where(comp)[0]
        if RC_THRESHOLD_OHM is not None:
            if len(comp_idxs) > 0:
                vline_xn = I_set[comp_idxs[0]] / IC_xscale
                vline_label_n = f"{label}: compliance @ I/I$_c$={vline_xn:.3f}"
            else:
                above = valid & (Rc > RC_THRESHOLD_OHM)
                if np.any(above):
                    th_idx = np.argmax(above)
                    vline_xn = I_set[th_idx] / IC_xscale
                    vline_label_n = (f"{label}: R$_c$>{RC_THRESHOLD_OHM/R1_OHM:.3f} R$_1$ "
                                     f"@ I/I$_c$={vline_xn:.3f}")
                else:
                    vline_xn = None

            if vline_xn is not None:
                ax_n.axvline(vline_xn, color=plot_color_n, linestyle=":",
                              linewidth=1.5, alpha=0.8, label=vline_label_n)

        comp_idxs = np.where(comp)[0]
        if len(comp_idxs) > 0:
            ax_n.scatter(I_set[comp_idxs] / IC_xscale, Rc[comp_idxs] / R1_OHM,
                          color=plot_color_n, zorder=5,
                          s=COMPLIANCE_MARKERSIZE, marker="x", linewidths=2,
                          label=f"{label}: compliance ({len(comp_idxs)} pts)")

    ax_n.set_xlabel(r"I/I$_c$", fontsize=12)
    ax_n.set_ylabel(r"R/R$_1$", fontsize=12)
    ax_n.set_title(f"Normalised DUT Resistance  (R$_1$={R1_OHM} Ω, I$_c$={IC_UA} µA)",
                    fontsize=13)
    ax_n.grid(True, linestyle="--", alpha=0.5)
    ax_n.legend(fontsize=8)
    ax_n.legend(loc='center left', bbox_to_anchor=(1, 0.5))

    if Y_LIM is not None:
        ax_n.set_ylim(Y_LIM[0] / R1_OHM, Y_LIM[1] / R1_OHM)

    fig_n.tight_layout()
    out_path_n = PLOT_SAVE_DIR / (pathlib.Path(OUTPUT_NAME).stem + "_normalised.png")
    fig_n.savefig(out_path_n, dpi=150)
    print(f"Saved: {out_path_n}")



plt.show()