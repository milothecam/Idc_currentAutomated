import time
import pathlib
import pyvisa
import matplotlib.pyplot as plt
import numpy as np
import csv

############################
# USER CONFIGURATION
############################

I_list = np.linspace(0.05e-3, 2e-3, 196).tolist()

R_sense_ohm  = 998 # 1000
R_wiring_ohm = 292.5 # 49.8
COMPLIANCE_V = 30.0
PAUSE_TIME   = 3 # 3
TIMEOUT      = 60000

FILE_PREFIX  = "NIST1_10K_noVNA_posPart_10uA"

# ── Retry toggle ─────────────────────────────────────────────────────────────
ENABLE_RETRY = 0    # 1 = retry on NaN/overflow (original behavior) | 0 = no retry

# ── Repeat each current setpoint N times ─────────────────────────────────────
REPEAT_PER_STEP = 1  # integer >= 1; each I in I_list is measured this many times

# ── Compliance behavior ───────────────────────────────────────────────────────
STOP_ON_COMPLIANCE = 0   # 1 = stop at first compliance (original) | 0 = keep going
MAX_COMPLIANCE_HITS = 5  # only used when STOP_ON_COMPLIANCE = 0;
                         # sweep stops after this many compliance events

# ── VNA toggle ────────────────────────────────────────────────────────────────
SAVE_VNA = 0

# Lakeshore
LAKESHORE_LOG_ROOT = pathlib.Path("C:/Users/bluefors/Documents/logging/temperature")
LAKESHORE_CHANNEL  = 6

# Output
SAVE_DIR = pathlib.Path(r"C:\data\Camilo\NIST\Sample 1\Ic 10uA all T")
SAVE_DIR.mkdir(parents=True, exist_ok=True)
PLOT_SAVE_DIR = SAVE_DIR / "plots"
PLOT_SAVE_DIR.mkdir(parents=True, exist_ok=True)

############################
# VNA CONFIGURATION
############################

VNA_CENTER_HZ = 10e9
VNA_SPAN_HZ   = 20e9
VNA_POINTS    = 10001
VNA_PORT_I    = 4
VNA_PORT_O    = 3

############################
# OPEN INSTRUMENTS
############################

rm  = pyvisa.ResourceManager()

SMU = rm.open_resource("USB0::0x2A8D::0x2304::MY65150573::0::INSTR")
DMM = rm.open_resource("USB0::0x2A8D::0x1301::MY60036848::0::INSTR")

SMU.read_termination  = "\n"
SMU.write_termination = "\n"
SMU.timeout = TIMEOUT

DMM.read_termination  = "\n"
DMM.write_termination = "\n"
DMM.timeout = 10_000

if SAVE_VNA:
    VNA = rm.open_resource("TCPIP0::127.0.0.1::5025::SOCKET")
    VNA.read_termination = "\n"
    VNA.timeout = TIMEOUT
    print("VNA ID:", VNA.query("*IDN?").strip())
else:
    VNA = None

print("SMU ID:", SMU.query("*IDN?").strip())
print("DMM ID:", DMM.query("*IDN?").strip())
print()
print("=" * 65)
print("  WIRING CHECK")
print(f"  B2902C Ch2 : current source | compliance = {COMPLIANCE_V} V")
print(f"  34461A DMM : voltmeter across R_sense = {R_sense_ohm:.1f} Ω")
print(f"  R_c = (V_b - V_a) / I_b")
print(f"  VNA: {'ON' if SAVE_VNA else 'OFF'}")
print(f"  RETRY: {'ON' if ENABLE_RETRY else 'OFF'}")
print(f"  REPEAT_PER_STEP: {REPEAT_PER_STEP}")
print(f"  STOP_ON_COMPLIANCE: {'YES' if STOP_ON_COMPLIANCE else f'NO (max hits = {MAX_COMPLIANCE_HITS})'}")
print("=" * 65)
input("Press ENTER to begin, Ctrl+C to abort...")
print()

