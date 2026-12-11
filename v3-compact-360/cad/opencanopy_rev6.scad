// OpenCanopy rev6 (compact): clear 3-1/2 in OD tube, 3 x Waveshare IMX219-160 IR-CUT + Raspberry Pi 4 B + Arducam 4-port mux.
// THREE printed files: base_unit (base cap + Pi/battery/trigger body), camera_hub (baffle + 3 camera faces), top_cap (cap + IR belt ring).
// Dimensions come from rev6_params.scad (written by rev6_params.py). OpenSCAD 2021.01. NOT built or tested.
include <rev6_params.scad>;
$fn = 120;
mode = "assembly";

module cyl(r, h, z0 = 0) translate([0, 0, z0]) cylinder(r = r, h = h);
module ring(ro, ri, h, z0 = 0) translate([0, 0, z0]) difference() { cylinder(r = ro, h = h); translate([0, 0, -1]) cylinder(r = ri, h = h + 2); }
module bx(x0, x1, y0, y1, z0, z1) translate([x0, y0, z0]) cube([x1 - x0, y1 - y0, z1 - z0]);
module rod_pos() for (a = rod_az) rotate([0, 0, a]) translate([rod_R, 0, 0]) children();
module ear(z0, z1) for (a = rod_az) rotate([0, 0, a]) hull() { translate([rod_R, 0, z0]) cylinder(r = ear_R, h = z1 - z0); translate([cap_R - 8, 0, z0]) cylinder(r = 6, h = z1 - z0); }
nut_dc = nut_af / cos(30);          // hex across corners

// ---- face-seal groove with six stop pads. z0 = the cap face, dir = -1 groove goes down into the base plate, +1 goes up into the top cap
module groove_cut(z0, dir) {
  difference() {
    translate([0, 0, dir < 0 ? z0 - g_depth : z0 - 1]) difference() { cylinder(r = g_out, h = g_depth + 1); translate([0, 0, -1]) cylinder(r = g_in, h = g_depth + 3); }
    for (a = [30 : 60 : 330]) rotate([0, 0, a]) intersection() {                         // stop pads, 8 deg wide, 4.4 mm radial
      translate([0, 0, dir < 0 ? z0 - g_depth - 0.1 : z0 + g_depth - stop_h]) difference() { cylinder(r = 45.4, h = stop_h + 0.1); translate([0, 0, -1]) cylinder(r = 41.0, h = stop_h + 2); }
      translate([0, -3, -500]) cube([100, 6, 1000]);
    }
  }
}

