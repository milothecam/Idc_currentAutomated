# Idc_currentAutomated
These scripts are used to perform R vs I_DC measurements using a current source. As opposed to a voltage source, the current source will be able to deal with the impedance of the TKIP devices properly as they change their resistance as a function of temperature and current.

Ic_currentSoruce_multimeter_rev3.py performs the measurements. See the diagram below. The script turns on the current source (Ib) and measures voltage across different points of the setup (Va, Vb). The script needs input values for the resistors associated with the measurement setup (R_sense_ohm, R_wiring_ohm).

![title](Images/diagram.png)

Other inputs to the script are the `COMPLIANCE_V` value, which is the voltage protection value for the current source's channel while delivering current. It's by default 30 [V]. It could, however, be a good idea to change it if a different architecture of TKIP is studied: inverted microstrip devices will show less resistance while the device is in normal state (not superconducting), so limiting this voltage can help controlling the measurements between usfeul margins.
The script also needs a list input for the current values to be supplied to the circuit.

# Inputs
```
I_list = np.linspace(0.05e-3, 2e-3, 196).tolist()

R_sense_ohm  = 998 # 1000
R_wiring_ohm = 292.5 # 49.8
COMPLIANCE_V = 30.0
PAUSE_TIME   = 3 # 3
TIMEOUT      = 60000
```

# Toggles/Enables
The script can enable or prevent the instruments to perform actions. Measurements can be repeated (`ENABLE_RETRY = 0 or 1`) in case of a misleading measurement output (NaN/overflow from the multimeter). These "retry" events can be repeated a `REPEAT_PER_STEP` amount of times. Repetitions of these measurements are by default disables - it was seen that the script started performing better since this flag was added but disabled. To be investigated further (also important to point out that this flag was added to the script while measuring the Delft 1b device at 4K, which we now know that it does not show resistive steps at 4 K).

There's also an enable flag for the script to stop or not on `COMPLIANCE` events. By default, the script does not stop in first events and actually admits several compliance events before stopping. This has been seen as the optimal formula for the script to operate, since it can happen that compliance events are pseudo-randomly (or erratically) triggered before the devices are in complete open-circuit behavior. 

VNA measurements can be performed at each current iteration/step or not. If saved, VNA files will use the `FILE_PREFIX` plus the current that was used in their names. The prefix is also used for the `csv` file that contains the measurements' data.

```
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
```

# Lab implementation
Consider the following diagram. This is a lab case in which this script was used. There were two devices in the cryostat being able to be studied with the current source - a device from NIST (#1) and a microstrip TKIP (E). The device from NIST was connected to the RF path of the setup, or the one that connects to the VNA. The microstrip device was connected to the auxiliary DC ports of the cryostat: the flange that leads DC connectors from the MXC to the 300 K stage.
Very important to point out: in the diagram, the current source is connected through dashed lines to two different paths. These connections were not done simultaneously: the current source was connected either to the RF path through the bias tees, or (XOR) to the DC ports of the cryostat, to feed current to another device via DC lines. It's also important to point out that the bias tee used to feed current through the RF path of the setup has to be placed along the Pump line (as opposed to the In line) due to the coupler at the MXC of the cryostat (the coupled port will not be DC continuous).

![title](Images/TKIPwVNAwAuxPorts_Idc2.png)


## About ic_temperature_crosscal.ipynb
The Jupyter Notebook `ic_temperature_crosscal.ipynb` was added to this repository. This script was used for estimating the difference in temperature between two cryostats by means of R vs I_DC measurements performed at both cryostats against the same TKIP sample.