############################
# INSTRUMENT FUNCTIONS
############################

OVERFLOW = 9.9e+37

def read_lakeshore_temperature():
    latest_folder = sorted([x for x in LAKESHORE_LOG_ROOT.iterdir()])[-1]
    log_file = latest_folder / f"CH{LAKESHORE_CHANNEL} T {latest_folder.stem}.log"
    with log_file.open() as f:
        last = f.readlines()[-1]
        temp_K = float(last.split(",")[-1])
    return temp_K * 1e3


def configure_instruments():
    SMU.write("*RST")
    SMU.query("*OPC?")
    SMU.write(":SOUR2:FUNC:MODE CURR")
    SMU.write(":SOUR2:CURR:MODE FIX")
    SMU.write(":SOUR2:CURR 0")
    SMU.write(f":SENS2:VOLT:PROT {COMPLIANCE_V}")
    SMU.write(":SENS2:FUNC 'VOLT'")
    SMU.write(":SENS2:VOLT:RANG:AUTO ON")
    SMU.write(":SENS2:REM OFF")
    SMU.write(":OUTP2:OFF:MODE ZERO")
    SMU.query("*OPC?")

    DMM.write("*RST")
    DMM.query("*OPC?")
    DMM.write(":SENS:FUNC 'VOLT:DC'")
    DMM.write(":SENS:VOLT:DC:RANG:AUTO ON")
    DMM.write(":SENS:VOLT:DC:NPLC 1")
    DMM.write(":SENS:VOLT:DC:ZERO:AUTO OFF")
    DMM.write(":TRIG:SOUR BUS")
    DMM.write(":TRIG:COUN 1")
    DMM.write(":SAMP:COUN 1")
    DMM.query("*OPC?")

    print("Instruments configured.")
    print(f"  Ch2: current source, compliance = {COMPLIANCE_V} V")
    print(f"  DMM: DC voltage, 1 NPLC, auto range")


def _parse_dmm(raw):
    try:
        v = float(raw)
        return np.nan if abs(v) > OVERFLOW * 0.99 else v
    except ValueError:
        return np.nan


def measure_step(I_set_A):
    """
    Set Ch2 current and read voltages. Output is left ON after this call —
    caller is responsible for turning off if needed.

    Returns (V_a, V_b, I_b, compliance_bool, retry_flag).
    retry_flag is True if a retry was performed (only possible when ENABLE_RETRY=1).
    """
    retry_flag = False

    # SMU.write(":SOUR2:CURR 1.3e-3")
    # SMU.write(":OUTP2 ON")
    # time.sleep(0.3)
    # SMU.write(f":SOUR2:CURR {I_set_A:.9e}")
    # time.sleep(0.4)

    SMU.write(f":SOUR2:CURR {I_set_A:.9e}")
    SMU.write(":OUTP2 ON")
    time.sleep(0.2)

    # ── DMM read ─────────────────────────────────────────────────────────────
    DMM.write(":INIT")
    DMM.write("*TRG")
    DMM.query("*OPC?")
    raw_va = DMM.query(":FETC?").strip()
    V_a = _parse_dmm(raw_va)

    if np.isnan(V_a) and ENABLE_RETRY:
        retry_flag = True
        time.sleep(0.3)
        DMM.write(":INIT")
        DMM.write("*TRG")
        DMM.query("*OPC?")
        V_a = _parse_dmm(DMM.query(":FETC?").strip())

    # ── SMU read ──────────────────────────────────────────────────────────────
    V_b = float(SMU.query(":MEAS:VOLT? (@2)").strip())
    I_b = float(SMU.query(":MEAS:CURR? (@2)").strip())

    if ENABLE_RETRY and (abs(V_b) > OVERFLOW * 0.99 or abs(I_b) > OVERFLOW * 0.99):
        retry_flag = True
        time.sleep(0.3)
        V_b = float(SMU.query(":MEAS:VOLT? (@2)").strip())
        I_b = float(SMU.query(":MEAS:CURR? (@2)").strip())

    if abs(V_b) > OVERFLOW * 0.99: V_b = np.nan
    if abs(I_b) > OVERFLOW * 0.99: I_b = np.nan

    comp = (not np.isnan(V_b)) and abs(V_b) >= COMPLIANCE_V * 0.98

    if np.isnan(V_a) or np.isnan(V_b) or np.isnan(I_b):
        return np.nan, np.nan, np.nan, comp, retry_flag

    return V_a, V_b, I_b, comp, retry_flag