// ================= PRINTED PART 1: base cap + body (prints upright, plate on the bed) =================
module base_plate() difference() {
  union() {
    cyl(cap_R, plate_t, -plate_t);
    ear(-plate_t, 0);
    for (a = strap_az) rotate([0, 0, a]) hull() {                                      // strap tabs
      translate([cap_R - 6, -strap_w / 2 - 3, -plate_t]) cube([2, strap_w + 6, plate_t]);
      for (s = [-1, 1]) translate([cap_R + 8, s * (strap_w / 2), -plate_t]) cylinder(r = 3.4, h = plate_t);
    }
  }
  groove_cut(0, -1);
  rod_pos() { translate([0, 0, -plate_t - 1]) cylinder(d = rod_d, h = plate_t + 2); translate([0, 0, -plate_t - 1]) cylinder(d = nut_dc, h = 1 + nut_depth, $fn = 6); }
  for (a = strap_az) rotate([0, 0, a]) translate([cap_R + 3.0, -strap_w / 2, -plate_t - 1]) cube([4.2, strap_w, plate_t + 2]);   // webbing slot (outside the groove)
  translate([0, 0, -plate_t - 1]) cylinder(d = tripod_d, h = tripod_depth + 1);                    // BLIND 1/4-20 insert hole
  translate([vent_xy[0], vent_xy[1], -plate_t - 1]) {                                              // PolyVent seat
    cylinder(d = vent_hole, h = plate_t + 2);
    cylinder(d = vent_cb_d, h = vent_cb_h + 1);
    translate([0, 0, vent_cb_h + 0.99]) cylinder(d1 = vent_chamfer, d2 = vent_hole, h = (vent_chamfer - vent_hole) / 2 * tan(60));
  }
}
module pi_pos() translate([0, pi_dy, 0]) children();
module body() {
  // back wall behind the Pi: four M2.5 bosses on the Pi's mounting holes, window for the microSD card
  pi_pos() difference() {
    union() {
      bx(-12.0, -10.0, -30.5, 30.5, -1, 77);
      for (y = [-24.5, 24.5], z = [3.5, 61.5]) translate([-10.1, y, pi_z0 + z]) rotate([0, 90, 0]) cylinder(d = 6.0, h = 2.0);
    }
    for (y = [-24.5, 24.5], z = [3.5, 61.5]) translate([-12.5, y, pi_z0 + z]) rotate([0, 90, 0]) cylinder(d = 2.1, h = 6);   // M2.5 pilot, through the wall and 3.5 mm into the boss
    bx(-13, -9, -9, 9, pi_z0 - 3.5, pi_z0 + 15);                                                    // microSD clearance
  }
  // battery cradle
  for (sy = [-1, 1]) bx(11.0, pack_x + pack[0] / 2 + 1.7, sy * (pack[1] / 2 + 0.9) - 0.8, sy * (pack[1] / 2 + 0.9) + 0.8, -1, 40);
  bx(pack_x + pack[0] / 2 + 0.2, pack_x + pack[0] / 2 + 1.7, -pack[1] / 2, pack[1] / 2, -1, 40);
  bx(pack_x - pack[0] / 2, pack_x + pack[0] / 2, -pack[1] / 2, pack[1] / 2, -1, pack_z0);
  // trigger-board edge guides and seat
  for (sy = [-1, 1]) difference() { bx(trig_x - 5, trig_x + 7, sy * 28.8 - 0.9, sy * 28.8 + 0.9, -1, 72); bx(trig_x - 6.6, trig_x + 6.6, sy * 28.4 - 0.5, sy * 28.4 + 0.5, 1, 80); }
  bx(trig_x - 4, trig_x + 4, -28, 28, -1, trig_z0);
  // reed-switch holder against the tube wall
  difference() { bx(-3.2, 3.2, -39.6, -33.4, -1, 58); translate([reed_pos[0], reed_pos[1], reed_pos[2] - 8]) cylinder(d = 3.1, h = 20); }
}
module base_unit() { base_plate(); body(); }

// ================= PRINTED PART 2: camera hub (baffle at the top in the box, prints baffle-down) =================
hub_wall_top = hub_zb + hole_v_top + 3;
module cam_wall() {                                                                    // local frame: +x outward
  difference() {
    union() {
      bx(cam_d - 3.5, cam_d - 1.5, -20.5, 20.5, hub_z0, hub_wall_top);
      for (u = [-hole_u, hole_u], v = [hole_v_top, hole_v_bot]) translate([cam_d - 1.6, u, hub_zb + v]) rotate([0, 90, 0]) cylinder(d = 4.2, h = 1.6);
      for (u = [-13, 13]) bx(cam_d - 3.5, cam_d - 1.5, u - 1.5, u + 1.5, hub_wall_top - 0.01, baffle_z0 + 0.01);   // columns up to the baffle, outside the ribbon path
    }
    for (u = [-hole_u, hole_u], v = [hole_v_top, hole_v_bot]) translate([cam_d - 8, u, hub_zb + v]) rotate([0, 90, 0]) cylinder(d = 1.7, h = 12);   // M2 self-tap
    bx(cam_d - 6, cam_d + 1, -11.8, 11.8, hub_zb - 7, hub_zb + 3);                      // clearance behind the sensor and the two lens-holder screws
  }
}
module camera_hub() difference() {
  union() {
    for (a = cam_az) rotate([0, 0, a]) cam_wall();
    ring(baffle_R, 0.01, baffle_t, baffle_z0);
  }
  translate([0, 0, baffle_z0 - 1]) cylinder(r = 9.5, h = baffle_t + 2);                 // ribbons go down through here
  for (a = cam_az) rotate([0, 0, a + 78]) translate([31, 0, baffle_z0 - 1]) cylinder(d = 8, h = baffle_t + 2);      // wires from the PIRs and the IR belt
  for (a = [60, 180, 300]) rotate([0, 0, a]) translate([35.2, 0, baffle_z0 - 1]) cylinder(d = 3.4, h = baffle_t + 2);   // M3 screws up into the belt ring lugs
}

