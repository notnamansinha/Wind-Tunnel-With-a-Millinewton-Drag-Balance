"""ENR206 R3.1 - Wokwi NTC (B 3950) check: is the T_ntc offset in Wokwi the firmware maths or Wokwi's ADC model?
Data: v_heat_mV read by the firmware (analogReadMilliVolts, 8-sample mean) at known positions of the Wokwi
potentiometer 'heatpot' on GPIO32 (runs T60 and T80, serial_full_R31/run_T60.txt, run_T80.txt; pos 300 also runs A-E).
Assumption: Wokwi's potentiometer is an ideal linear divider on its 3.3 V VCC: V_ideal = 3300 mV x pos / 1023.
The Wokwi NTC module is assumed to be NTC (R25 10k, B from its 'beta' attr) to GND with 10 k to VCC (3.3 V), the same
orientation as the firmware; that assumption is tested by the result.
Run: python ntc_adc_model_check.py   (numpy needed)
"""
import math
import numpy as np
pts = [(0,142),(25,226),(50,310),(100,479),(150,647),(200,816),(300,1153),(400,1489),(500,1826),(600,2163),(700,2500),
       (725,2580),(750,2641),(775,2702),(788,2733),(800,2760),(825,2814),(850,2866),(875,2916),(900,2961),(950,3050),(1000,3133),(1023,3171)]
V = np.array([3300.0*p/1023 for p,_ in pts]); R = np.array([m for _,m in pts], float)
lin = V <= 2260
a, b = np.polyfit(V[lin], R[lin], 1)
res = R[lin] - (a*V[lin]+b)
print(f"linear fit (pos 0..700, V_ideal 0..2258 mV, n={lin.sum()}): reading = {a:.5f} x V_ideal + {b:.2f} mV ; max |resid| {abs(res).max():.2f} mV")
for (p,m),v in zip(pts,V):
    print(f"  pos {p:5d}  V_ideal {v:7.1f}  read {m:5d}  lin-pred {a*v+b:7.1f}  diff {m-(a*v+b):+7.1f}")
def fw(mv):
    if mv < 20 or mv > 3000: return float('nan')
    r = 10000*mv/(3300-mv)
    return 1/(1/298.15 + math.log(r/10000)/3950) - 273.15
def interp(v):
    return float(np.interp(v, V, R))
obs = {0: -6.68, 24: 18.20, 40: 33.93, -40: "NA (run B, flags 0x0210)"}  # firmware T_ntc_C in runs T40, A-E/T60, T80, B
for T in (0,24,40,-40):
    rn = 10000*math.exp(3950*(1/(T+273.15)-1/298.15))
    vi = 3300*rn/(rn+10000)
    rl = a*vi+b; rp = interp(vi)
    print(f"T_set {T:4d} C: R_ntc {rn:8.0f} ohm, V_ideal {vi:7.1f} mV, Wokwi reading lin {rl:7.1f} / table {rp:7.1f} mV -> T_fw lin {fw(rl):7.2f} / table {fw(rp):7.2f} C ; observed {obs[T]} ; ideal-ADC T_fw {fw(vi):.2f}")