def smu_off():
    SMU.write(":OUTP2 OFF")


def measure_s2p(full_path):
    VNA.write("CALC:PAR:COUN 1")
    VNA.write(f"CALC:PAR1:DEF S{VNA_PORT_O}{VNA_PORT_I}")
    VNA.write("CALC:PAR1:SEL")
    VNA.write("CALC:FORM MLOG")
    VNA.write(f"SENS:FREQ:CENT {VNA_CENTER_HZ}")
    VNA.write(f"SENS:FREQ:SPAN {VNA_SPAN_HZ}")
    VNA.write(f"SENS:SWE:POIN {VNA_POINTS}")
    VNA.query("*OPC?")
    VNA.write("TRIG:SOUR BUS")
    VNA.write("TRIG:SING")
    VNA.query("*OPC?")
    VNA.write(f"MMEM:STOR:SNP:TYPE:S2P {VNA_PORT_O},{VNA_PORT_I}")
    VNA.write("MMEM:STOR:SNP:FORM DB")
    VNA.write(f'MMEM:STOR:SNP "{full_path.as_posix()}"')
    VNA.query("*OPC?")

############################
# CONFIGURE
############################

configure_instruments()

############################
# STARTUP SANITY CHECK
############################

print("\nSanity check — applying 100 µA...")
V_a_chk, V_b_chk, I_b_chk, _, _ = measure_step(1e-4)
smu_off()

if not np.isnan(I_b_chk) and abs(I_b_chk) > 1e-12:
    R_sense_meas = V_a_chk / I_b_chk
    err_pct = 100 * (R_sense_meas - R_sense_ohm) / R_sense_ohm
    print(f"  V_a (DMM)  = {V_a_chk*1e3:.4f} mV")
    print(f"  V_b (Ch2)  = {V_b_chk*1e3:.4f} mV")
    print(f"  I_b (Ch2)  = {I_b_chk*1e6:.4f} µA")
    print(f"  V_a / I_b  = {R_sense_meas:.3f} Ω  (expected {R_sense_ohm:.1f} Ω, error = {err_pct:.2f}%)")
    if abs(err_pct) > 10:
        print("  WARNING: R_sense mismatch > 10% — check R_sense_ohm or DMM wiring")
    else:
        print("  R_sense check PASSED")
else:
    print("  WARNING: invalid readings — check wiring before proceeding")

input("\nPress ENTER to start full sweep, Ctrl+C to abort...")
print()

############################
# ZERO CORRECTION
############################

print("Measuring V_b zero offset at I=0...")
_, V_b_offset, _, _, _ = measure_step(0.0)
smu_off()
time.sleep(1.0)
print(f"  V_b offset = {V_b_offset*1e3:.4f} mV  (will be subtracted from all V_b readings)")
print()

############################
# MAIN SWEEP
############################

results = []
total   = len(I_list)
compliance_count = 0

def fmt(v, scale=1, dec=4):
    return f"{v*scale:.{dec}f}" if not (v is None or np.isnan(v)) else "nan"

print(f"  {'':5} {'I_set(µA)':<12} {'rep':<5} {'I_b(µA)':<12} {'V_a(mV)':<12} "
      f"{'V_b(mV)':<12} {'R_sense(Ω)':<13} {'R_c(Ω)':<12} {'T(mK)':<10} {'flags'}")