// ================= PRINTED PART 3: top cap + IR belt ring (prints cap-down) =================
module top_cap() difference() {
  union() {
    ring(cap_R, R_in, top_h, z_c);
    cyl(cap_R, top_plate, z_top - top_plate);
    ear(z_top - 6, z_top);
    ring(belt_r, belt_r - 1.8, z_c - baffle_z1 + 0.02, baffle_z1);                      // IR belt former, hangs down to the baffle
    for (a = [60, 180, 300]) rotate([0, 0, a]) intersection() {                         // lugs for the M3 screws
      translate([35.2, 0, baffle_z1]) cylinder(r = 3.0, h = z_c - baffle_z1 + 0.02);
      translate([0, 0, 0]) cylinder(r = belt_r - 0.5, h = 500);
    }
    for (a = pir_az) rotate([0, 0, a]) for (s = [-1, 1]) bx(R_in - 1.6, R_in + 0.2, s * 5.6 - (s > 0 ? 0 : 1.2) , s * 5.6 + (s > 0 ? 1.2 : 0), pir_z - 4.4, pir_z + 4.4);   // PIR board guides
  }
  for (a = [60, 180, 300]) rotate([0, 0, a]) translate([35.2, 0, baffle_z1 - 1]) cylinder(d = 2.6, h = 9);   // pilot holes for M3
  bx(belt_r - 6, belt_r + 3, -2.75, 2.75, baffle_z1 - 1, baffle_z1 + 10);               // slot for the belt wires
  groove_cut(z_c, 1);
  for (a = pir_az) rotate([0, 0, a]) {
    translate([R_in - 2.0, 0, pir_z]) rotate([0, 90, 0]) cylinder(d = win_bore, h = cap_R - R_in + 3);                // lens bore
    translate([cap_R - win_depth, 0, pir_z]) rotate([0, 90, 0]) cylinder(d = win_d, h = 6);                             // HDPE window recess
  }
  rod_pos() { translate([0, 0, z_c - 1]) cylinder(d = rod_d, h = top_h + 2); translate([0, 0, z_top - nut_depth]) cylinder(d = nut_dc, h = nut_depth + 1, $fn = 6); }
}

// ---- parts as exported for printing ----
module print_base() base_unit();
module print_hub() camera_hub();
module print_top() top_cap();

// fit gauge for the camera's four corner holes: prints flat in a few minutes
module hole_gauge() { vm = (hole_v_top + hole_v_bot) / 2;
  difference() {
    bx(-hole_u - 2.5, hole_u + 2.5, vm - (hole_v_top - vm) - 2.5, hole_v_top + 2.5, 0, 1.6);
    for (u = [-9.9, 9.9]) translate([u, -4, -1]) cylinder(d = 5.5, h = 4);
    bx(-6, 6, vm - 4, vm + 4, -1, 3);
  }
  for (u = [-hole_u, hole_u], v = [hole_v_top, hole_v_bot]) translate([u, v, 1.59]) cylinder(d = 1.7, h = 2.6);
}

