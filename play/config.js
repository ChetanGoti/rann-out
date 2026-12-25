// Every tuning value lives here, each with value, min, max and step. The game reads them live
// through tune.<name> (index.html).
window.CONFIG = {
  seed: 1, // every gameplay random call reads rng(), seeded from this (or ?seed= in the address)
  volume: { value: 0.5, min: 0, max: 1, step: 0.05 },
  // Loudness of single things: the horns of the Namkeen jeeps in the free run (in the story they are 0.30), all water sounds, the songs of the free run, and the rumble of the gang's engines.
  free_horn: { value: 0.035, min: 0, max: 0.4, step: 0.005 }, water_volume: { value: 0.4, min: 0, max: 1.5, step: 0.05 }, free_music: { value: 1.15, min: 0, max: 2, step: 0.05 }, gang_engine: { value: 0.3, min: 0, max: 1, step: 0.02 },
  time_of_day: { value: 0.78, min: 0, max: 1, step: 0.01 }, // 0 early gold, 1 last light

  // Feel 1: light and slidey. Feel 2: heavy and planted. Metres, seconds, radians.
  a_top_speed: { value: 38, min: 20, max: 60, step: 1 }, a_push: { value: 13.5, min: 5, max: 25, step: 0.5 }, a_brake: { value: 24, min: 8, max: 45, step: 1 },
  a_turn: { value: 2.9, min: 1, max: 5, step: 0.1 }, a_turn_fade: { value: 0.036, min: 0, max: 0.15, step: 0.002 }, a_turn_in: { value: 7.5, min: 1, max: 15, step: 0.5 }, a_steer_speed: { value: 9, min: 2, max: 20, step: 0.5 },
  a_grip: { value: 4.2, min: 0.5, max: 12, step: 0.1 }, a_slide_grip: { value: 1.15, min: 0.1, max: 6, step: 0.05 }, a_slide_turn: { value: 1.55, min: 1, max: 3, step: 0.05 }, a_slide_brake: { value: 5, min: 0, max: 20, step: 0.5 }, a_slide_carry: { value: 0.42, min: 0, max: 1, step: 0.02 },
  a_slide_angle: { value: 0.72, min: 0.2, max: 1.5, step: 0.02 },
  a_drag: { value: 0.05, min: 0, max: 0.4, step: 0.01 }, a_body_spring: { value: 78, min: 20, max: 200, step: 2 }, a_body_damp: { value: 8.5, min: 2, max: 30, step: 0.5 }, a_body_lean: { value: 1.0, min: 0, max: 2.5, step: 0.05 }, a_bumps: { value: 1, min: 0, max: 3, step: 0.1 },
  b_top_speed: { value: 34, min: 20, max: 60, step: 1 }, b_push: { value: 8.2, min: 5, max: 25, step: 0.1 }, b_brake: { value: 14, min: 8, max: 45, step: 1 },
  b_turn: { value: 2.2, min: 1, max: 5, step: 0.1 }, b_turn_fade: { value: 0.052, min: 0, max: 0.15, step: 0.002 }, b_turn_in: { value: 3.6, min: 1, max: 15, step: 0.2 }, b_steer_speed: { value: 4.5, min: 2, max: 20, step: 0.5 },
  b_grip: { value: 7.5, min: 0.5, max: 12, step: 0.1 }, b_slide_grip: { value: 2.0, min: 0.1, max: 6, step: 0.05 }, b_slide_turn: { value: 1.35, min: 1, max: 3, step: 0.05 }, b_slide_brake: { value: 8, min: 0, max: 20, step: 0.5 }, b_slide_carry: { value: 0.2, min: 0, max: 1, step: 0.02 },
  b_slide_angle: { value: 0.5, min: 0.2, max: 1.5, step: 0.02 },
  b_drag: { value: 0.06, min: 0, max: 0.4, step: 0.01 }, b_body_spring: { value: 44, min: 20, max: 200, step: 2 }, b_body_damp: { value: 5.5, min: 2, max: 30, step: 0.5 }, b_body_lean: { value: 1.7, min: 0, max: 2.5, step: 0.05 }, b_bumps: { value: 1.5, min: 0, max: 3, step: 0.1 },

  // Camera: metres behind and above the truck for each view, how far ahead it looks, and how it widens with speed.
  cam_near_back: { value: 7.6, min: 4, max: 14, step: 0.1 }, cam_near_up: { value: 3.35, min: 1, max: 8, step: 0.05 }, cam_normal_back: { value: 9.8, min: 5, max: 18, step: 0.1 }, cam_normal_up: { value: 4.4, min: 1, max: 9, step: 0.05 },
  cam_far_back: { value: 14, min: 6, max: 26, step: 0.2 }, cam_far_up: { value: 6.2, min: 2, max: 14, step: 0.1 }, cam_ahead: { value: 17, min: 4, max: 40, step: 0.5 }, cam_lean: { value: 3.2, min: 0, max: 10, step: 0.1 },
  cam_fov: { value: 55, min: 40, max: 80, step: 1 }, cam_rush: { value: 13, min: 0, max: 30, step: 1 }, cam_turn: { value: 4.4, min: 1, max: 12, step: 0.1 },

  // Wreck: the slowest hit that wrecks the truck (m/s), how slow time gets, and for how long (seconds you feel).
  wreck_speed: { value: 6, min: 2, max: 20, step: 0.5 }, wreck_slow: { value: 0.2, min: 0.05, max: 1, step: 0.01 }, wreck_slow_time: { value: 1.7, min: 0, max: 5, step: 0.1 },

  // The run. Seconds, metres, metres a second.
  daylight: { value: 235, min: 60, max: 600, step: 5 }, day_bonus: { value: 8, min: 0, max: 60, step: 1 }, day_least: { value: 80, min: 10, max: 300, step: 5 }, combo_time: { value: 4.5, min: 1, max: 12, step: 0.5 },
  show_drive: { value: 0.016, min: 0, max: 0.2, step: 0.002 }, show_slide: { value: 0.036, min: 0, max: 0.3, step: 0.002 }, // how fast the first clip fills, per second
  lelo_time: { value: 3.6, min: 0.5, max: 12, step: 0.1 }, didi_time: { value: 0.55, min: 0.1, max: 4, step: 0.05 }, thepla_time: { value: 5, min: 1, max: 20, step: 0.5 }, tow_length: { value: 38, min: 5, max: 120, step: 1 },

  // The Namkeen Gang: how far they notice you, and what makes it further. see_speed is how fast the warning fills.
  clear_view: { value: 3.4, min: 0, max: 6, step: 0.2 }, // metres kept clear of friends' trucks beside your line of sight
  see_base: { value: 74, min: 20, max: 300, step: 2 }, see_friend: { value: 9, min: 0, max: 60, step: 1 }, see_dust: { value: 26, min: 0, max: 150, step: 2 }, see_film: { value: 26, min: 0, max: 150, step: 2 }, see_speed: { value: 0.75, min: 0.1, max: 4, step: 0.05 }, jeep_speed: { value: 34, min: 10, max: 50, step: 0.5 },
  calm_time: { value: 13, min: 2, max: 90, step: 1 }, chase_time: { value: 13, min: 3, max: 90, step: 1 }, scare_time: { value: 5, min: 0.5, max: 12, step: 0.1 }, ram_push: { value: 5, min: 0, max: 20, step: 0.5 }, shove_speed: { value: 4, min: 1, max: 20, step: 0.5 }, // how long they keep up, how long until a friend panics, how hard they ram, how hard you must hit to spin one

  // Getting away: how far is far enough, how many seconds they look before they give up, and how fast they box you in (per second, two jeeps close).
  lose_reach: { value: 95, min: 30, max: 400, step: 5 }, lose_time: { value: 1.8, min: 0.3, max: 8, step: 0.1 }, box_speed: { value: 0.36, min: 0.05, max: 1.5, step: 0.01 }, tire_out: { value: 0.012, min: 0, max: 0.1, step: 0.002 }, rest_time: { value: 14, min: 0, max: 60, step: 1 }, // how much slower a tired jeep gets every second, and how long it rests after it gives up

  // The drift counter: when a slide counts, what it pays, when the multiplier grows (seconds), and how long a chain waits for the next slide.
  drift_slip: { value: 2.6, min: 0.5, max: 8, step: 0.1 }, drift_speed: { value: 8, min: 2, max: 25, step: 0.5 }, drift_pay: { value: 260, min: 0, max: 2000, step: 10 }, drift_gap: { value: 1.15, min: 0.1, max: 4, step: 0.05 }, drift_x2: { value: 1.4, min: 0.3, max: 10, step: 0.1 }, drift_x3: { value: 3.2, min: 0.5, max: 15, step: 0.1 }, drift_x4: { value: 5.6, min: 1, max: 20, step: 0.1 }, drift_x5: { value: 8.5, min: 2, max: 30, step: 0.1 }, drift_refill: { value: 0.05, min: 0, max: 0.3, step: 0.01 }, // powers won back per second of banked drift

  // The magnet at a friend: how close it parks you, from how far it pulls, how hard it steers and brakes. And the room friends keep from you.
  snap_reach: { value: 11, min: 4, max: 30, step: 0.5 }, snap_pull: { value: 44, min: 0, max: 120, step: 1 }, snap_turn: { value: 1.5, min: 0, max: 6, step: 0.1 }, snap_brake: { value: 17, min: 4, max: 60, step: 1 }, friend_room: { value: 7, min: 3, max: 20, step: 0.5 },

  // Mithi Ben's choice. Drone up: every view counts this much more. Drone down: how much less far the jeeps see.
  live_views: { value: 2, min: 1, max: 5, step: 0.1 }, box_sight: { value: 0.62, min: 0.2, max: 1, step: 0.02 },

  // Free run: how many trucks drive with you, how fast the pack goes, how far it spreads.
  free_trucks: { value: 24, min: 4, max: 24, step: 1 }, free_wide: { value: 34, min: 12, max: 90, step: 1 }, free_long: { value: 74, min: 20, max: 200, step: 2 },
  pack_dust: { value: 0.42, min: 0, max: 1.5, step: 0.02 }, // how much dust the gang raises in the free run (1 = as much as in the story)
  form_time: { value: 13, min: 3, max: 40, step: 1 }, wild_side: { value: 46, min: 20, max: 120, step: 2 }, wild_dodge: { value: 9, min: 0, max: 20, step: 0.5 }, // seconds the gang holds a shape after your horn; metres the animals stay to the side of your line; how fast wild asses jump aside (m/s)

  // Jumps: how many ramps are kept ahead, the most lift one can give (m/s), how much of your climb you keep, and how fast the wheel turns you in the air.
  ramp_count: { value: 16, min: 2, max: 24, step: 1 }, ramp_big: { value: 1.6, min: 1, max: 2.4, step: 0.1 }, /* every fourth ramp is this many times bigger */ ramp_lift: { value: 15, min: 3, max: 24, step: 0.5 }, ramp_kick: { value: 1.5, min: 0.4, max: 2, step: 0.05 }, air_turn: { value: 6.2, min: 0, max: 14, step: 0.2 },

  // Nitro: seconds in a full tank, how strong, how much faster; how fast it fills by itself, from a slide, and from rewards; the story fills it slower; push in the air (m/s2); how much the view widens.
  nitro_time: { value: 4, min: 1, max: 15, step: 0.5 }, nitro_push: { value: 2.8, min: 1, max: 6, step: 0.1 }, nitro_top: { value: 1.42, min: 1, max: 2.5, step: 0.02 }, nitro_fill: { value: 0.045, min: 0, max: 0.5, step: 0.005 }, nitro_drift: { value: 0.045, min: 0, max: 0.3, step: 0.005 }, nitro_reward: { value: 1, min: 0, max: 4, step: 0.1 }, nitro_story: { value: 0.6, min: 0, max: 2, step: 0.05 }, nitro_air: { value: 7, min: 0, max: 30, step: 0.5 }, nitro_view: { value: 10, min: 0, max: 30, step: 1 },

  // What you can drive in the free run. Each number multiplies the feel you chose; the Oont is 1. And how much further back and up the camera stands behind a lorry.
  ride_lelo_top: { value: 0.98, min: 0.5, max: 1.5, step: 0.02 }, ride_lelo_push: { value: 1, min: 0.3, max: 2, step: 0.05 }, ride_lelo_turn: { value: 1.2, min: 0.4, max: 1.6, step: 0.05 }, ride_lelo_grip: { value: 0.95, min: 0.4, max: 2, step: 0.05 },
  ride_didi_top: { value: 0.96, min: 0.5, max: 1.5, step: 0.02 }, ride_didi_push: { value: 1.35, min: 0.3, max: 2, step: 0.05 }, ride_didi_turn: { value: 1.05, min: 0.4, max: 1.6, step: 0.05 }, ride_didi_grip: { value: 0.9, min: 0.4, max: 2, step: 0.05 },
  ride_thepla_top: { value: 1, min: 0.5, max: 1.5, step: 0.02 }, ride_thepla_push: { value: 1, min: 0.3, max: 2, step: 0.05 }, ride_thepla_turn: { value: 1, min: 0.4, max: 1.6, step: 0.05 }, ride_thepla_grip: { value: 1.45, min: 0.4, max: 2, step: 0.05 },
  ride_dj_top: { value: 1, min: 0.5, max: 1.5, step: 0.02 }, ride_dj_push: { value: 1.05, min: 0.3, max: 2, step: 0.05 }, ride_dj_turn: { value: 0.88, min: 0.4, max: 1.6, step: 0.05 }, ride_dj_grip: { value: 0.65, min: 0.4, max: 2, step: 0.05 },
  ride_tank_top: { value: 1.14, min: 0.5, max: 1.5, step: 0.02 }, ride_tank_push: { value: 0.8, min: 0.3, max: 2, step: 0.05 }, ride_tank_turn: { value: 0.92, min: 0.4, max: 1.6, step: 0.05 }, ride_tank_grip: { value: 1.1, min: 0.4, max: 2, step: 0.05 },
  ride_lorry_top: { value: 0.86, min: 0.5, max: 1.5, step: 0.02 }, ride_lorry_push: { value: 0.7, min: 0.3, max: 2, step: 0.05 }, ride_lorry_turn: { value: 0.72, min: 0.4, max: 1.6, step: 0.05 }, ride_lorry_grip: { value: 0.9, min: 0.4, max: 2, step: 0.05 },
  ride_djlorry_top: { value: 0.84, min: 0.5, max: 1.5, step: 0.02 }, ride_djlorry_push: { value: 0.65, min: 0.3, max: 2, step: 0.05 }, ride_djlorry_turn: { value: 0.66, min: 0.4, max: 1.6, step: 0.05 }, ride_djlorry_grip: { value: 0.85, min: 0.4, max: 2, step: 0.05 },
  cam_lorry_back: { value: 1.75, min: 1, max: 3, step: 0.05 }, cam_lorry_up: { value: 2.3, min: 1, max: 4, step: 0.05 },

  // Party: how long a Drop lasts (seconds), how fast good driving fills it, what cheers are worth during it, and how bright the light on the DJ lorry is. look_turn: how far the camera turns when you drag.
  party_drop: { value: 12, min: 3, max: 40, step: 1 }, party_fill: { value: 1, min: 0.2, max: 4, step: 0.1 }, party_pay: { value: 2, min: 1, max: 5, step: 0.5 }, party_stage: { value: 150, min: 0, max: 500, step: 10 }, look_turn: { value: 0.0062, min: 0.001, max: 0.02, step: 0.0002 },

  // Powers: how long, how strong, and how many seconds before you can use them again (Thepla Bhai's snacks shorten the wait).
  chai_time: { value: 3.2, min: 0.5, max: 10, step: 0.1 }, chai_push: { value: 2.3, min: 1, max: 6, step: 0.1 }, chai_top: { value: 1.36, min: 1, max: 2.5, step: 0.02 }, cool_chai: { value: 13, min: 1, max: 60, step: 1 }, cool_dust: { value: 20, min: 1, max: 90, step: 1 }, cool_goa: { value: 34, min: 1, max: 120, step: 1 }, cool_horn: { value: 26, min: 1, max: 120, step: 1 },
  snack: { value: 0.55, min: 0.1, max: 1, step: 0.05 }, dust_time: { value: 7, min: 1, max: 20, step: 0.5 }, dust_reach: { value: 60, min: 10, max: 300, step: 5 }, goa_time: { value: 11, min: 1, max: 40, step: 1 }, horn_reach: { value: 430, min: 50, max: 1500, step: 10 },

  // Phone: degrees of tilt for full steering, and the still zone in the middle.
  tilt_full: { value: 24, min: 8, max: 60, step: 1 }, tilt_dead: { value: 1.8, min: 0, max: 8, step: 0.1 },
};
