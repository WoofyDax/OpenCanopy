"""Downloads what the renderings need into a folder of your choice (about 130 MB).   python fetch_assets.py ASSETS
KiCad part models: CC BY-SA 4.0 with exception, https://gitlab.com/kicad/libraries/kicad-packages3D.  Forest light: 'Mossy Forest' from Poly Haven, CC0, https://polyhaven.com/a/mossy_forest."""
import os, sys, urllib.request
A = sys.argv[1]; K = "https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master/"
P = dict(wroom="RF_Module/ESP32-S3-WROOM-1", usbc="Connector_USB/USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", fpc24="Connector_FFC-FPC/Hirose_FH12-24S-0.5SH_1x24-1MP_P0.50mm_Horizontal", btn="Button_Switch_SMD/SW_SPST_PTS810", msd="Connector_Card/microSD_HC_Hirose_DM3AT-SF-PEJM5", tant="Capacitor_Tantalum_SMD/CP_EIA-3528-21_Kemet-B", to220="Package_TO_SOT_THT/TO-220-3_Vertical", sot223="Package_TO_SOT_SMD/SOT-223", sot23="Package_TO_SOT_SMD/SOT-23", so16w="Package_SO/SOIC-16W_7.5x10.3mm_P1.27mm", qfn16="Package_DFN_QFN/QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm", led0603="LED_SMD/LED_0603_1608Metric", lga14="Package_LGA/LGA-14_3x5mm_P0.8mm_LayoutBorder1x6y", trim="Potentiometer_SMD/Potentiometer_Bourns_3314G_Vertical",
         r0603="Resistor_SMD/R_0603_1608Metric", r0402="Resistor_SMD/R_0402_1005Metric", r1206="Resistor_SMD/R_1206_3216Metric", c0603="Capacitor_SMD/C_0603_1608Metric", c0805="Capacitor_SMD/C_0805_2012Metric", c0402="Capacitor_SMD/C_0402_1005Metric",
         c1206="Capacitor_SMD/C_1206_3216Metric", sma="Diode_SMD/D_SMA", f1812="Resistor_SMD/R_1812_4532Metric", l4030="Inductor_SMD/L_Sunlord_SWPA4030S", sot235="Package_TO_SOT_SMD/SOT-23-5", hdr6="Connector_PinHeader_2.54mm/PinHeader_1x06_P2.54mm_Vertical", term="TerminalBlock_Phoenix/TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal")
def get(u, f):
    if os.path.exists(f): return
    os.makedirs(os.path.dirname(f), exist_ok=True); print("  ", os.path.basename(f), flush=True); r = urllib.request.Request(u, headers={"User-Agent": "render-script"}); open(f, "wb").write(urllib.request.urlopen(r).read())
for n, p in P.items(): d, m = p.split("/"); get(f"{K}{d}.3dshapes/{m}.step", os.path.join(A, "step", n + ".step"))
get("https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/8k/mossy_forest_8k.hdr", os.path.join(A, "hdri", "mossy_forest_8k.hdr")); print("done; next: convert_components.py and board_art.py")