// ================= BOUGHT PARTS (visual + occluder models) =================
module cam_pcb() {
  difference() { bx(cam_d, cam_d + cam_pcb_t, -cam_w / 2, cam_w / 2, hub_zb - cam_h / 2, hub_zb + cam_h / 2);
    for (u = [-hole_u, hole_u], v = [hole_v_top, hole_v_bot]) translate([cam_d - 1, u, hub_zb + v]) rotate([0, 90, 0]) cylinder(d = 2.2, h = 4); }
  for (u = [-9.9, 9.9]) translate([cam_d - 1.45, u, hub_zb - 4]) rotate([0, 90, 0]) cylinder(d = 3.0, h = 1.46); }
module cam_gold() { for (u = [-hole_u, hole_u], v = [hole_v_top, hole_v_bot]) translate([cam_d + cam_pcb_t, u, hub_zb + v]) rotate([0, 90, 0]) difference() { cylinder(d = 4.0, h = 0.15); translate([0, 0, -1]) cylinder(d = 2.2, h = 3); } }
module cam_conn() { bx(cam_d + cam_pcb_t, cam_d + cam_pcb_t + 2.8, -10.5, 10.5, hub_zb + cam_h / 2 - 5.5, hub_zb + cam_h / 2 - 1.5); }
module cam_black() {
  hull() for (dz = [-ircut_h / 2 + ircut_w / 2, ircut_h / 2 - ircut_w / 2 - 3]) translate([cam_d + cam_pcb_t, 0.6, hub_zb - 3.5 + dz]) rotate([0, 90, 0]) cylinder(d = ircut_w, h = ircut_depth - cam_pcb_t);
  translate([cam_d + ircut_depth - 0.01, lens_u, cam_z]) rotate([0, 90, 0]) cylinder(d = lens_d + 2, h = 3);
  translate([cam_d + ircut_depth + 2.9, lens_u, cam_z]) rotate([0, 90, 0]) difference() { cylinder(d = lens_d, h = lens_tip - ircut_depth - 2.9); translate([0, 0, lens_tip - ircut_depth - 5]) cylinder(d1 = 7, d2 = 11.5, h = 2.2); }
}
module cam_glass() translate([cam_d + lens_tip - 2.2, lens_u, cam_z]) rotate([0, 90, 0]) intersection() { cylinder(d = 8, h = 3); translate([0, 0, -2.6]) sphere(d = 10, $fn = 48); }
module camera() { cam_pcb(); cam_gold(); cam_conn(); cam_black(); cam_glass(); }
module cameras_black() for (a = cam_az) rotate([0, 0, a]) cam_black();
module cameras_pcb() for (a = cam_az) rotate([0, 0, a]) cam_pcb();
module cameras_gold() for (a = cam_az) rotate([0, 0, a]) cam_gold();
module cameras_conn() for (a = cam_az) rotate([0, 0, a]) cam_conn();
module cameras_glass() for (a = cam_az) rotate([0, 0, a]) cam_glass();

// Raspberry Pi 4 B: PCB plane normal to x, parts toward +x, USB/Ethernet end up, GPIO header on the -y side, USB-C on +y (everything shifted by pi_dy in y)
pi_pcb_x = -8.0;
module pi_pcb() pi_pos() difference() { bx(pi_pcb_x, pi_pcb_x + 1.4, -28, 28, pi_z0, pi_z0 + 85);
  for (y = [-24.5, 24.5], z = [3.5, 61.5]) translate([pi_pcb_x - 1, y, pi_z0 + z]) rotate([0, 90, 0]) cylinder(d = 2.7, h = 4); }
