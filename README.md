# Idc_currentAutomated
These scripts are used to perform R vs I_DC measurements using a current source. As opposed to a voltage source, the current source will be able to deal with the impedance of the TKIP devices properly as they change their resistance as a function of temperature and current.

Ic_currentSoruce_multimeter_rev3.py performs the measurements. See the diagram below. The script turns on the current source (Ib) and measures voltage across different points of the setup (Va, Vb). The script needs input values for the resistors associated with the measurement setup (R_sense_ohm, R_wiring_ohm).

![title](Images/diagram.png)


```
R_sense_ohm  = 998 # 1000
R_wiring_ohm = 292.5 # 49.8
COMPLIANCE_V = 30.0
PAUSE_TIME   = 3 # 3
TIMEOUT      = 60000
```

lala

```
I_list = np.linspace(0.05e-3, 2e-3, 196).tolist()

FILE_PREFIX  = "NIST1_10K_noVNA_posPart_10uA"
```


![title](Images/TKIPwVNAwAuxPorts_Idc.png)
