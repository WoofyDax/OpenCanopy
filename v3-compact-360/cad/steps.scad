// assembly steps, used for the screenshots in the guide.  openscad -D stage=N
include <opencanopy_rev6.scad>
mode = "none";
stage = 1;
module elec_pi()   { color("green") pi_pcb(); color("silver") pi_metal(); color([0.15,0.15,0.15]) { pi_chips(); pi_header(); pi_header_socket(); usbc_plug(); } color("limegreen") mux_pcb(); color("beige") mux_conn(); }
module elec_rest() { color("royalblue") pack_cells(); color("seagreen") trig_stl(); color("tomato") reed_sw(); }
module cams()      { for (a = cam_az) rotate([0,0,a]) { color("darkgreen") cam_pcb(); color("gold") cam_gold(); color("beige") cam_conn(); color([0.1,0.1,0.1]) cam_black(); color("navy") cam_glass(); } }
module capstuff()  { color("darkgreen") pir_pcbs(); color("white") { pir_domes(); hdpe(); } }
module belt()      { color("goldenrod") belt_fpc(); color("crimson") belt_leds(); color([0.1,0.1,0.1]) belt_res(); }
module head()      { color("slategray") camera_hub(); cams(); }
module cap()       { color("dimgray") top_cap(); capstuff(); belt(); }
if (stage == 1) color("dimgray") base_unit();
if (stage == 2) { color("dimgray") base_unit(); elec_pi(); }
if (stage == 3) { color("dimgray") base_unit(); elec_pi(); elec_rest(); }
if (stage == 4) { color("slategray") camera_hub(); translate([0,0,0]) for (a = cam_az) rotate([0,0,a]) translate([16,0,0]) { color("darkgreen") cam_pcb(); color("gold") cam_gold(); color("beige") cam_conn(); color([0.1,0.1,0.1]) cam_black(); color("navy") cam_glass(); } }
if (stage == 5) { head(); translate([0,0,45]) cap(); }
if (stage == 6) { color("dimgray") base_unit(); elec_pi(); elec_rest(); color([0.05,0.05,0.05]) oring_at(-g_depth + oring_cs/2); color("lightblue", 0.35) translate([0,0,40]) tube(); }
if (stage == 7) { color("dimgray") base_unit(); elec_pi(); elec_rest(); color("lightblue", 0.3) tube(); translate([0,0,110]) { head(); cap(); color("white") ffc(); } }
if (stage == 8) { color("dimgray") base_unit(); elec_pi(); elec_rest(); head(); cap(); color("white") ffc(); color("silver") { rods(); nuts(); } color("lightblue", 0.2) tube(); }