module pi_metal() pi_pos() { x = pi_pcb_x + 1.4;
  bx(x, x + 13.5, 8, 21, pi_z0 + 70.5, pi_z0 + 88);
  bx(x, x + 13.5, -9.5, 3.5, pi_z0 + 70.5, pi_z0 + 88);
  bx(x, x + 13.5, -27, -11, pi_z0 + 67, pi_z0 + 88);
  bx(x, x + 3.2, 21.5, 29, pi_z0 + 6.7, pi_z0 + 15.7);
  for (z = [24, 37.5]) bx(x, x + 3.0, 22, 29, pi_z0 + z, pi_z0 + z + 7);
  bx(pi_pcb_x - 1.6, pi_pcb_x, -6, 6, pi_z0 - 2.4, pi_z0 + 13);
}
module pi_chips() pi_pos() { x = pi_pcb_x + 1.4; bx(x, x + 2.4, -9, 6, pi_z0 + 22, pi_z0 + 37); bx(x, x + 1.2, -7, 5, pi_z0 + 43, pi_z0 + 55); }
module pi_header() pi_pos() { x = pi_pcb_x + 1.4; bx(x, x + 2.5, -27, -22, pi_z0 + 7, pi_z0 + 58);
  for (i = [13 : 19], j = [0, 1]) bx(x + 2.5, x + 8.5, -26.1 + j * 2.54, -25.46 + j * 2.54, pi_z0 + 8.4 + i * 2.54, pi_z0 + 9.04 + i * 2.54); }
module pi_header_socket() pi_pos() { x = pi_pcb_x + 1.4; bx(x + 2.5, x + 11.0, -27, -22, pi_z0 + 7, pi_z0 + 40.5); }
mux_x = pi_pcb_x + 1.4 + 11.0;
module mux_pcb() pi_pos() bx(mux_x, mux_x + 1.6, -27, 25, pi_z0 + 5, pi_z0 + 45);
module mux_conn() pi_pos() { for (y = [-19, 3]) bx(mux_x + 1.6, mux_x + 4.4, y, y + 20, pi_z0 + 38, pi_z0 + 43.5);
  bx(mux_x - 2.8, mux_x, -3, 17, pi_z0 + 38, pi_z0 + 43.5); bx(mux_x + 1.6, mux_x + 4.4, -8, 12, pi_z0 + 6, pi_z0 + 11.5); }
module pi_all() { pi_pcb(); pi_metal(); pi_chips(); pi_header(); pi_header_socket(); mux_pcb(); mux_conn(); }
module usbc_plug() bx(usbc_pos[0] - 3, usbc_pos[0] + 3, pi_dy + 29.2, usbc_pos[1] + 6, usbc_pos[2] - 5.5, usbc_pos[2] + 5.5);

module ribbon(p, w = 16, t = 0.35, a = 0) for (i = [0 : len(p) - 2]) hull() { translate(p[i]) rotate([0, 0, a]) cube([t, w, t], center = true); translate(p[i + 1]) rotate([0, 0, a]) cube([t, w, t], center = true); }
module ffc() {
  zt = hub_zb + cam_h / 2 - 1.5;
  for (i = [0 : 2]) { a = cam_az[i];
    rotate([0, 0, a]) ribbon([[cam_d + 2.6, 0, zt], [cam_d + 2.2, 0, zt + 3.5], [cam_d - 1, 0, zt + 5], [cam_d - 5, 0, zt + 4], [cam_d - 8, 0, zt]]);
    ey = [-9, 13, 7][i] + pi_dy; ex = [mux_x + 3.4, mux_x + 3.4, mux_x - 1.8][i];
    p0 = [(cam_d - 8) * cos(a), (cam_d - 8) * sin(a), zt]; s = [7.6 + 0.9 * i, 0, hub_z0 + 12];
    ribbon([p0, s], a = a * 0.5);
    ribbon([s, [s[0], 0, hub_z0 - 1], [9.0, ey * 0.4, 92], [9.4, ey, 72], [ex + 1.5, ey, 66], [ex, ey, pi_z0 + 43.5]]);
  }
  ribbon([[mux_x + 3.4, 2 + pi_dy, pi_z0 + 6], [mux_x + 3.6, 6 + pi_dy, pi_z0 + 2], [3, 14 + pi_dy, pi_z0 + 3], [-3, 14 + pi_dy, pi_z0 + 20], [pi_pcb_x + 3, 12 + pi_dy, pi_z0 + 47]], 14);
}