print("  " + "-" * 105)

sweep_done = False

for count, I_set in enumerate(I_list, start=1):
    if sweep_done:
        break

    for rep in range(1, REPEAT_PER_STEP + 1):

        T = read_lakeshore_temperature()
        V_a, V_b, I_b, comp, retried = measure_step(I_set)

        V_b_corr = V_b - V_b_offset

        if not np.isnan(I_b) and abs(I_b) > 1e-12:
            R_sense_live = V_a / I_b
            R_c          = (V_b_corr - V_a) / I_b - R_wiring_ohm
        else:
            R_sense_live = np.nan
            R_c          = np.nan

        s2p_name = f"{FILE_PREFIX}_{I_set*1e6:.3f}uA_rep{rep}.s2p" if SAVE_VNA else ""
        if SAVE_VNA:
            measure_s2p(SAVE_DIR / s2p_name)

        results.append({
            "I_set_A":          I_set,
            "rep":              rep,
            "I_b_uA":           I_b * 1e6  if not np.isnan(I_b) else np.nan,
            "V_a_V":            V_a,
            "V_b_V":            V_b,
            "V_b_corr_V":       V_b_corr,
            "R_sense_live_ohm": R_sense_live,
            "R_c_ohm":          R_c,
            "Temperature_mK":   T,
            "compliance":       int(comp),
            "retried":          int(retried),
            "s2p_file":         s2p_name,
        })

        # Build flags string for console
        flags = []
        if retried:
            flags.append("RETRY")
        if comp:
            if not STOP_ON_COMPLIANCE:
                flags.append("COMPLIANCE")   # note but continue
            else:
                flags.append("*** COMPLIANCE — STOPPING ***")
        flag_str = "  " + " | ".join(flags) if flags else ""

        print(f"  [{count:>3}/{total}] "
              f"{fmt(I_set,1e6,2):<12} {rep:<5} {fmt(I_b,1e6,4):<12} "
              f"{fmt(V_a,1e3,4):<12} {fmt(V_b,1e3,4):<12} "
              f"{fmt(R_sense_live,1,3):<13} {fmt(R_c,1,3):<12} "
              f"{T:<10.1f}{flag_str}")

        # Right or wrong...?
        smu_off()
        # Right or wrong...?

        # ── Compliance handling ───────────────────────────────────────────────
        if comp:
            compliance_count += 1
            if STOP_ON_COMPLIANCE:
                sweep_done = True
                break
            elif compliance_count >= MAX_COMPLIANCE_HITS:
                print(f"\n  Max compliance hits ({MAX_COMPLIANCE_HITS}) reached — stopping sweep.")
                sweep_done = True
                break

        # Turn off between reps within a step, but NOT between steps —
        # keeping output on preserves the current state of the device
        # (avoids resetting hysteretic transitions).
        # Only turn off after the last rep of a step before moving to next I_set.
        if rep < REPEAT_PER_STEP:
            time.sleep(PAUSE_TIME)
        # output stays ON, next iteration will just write the next I_set

    # Between current steps: output stays on, just wait
    if not sweep_done:
        time.sleep(PAUSE_TIME)

# Final shutdown
smu_off()

############################
# SAVE CSV
############################

csv_path = SAVE_DIR / f"{FILE_PREFIX}_RvsI.csv"
fieldnames = ["I_set_A", "rep", "I_b_uA", "V_a_V", "V_b_V", "V_b_corr_V",
              "R_sense_live_ohm", "R_c_ohm", "Temperature_mK",
              "compliance", "retried", "s2p_file"]
with csv_path.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(results)
print(f"\nSaved: {csv_path}")

############################
# PLOTS
############################