module pack_cells() for (y = [-9.4, 9.4]) translate([pack_x, y, pack_z0 + 0.5]) cylinder(d = 18.4, h = 68);
module trig_stl() multmatrix([[0,0,1,trig_x - 4.17],[1,0,0,-28],[0,1,0,trig_z0 + 63.3],[0,0,0,1]]) import("trigger_board_model.stl");
belt_z0 = baffle_z1 + 0.2;
module belt_fpc() difference() { ring(belt_r + 0.2, belt_r, belt_h, belt_z0); bx(belt_r - 4, belt_r + 3, -2.75, 2.75, belt_z0 - 1, belt_z0 + 40); }
module belt_leds() for (k = [0 : 8], o = [9, 16.5]) rotate([0, 0, 3 + (12 + 25.5 * k + o) / (belt_r + 0.2) * 57.2958]) bx(belt_r + 0.2, belt_r + 1.0, -1.4, 1.4, belt_z0 + belt_h / 2 - 1.75, belt_z0 + belt_h / 2 + 1.75);
module belt_res() for (k = [0 : 8]) rotate([0, 0, 3 + (12 + 25.5 * k) / (belt_r + 0.2) * 57.2958]) bx(belt_r + 0.2, belt_r + 0.8, -3.15, 3.15, belt_z0 + belt_h / 2 - 1.6, belt_z0 + belt_h / 2 + 1.6);
pir_xf = cap_R - win_depth - 0.3 - pir_lens_h;
module pir_pcbs() for (a = pir_az) rotate([0, 0, a]) bx(pir_xf - pir_pcb[0], pir_xf, -pir_pcb[1] / 2, pir_pcb[1] / 2, pir_z - pir_pcb[2] / 2, pir_z + pir_pcb[2] / 2);
module pir_domes() for (a = pir_az) rotate([0, 0, a]) translate([pir_xf, 0, pir_z]) rotate([0, 90, 0]) { cylinder(d = pir_lens_d, h = pir_lens_h - pir_lens_d / 2); translate([0, 0, pir_lens_h - pir_lens_d / 2]) sphere(d = pir_lens_d, $fn = 40); }
module hdpe() for (a = pir_az) rotate([0, 0, a]) translate([cap_R - win_depth + 0.05, 0, pir_z]) rotate([0, 90, 0]) cylinder(d = win_d - 0.4, h = 1.0);
module oring_at(z) translate([0, 0, z]) rotate_extrude() translate([(g_in + g_out) / 2, 0]) circle(d = oring_cs, $fn = 24);
module oring_pair() { oring_at(-g_depth + oring_cs / 2); oring_at(z_c + g_depth - oring_cs / 2); }
module rods() rod_pos() translate([0, 0, -plate_t + 0.4]) cylinder(d = 3, h = H_total - 0.8);
module nuts() rod_pos() { translate([0, 0, -plate_t + 0.2]) cylinder(d = nut_dc, h = 2.4, $fn = 6); translate([0, 0, z_top - 2.6]) cylinder(d = nut_dc, h = 2.4, $fn = 6); }
module screws_m3() for (a = [60, 180, 300]) rotate([0, 0, a]) translate([35.2, 0, baffle_z0 - 1.0]) cylinder(d = 3, h = 12);
module reed_sw() translate([reed_pos[0], reed_pos[1], reed_pos[2] - 7]) cylinder(d = reed[0], h = reed[2]);
module vent() translate([vent_xy[0], vent_xy[1], -plate_t + vent_cb_h]) {
  translate([0, 0, -vent_head_h]) cylinder(d = vent_head_d, h = vent_head_h); cylinder(d = 12, h = vent_thread);
  translate([0, 0, plate_t - vent_cb_h]) difference() { cylinder(d = 18.5, h = 4, $fn = 6); translate([0, 0, -1]) cylinder(d = 11.9, h = 6); }
}
module tube() translate([0, 0, z_tube0]) ring(R_to, R_ti, tube_L);

module electronics() { camera_all(); pi_all(); usbc_plug(); ffc(); pack_cells(); trig_stl(); belt_fpc(); belt_leds(); belt_res(); pir_pcbs(); pir_domes(); reed_sw(); }
module camera_all() for (a = cam_az) rotate([0, 0, a]) camera();
module printed() { base_unit(); camera_hub(); top_cap(); }
module occ_nocam() { printed(); pi_all(); usbc_plug(); pack_cells(); belt_fpc(); belt_leds(); belt_res(); pir_pcbs(); ffc(); rods(); }

module colored_printed() { color("dimgray") { base_unit(); top_cap(); } color("slategray") camera_hub(); }
module colored_elec() {
  color("darkgreen") cameras_pcb(); color("gold") cameras_gold(); color("beige") cameras_conn(); color([0.09, 0.09, 0.09]) cameras_black(); color("navy") cameras_glass();
  color("green") pi_pcb(); color("silver") pi_metal(); color([0.1, 0.1, 0.1]) { pi_chips(); pi_header(); pi_header_socket(); usbc_plug(); belt_res(); } color("limegreen") mux_pcb(); color("beige") mux_conn();
  color("white") ffc(); color("royalblue") pack_cells(); color("seagreen") trig_stl(); color("goldenrod") belt_fpc(); color("crimson") belt_leds();
  color("darkgreen") pir_pcbs(); color("white") { pir_domes(); hdpe(); } color("tomato") reed_sw(); color([0.05, 0.05, 0.05]) oring_pair(); color("silver") { rods(); nuts(); screws_m3(); }
}

if (mode == "base_unit") base_unit();
else if (mode == "base_plate") base_plate();
else if (mode == "body") body();
else if (mode == "camera_hub") camera_hub();
else if (mode == "top_cap") top_cap();
else if (mode == "hole_gauge") hole_gauge();
else if (mode == "occ_nocam") occ_nocam();
else if (mode == "occ_cam0") camera();
else if (mode == "occ_cam1") rotate([0, 0, 120]) camera();
else if (mode == "occ_cam2") rotate([0, 0, 240]) camera();
else if (mode == "g_base") base_unit();
else if (mode == "g_hub") camera_hub();
else if (mode == "g_top") top_cap();
else if (mode == "g_tube") tube();
else if (mode == "g_campcb") cameras_pcb();
else if (mode == "g_gold") cameras_gold();
else if (mode == "g_conn") { cameras_conn(); mux_conn(); }
else if (mode == "g_camblk") cameras_black();
else if (mode == "g_glass") cameras_glass();
else if (mode == "g_pipcb") pi_pcb();
else if (mode == "g_metal") pi_metal();
else if (mode == "g_chips") { pi_chips(); pi_header(); pi_header_socket(); usbc_plug(); belt_res(); }
else if (mode == "g_mux") mux_pcb();
else if (mode == "g_ffc") ffc();
else if (mode == "g_cells") pack_cells();
else if (mode == "g_trig") trig_stl();
else if (mode == "g_belt") belt_fpc();
else if (mode == "g_leds") belt_leds();
else if (mode == "g_pir") pir_pcbs();
else if (mode == "g_white") { pir_domes(); hdpe(); }
else if (mode == "g_reed") reed_sw();
else if (mode == "g_oring") oring_pair();
else if (mode == "g_screw") { rods(); nuts(); screws_m3(); }
else if (mode == "g_vent") vent();
else if (mode == "cutaway") difference() { union() { colored_printed(); color("lightcyan") tube(); colored_elec(); } rotate([0, 0, 15]) bx(0, 200, -200, 0, -50, 400); }
else if (mode == "exploded") { color("dimgray") base_unit(); color("lightcyan") translate([0, 0, 50]) tube(); translate([0, 0, 190]) { color("slategray") camera_hub(); colored_elec(); } color("dimgray") translate([0, 0, 300]) top_cap(); }
else if (mode == "assembly") { colored_printed(); colored_elec(); color("lightcyan", 0.1) tube(); }