I_arr  = np.array([r["I_b_uA"]           for r in results])
Rc_arr = np.array([r["R_c_ohm"]          for r in results])
Va_arr = np.array([r["V_a_V"]            for r in results])
Vb_arr = np.array([r["V_b_corr_V"]       for r in results])
Rs_arr = np.array([r["R_sense_live_ohm"] for r in results])
T_arr  = np.array([r["Temperature_mK"]   for r in results])
comp_arr = np.array([r["compliance"]     for r in results], dtype=bool)

fig1, ax1 = plt.subplots(figsize=(7, 5))
ax1.plot(I_arr, Rc_arr, marker="o", linewidth=1.5, color="royalblue", label="R_c")
# Highlight compliance points
if comp_arr.any():
    ax1.scatter(I_arr[comp_arr], Rc_arr[comp_arr],
                color="red", zorder=5, label="compliance", s=60)
ax1.set_xlabel("I$_b$ [µA]", fontsize=12)
ax1.set_ylabel("R$_c$ [Ω]", fontsize=12)
ax1.set_title(f"DUT Resistance vs Current\n{FILE_PREFIX}", fontsize=12)
ax1.legend(fontsize=10)
ax1.grid(True, linestyle="--", alpha=0.5)
fig1.tight_layout()
fig1.savefig(PLOT_SAVE_DIR / f"{FILE_PREFIX}_Rc_vs_I.png", dpi=150)

fig2, ax2 = plt.subplots(figsize=(7, 5))
ax2.plot(I_arr, Va_arr * 1e3, marker="o", linewidth=1.5,
         color="darkorange", label="V$_a$ — DMM across R$_{sense}$ [mV]")
ax2.plot(I_arr, Vb_arr * 1e3, marker="s", linewidth=1.5,
         color="green", label="V$_b$ corrected — Ch2 loop voltage [mV]", alpha=0.8)
ax2.set_xlabel("I$_b$ [µA]", fontsize=12)
ax2.set_ylabel("Voltage [mV]", fontsize=12)
ax2.set_title(f"V$_a$ and V$_b$ vs Current\n{FILE_PREFIX}", fontsize=12)
ax2.legend(fontsize=10)
ax2.grid(True, linestyle="--", alpha=0.5)
fig2.tight_layout()
fig2.savefig(PLOT_SAVE_DIR / f"{FILE_PREFIX}_voltages.png", dpi=150)

fig3, ax3 = plt.subplots(figsize=(7, 4))
ax3.plot(I_arr[1:], Rs_arr[1:], marker="o", linewidth=1.5, color="purple")
ax3.axhline(R_sense_ohm, linestyle="--", color="gray",
            label=f"R_sense = {R_sense_ohm:.1f} Ω")
ax3.set_xlabel("I$_b$ [µA]", fontsize=12)
ax3.set_ylabel("V$_a$ / I$_b$ [Ω]", fontsize=12)
ax3.set_title("Live R$_{sense}$ check", fontsize=12)
ax3.legend(fontsize=10)
ax3.grid(True, linestyle="--", alpha=0.5)
fig3.tight_layout()
fig3.savefig(PLOT_SAVE_DIR / f"{FILE_PREFIX}_Rsense_check.png", dpi=150)

fig4, ax4 = plt.subplots(figsize=(9, 4))
ax4.plot(I_arr, T_arr, marker=".", linewidth=1.2, color="steelblue")
ax4.set_xlabel("I$_b$ [µA]", fontsize=12)
ax4.set_ylabel("Temperature [mK]", fontsize=12)
ax4.set_title("Temperature during sweep", fontsize=12)
ax4.grid(True, linestyle="--", alpha=0.4)
fig4.tight_layout()
fig4.savefig(PLOT_SAVE_DIR / f"{FILE_PREFIX}_temperature.png", dpi=150)

plt.show()

############################
# CLEANUP
############################

print("\nClosing connections...")
smu_off()
SMU.close()
DMM.close()
if VNA is not None:
    VNA.close()
rm.close()
print("Done.")