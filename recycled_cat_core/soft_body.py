import math
import pymunk


class LiquidSoftBody:
    def __init__(self, space, x, y, radius=34, num_nodes=12, group_id=10):
        self.space = space
        self.base_radius = radius
        self.physics_rx = 30.0
        self.physics_ry = 25.0
        self.num_nodes = num_nodes
        self.nodes = []
        self.shapes = []
        self.springs = []
        self.target_scale_x = 1.15
        self.target_scale_y = 0.88
        self.smooth_scale_x = 1.15
        self.smooth_scale_y = 0.88
        self.group_id = group_id

        center_filter = pymunk.ShapeFilter(group=10, categories=0b0100, mask=0b0011)
        node_filter = pymunk.ShapeFilter(group=10, categories=0b0100, mask=0b0001)

        center_mass = 2.5
        center_moment = pymunk.moment_for_circle(center_mass, 0, 16)
        self.center_body = pymunk.Body(center_mass, center_moment)
        self.center_body.position = (x, y)
        self.center_shape = pymunk.Circle(self.center_body, 31.0)
        self.center_shape.friction = 1.75
        self.center_shape.elasticity = 0.02
        self.center_shape.filter = center_filter
        self.space.add(self.center_body, self.center_shape)

        node_mass = 0.22
        node_radius = 5.5
        for i in range(num_nodes):
            angle = (2 * math.pi * i) / num_nodes
            nx = x + self.physics_rx * math.cos(angle)
            ny = y + self.physics_ry * math.sin(angle)
            moment = pymunk.moment_for_circle(node_mass, 0, node_radius)
            b = pymunk.Body(node_mass, moment)
            b.position = (nx, ny)
            s = pymunk.Circle(b, node_radius)
            s.friction = 1.45
            s.elasticity = 0.02
            s.filter = node_filter
            self.space.add(b, s)
            self.nodes.append(b)
            self.shapes.append(s)

            sp_center = pymunk.DampedSpring(self.center_body, b, (0, 0), (0, 0), radius * 0.84, 560.0, 32.0)
            self.space.add(sp_center)
            self.springs.append(sp_center)

        for i in range(num_nodes):
            b1 = self.nodes[i]
            b2 = self.nodes[(i + 1) % num_nodes]
            dist = 2 * (radius * 0.84) * math.sin(math.pi / num_nodes)
            sp_ring = pymunk.DampedSpring(b1, b2, (0, 0), (0, 0), dist, 600.0, 28.0)
            self.space.add(sp_ring)
            self.springs.append(sp_ring)

    def maintain_shape(self, dt, stationary=False, on_perch=False):
        try:
            self.center_body.angle = 0
            self.center_body.angular_velocity = 0
            cx, cy = self.center_body.position
            vx, vy = self.center_body.velocity

            if math.isnan(cx) or math.isnan(cy) or math.isnan(vx) or math.isnan(vy):
                self.set_position(500.0, 400.0, 0.0, 0.0)
                self.reset_nodes_exact()
                return

            blend = min(1.0, dt * 8.5)
            self.smooth_scale_x += (self.target_scale_x - self.smooth_scale_x) * blend
            self.smooth_scale_y += (self.target_scale_y - self.smooth_scale_y) * blend

            if stationary and abs(vy) < 48.0:
                brake = 0.20 if on_perch else 0.38
                vx *= brake
                if abs(vx) < 12.0:
                    vx = 0.0
                self.center_body.velocity = (vx, vy)
                if vx == 0.0 and abs(vy) < 4.0:
                    self.idle_sleep_Counter = getattr(self, "idle_sleep_Counter", 0) + 1
                    if self.idle_sleep_Counter % 3 != 0:
                        return
                else:
                    self.idle_sleep_Counter = 0
            else:
                self.idle_sleep_Counter = 0

            max_dist = self.base_radius * 1.55
            pull_rate = min(0.88, 32.0 * dt)
            for i, b in enumerate(self.nodes):
                angle = (2 * math.pi * i) / self.num_nodes
                tx = cx + self.physics_rx * math.cos(angle)
                ty = cy + self.physics_ry * math.sin(angle)
                bx, by = b.position
                if math.isnan(bx) or math.isnan(by):
                    b.position = (tx, ty)
                    b.velocity = (vx, vy)
                    continue
                dx = tx - bx
                dy = ty - by
                if abs(dx) + abs(dy) > max_dist * 1.35:
                    b.position = (tx, ty)
                    b.velocity = (vx, vy)
                else:
                    b.velocity = (
                        b.velocity.x * 0.80 + dx * pull_rate * 36.0,
                        b.velocity.y * 0.80 + dy * pull_rate * 36.0
                    )
                b.angle = 0
                b.angular_velocity = 0
        except Exception:
            pass

    def reset_nodes_exact(self):
        try:
            cx, cy = self.center_body.position
            vx, vy = self.center_body.velocity
            self.smooth_scale_x = self.target_scale_x
            self.smooth_scale_y = self.target_scale_y
            for i, b in enumerate(self.nodes):
                angle = (2 * math.pi * i) / self.num_nodes
                tx = cx + self.physics_rx * math.cos(angle)
                ty = cy + self.physics_ry * math.sin(angle)
                b.position = (tx, ty)
                b.velocity = (vx, vy)
        except Exception:
            pass

    def set_position(self, x, y, vx=None, vy=None):
        try:
            dx = x - self.center_body.position.x
            dy = y - self.center_body.position.y
            self.center_body.position = (x, y)
            cur_vx, cur_vy = self.center_body.velocity
            new_vx = cur_vx if vx is None else vx
            new_vy = cur_vy if vy is None else vy
            self.center_body.velocity = (new_vx, new_vy)
            for b in self.nodes:
                b.position = (b.position.x + dx, b.position.y + dy)
                b.velocity = (new_vx, new_vy)
        except Exception:
            pass

    def apply_impulse(self, ix, iy):
        try:
            self.center_body.apply_impulse_at_local_point((ix, iy), (0, 0))
            for b in self.nodes:
                b.apply_impulse_at_local_point((ix * 0.18, iy * 0.18), (0, 0))
        except Exception:
            pass

    def set_liquid_state(self, state):
        if state in (
            "melt", "melting", "on_bed", "bed_knead_snuggle", "bed_belly_sprawl",
            "bed_pillow_hug", "bed_dream_bicycle", "sun_bask", "sun_bask_stretch_roll",
            "sun_bask_belly_toast", "sun_bask_paw_shield", "liquid_puddle",
            "faceplant_sleep", "sleep_side_stretch", "sleep_bubble_snore",
            "sploot_melted_cheese", "sploot_belly_cooler", "sploot_sun_nap",
            "sploot_flat_pancake", "sleep_jelly_blob", "sploot_starfish_floor",
            "sploot_skydiver_floor", "loaf_pancake_melt", "sploot_belly_warm_bask",
            "sploot_cool_tile_hug", "sploot_pancake_sigh", "sploot_liquid_mercury_flow",
            "sploot_sunbeam_swim", "sploot_cliff_hang_chin", "sploot_carpet_surf_glide",
            "sleep_exhausted_flop", "land_splat_pancake", "beg_dramatic_faint",
            "beg_puppy_eyes_chin_floor", "beg_floor_roll_starving",
            "solitary_zen_breath", "money_pillow_nap_dream"
        ):
            self.target_scale_x = 1.62 if state == "land_splat_pancake" else 1.50
            self.target_scale_y = 0.46 if state == "land_splat_pancake" else 0.58
        elif state in (
            "land_heavy", "land_superhero", "land_ninja_slide", "land_breakdance_freeze",
            "land_hero_pose_firm", "land_graceful_slide", "land_martial_arts_stance",
            "land_thunder_shockwave_pose", "land_cliff_edge_grip"
        ):
            self.target_scale_x = 1.54
            self.target_scale_y = 0.55
        elif state in (
            "land_soft", "land_spring_bounce", "land_butt_bounce", "land_spin_pose",
            "land_pudding_jiggle", "land_cushion_squish", "land_elastic_pancake_pop",
            "land_soft_cushion", "land_happy_paw_stomp", "land_velvet_paw_touch",
            "land_zen_feather_touch", "land_feather_pirouette", "groom_fluffy_shake"
        ):
            self.target_scale_x = 1.32
            self.target_scale_y = 0.72
        elif state in ("land_tiptoe_grace", "land_gymnast_salute", "land_catwalk_pose", "land_olympic_10_score", "screen_glass_tap"):
            self.target_scale_x = 0.86
            self.target_scale_y = 1.26
        elif state in (
            "fall_parachute", "fall_skydiver", "fall_feather_float", "fall_matrix_slowmo",
            "fall_helicopter_tail", "fall_autumn_leaf", "fall_jellyfish_pulse",
            "fall_paper_plane_glide", "fall_twirling_ribbon", "fall_spiral_feather",
            "fall_cloud_cushion_drift", "fall_dandelion_seed", "fall_squirrel_wings_spread",
            "fall_zero_gravity_astronaut", "fall_maple_seed_helicop", "fall_gliding_flying_fox",
            "jump_all_four_spread", "jump_starfish_soar", "jump_windmill_flail",
            "jump_split_kick", "jump_double_paw_clap", "jump_frog_spread_kick",
            "jump_flying_squirrel_glide", "jump_astronaut_zero_g", "jump_cliff_dive_swan"
        ):
            self.target_scale_x = 1.38
            self.target_scale_y = 0.75
        elif state in (
            "fall_cat_twist", "fall_curl_meteor", "fall_superhero_pose_drop", "fall_acrobat_tuck_drop",
            "jump_tuck_cannonball", "jump_midair_pirouette", "jump_pirouette_ballet",
            "jump_front_flip_air", "jump_twisting_corkscrew", "jump_acrobat_ribbon_twirl",
            "jump_double_helix_twist", "jump_escape_sandwich", "zoom_tail_tornado", "ai_magic_cape_spin"
        ):
            self.target_scale_x = 1.04
            self.target_scale_y = 0.96
        elif state == "fall_bullet_dive":
            self.target_scale_x = 0.74
            self.target_scale_y = 1.42
        elif state in (
            "sploot", "sad_mew", "keyboard_sploot", "belly_up_snore",
            "sleeping_belly_up", "sploot_frog_legs", "sploot_lazy_tail",
            "sploot_daydream", "play_roll_cozy", "sploot_superman",
            "sploot_chin_floor", "sploot_tail_propeller", "sploot_cheek_squish",
            "sploot_back_kick_idle", "sploot_lazy_reach", "sleep_upside_down_twist",
            "sleep_upside_down_smile", "play_somersault_roll", "sploot_wiggle_toes",
            "sploot_happy_kick", "sploot_frog_kick", "sploot_chin_tap", "sploot_seal_pose",
            "sploot_floor_swim", "sploot_swimming_kick", "sploot_carpet_scoot",
            "sploot_tail_wag_flat", "sploot_hind_leg_stretch_one", "sploot_cheek_rub_floor",
            "sploot_front_paw_reach", "sploot_lazy_yawn_paw", "sploot_hind_kick_stretch",
            "sploot_side_flop", "sploot_froggy_wiggle", "sploot_paw_drum_floor",
            "sploot_yoga_cobra_stretch", "sploot_lazy_drum_roll",
            "walk_lazy_drag", "run_cheetah_sprint", "run_rocket_zoom", "run_sonic_wheel",
            "run_ninja_naruto", "run_tail_propeller_boost", "run_low_missile_dash",
            "run_lightning_dash", "run_meteor_streak", "run_supersonic_blur",
            "run_warp_speed_overdrive", "run_phantom_dash_through",
            "jump_superman_fly", "jump_dolphin_arc", "jump_graceful_arc_leap",
            "jump_meteor_pounce", "jump_hurdle_clear_leap",
            "money_roll_bath", "special_air_swimming"
        ):
            self.target_scale_x = 1.46 if state in ("run_cheetah_sprint", "run_rocket_zoom", "run_ninja_naruto", "run_low_missile_dash", "run_lightning_dash", "run_meteor_streak", "run_supersonic_blur", "run_warp_speed_overdrive", "run_phantom_dash_through", "jump_superman_fly") else 1.42
            self.target_scale_y = 0.62 if state in ("run_cheetah_sprint", "run_rocket_zoom", "run_ninja_naruto", "run_low_missile_dash", "run_lightning_dash", "run_meteor_streak", "run_supersonic_blur", "run_warp_speed_overdrive", "run_phantom_dash_through", "jump_superman_fly") else 0.65
        elif state in (
            "loaf", "loaf_tucked", "paw_tuck_loaf", "riding_roomba",
            "roomba_dj_spin", "roomba_king_pose", "roomba_surf_balance", "roomba_sleepy_loaf",
            "sleeping_curled", "sleep_crescent", "sleep_paws_over_eyes",
            "sleep_dream_twitch", "loaf_purr_toast", "loaf_chin_rest",
            "loaf_side_glance", "loaf_zen_cozy", "loaf_burnt_bun",
            "loaf_ear_flick", "loaf_tail_thump", "loaf_half_asleep",
            "loaf_boat_sway", "loaf_smug_lord", "loaf_warm_muffin",
            "loaf_alert_periscope", "sleep_donut_tight", "sleep_paw_pillow",
            "sleep_snore_puff", "sleep_running_dream", "sleep_half_open_eye",
            "sleep_ear_hug", "sleep_loaf_nod", "sleep_drowsy_head_bob", "social_cuddle_nap",
            "perch_loaf_cloud", "loaf_purr_vibrate", "loaf_head_tuck_sleep",
            "loaf_cozy_cloud", "loaf_wink_toast", "sleep_moon_curl", "sleep_purr_ball",
            "loaf_marshmallow_puff", "loaf_curious_tilt", "loaf_sleepy_purr",
            "sleep_tail_pillow", "sleep_whisker_twitch", "sleep_shrimp_curl",
            "sleep_head_hang", "sleep_hug_tail", "loaf_croissant_curve", "loaf_hover_levitate",
            "loaf_rocking_horse", "loaf_tuck_chin_sleepy", "loaf_golden_baguette",
            "loaf_side_tilt_doze", "loaf_tail_tuck_seal", "loaf_chin_rest_deep",
            "loaf_side_stretch_paw", "loaf_head_tilt_cozy", "loaf_warm_tea_bun",
            "loaf_butter_roll_glow", "loaf_ear_radar_scan", "loaf_sleepy_chin_slide",
            "loaf_imperial_throne", "loaf_cozy_tea_kettle", "loaf_levitating_cloud_nine",
            "loaf_toasted_brioche_puff", "loaf_zen_stone_balance", "loaf_warm_cinnamon_roll",
            "sleep_snore_belly_heave", "sleep_paw_twitch_dream", "sleep_curled_tight_ball",
            "sleep_paws_crossed_chin", "sleep_ear_flick_dream", "sleep_deep_snore_paw",
            "sleep_hug_face_paws", "sleep_dream_chase_twitch", "sleep_side_curled_soft",
            "sleep_ball_tight_deep", "sleep_crescent_halo", "sleep_tail_nose_cover",
            "sleep_purr_tremble_soft", "sleep_floating_dream_cloud", "sleep_angel_wings_paws",
            "sleep_cosmic_astral_snooze", "sleep_twitching_whiskers_symphony",
            "sleep_feather_nest_curl", "sleep_half_moon_sigh",
            "walk_chonk_waddle", "sit_shoulder_shrug", "sit_paws_muffin_tuck",
            "sit_origami_fold_pose", "money_guard_loaf",
            "solitary_quiet_paw_tuck", "special_zen_levitate_meditate", "beg_stomach_rumble_curl",
            "beg_double_ear_fold_whine", "beg_sad_tail_droop_sit"
        ):
            self.target_scale_x = 1.34 if state == "loaf_golden_baguette" else (1.28 if state == "walk_chonk_waddle" else 1.22)
            self.target_scale_y = 0.72 if state == "loaf_golden_baguette" else (0.84 if state == "walk_chonk_waddle" else 0.78)
        elif state in (
            "stalk_crawl", "walking_sneaky", "glare_contest", "sniff_inspect",
            "peek_edge", "perch_cliff_peek_down", "perch_cliff_paw_dangle",
            "perch_cliff_tail_balance", "perch_cliff_nervous_backstep", "perch_cliff_wind_sniff",
            "chin_rub", "corner_fish_out", "walk_sniff_trail",
            "play_wiggle_warmup", "walk_low_panther", "social_nose_boop",
            "social_headbutt_bonk", "social_cheek_rub_purr", "social_mirror_tilt_sync",
            "social_forehead_nuzzle_warm", "social_sync_tail_wag", "social_telepathic_forehead_link",
            "social_polite_bow_pass", "ai_bestie_secret_whisper", "ai_bestie_sync_tail_heart",
            "ai_detective_magnifying_sniff", "ai_food_radar_scan", "beg_empty_bowl_push",
            "perch_eagle_watch", "perch_paw_grip", "perch_balance_walk", "perch_zen_overlook_crowd",
            "walk_tightrope_acrobat", "crowd_squeeze_slip_out", "crowd_polite_tiptoe_around", "crowd_duck_under_leap",
            "play_pounce_feint", "feather_stalk_wiggle", "play_shadow_pounce",
            "walk_stealth_wiggle", "walk_sniff_zigzag", "walk_velvet_glider",
            "walk_hungry_food_search", "walk_sleepy_slow_wobble", "walk_detective_prowl",
            "walk_phantom_moon_glide", "laser_stalk_freeze", "shadow_hunt_stalk",
            "walk_ninja_tiptoe_fast", "walk_tiptoe_shadow", "laser_double_paw_pounce_pin",
            "laser_formation_flank_left", "laser_formation_flank_right"
        ):
            self.target_scale_x = 1.34
            self.target_scale_y = 0.70
        elif state in (
            "drift_skid", "run_drift_corner_spark", "run_zig_zag_bolt",
            "run_happy_prance_sprint", "run_tip_toe_sprint", "run_parkour_bound",
            "run_spring_bound_fast", "run_zigzag_evade", "run_joyful_zoom_hop",
            "run_bouncy_gazelle", "run_cyber_parkour_dash",
            "tube_stuck_walk", "bunny_kick", "play_tail_somersault", "run_turbo_drift",
            "run_bunny_gallop", "toy_juggle_kick", "play_yarn_quick_kick_release"
        ):
            self.target_scale_x = 1.24
            self.target_scale_y = 0.82
        elif state in (
            "long_cat_reach", "meerkat_stand", "elevator_butt",
            "play_air_swat_combo", "feather_high_swat", "feather_leap_grab",
            "jump_wave_two_paws", "jump_rocket_launch", "jump_cheerleader_pom",
            "jump_star_catch_leap", "jump_valkyrie_sky_pierce",
            "stretch_sky_reach", "stretch_tiptoe_tail_quiver", "stretch_lotus_bloom_reach",
            "sit_neck_crane", "sit_paws_up_meerkat_chill", "queue_curious_tiptoe_peek",
            "perch_cliff_star_reach",
            "ai_eureka_lightbulb_perk", "ai_conductor_symphony", "ai_stargazer_constellation",
            "ai_shadow_boxing_champ", "ai_gravity_defy_lean", "ai_matrix_bullet_dodge",
            "ai_cursor_hypnosis_beg",
            "beg_double_paw_wave", "beg_hat_in_hand", "beg_hop_bounce_plead",
            "beg_sad_violin_paw", "beg_spin_head_tilt", "beg_double_paw_pray_fast",
            "beg_stand_wave_frantic", "beg_paw_reach_air_grab", "beg_opera_singer_solo",
            "beg_hypnotic_pendulum_paws", "beg_fish_phantom_grab", "beg_paw_cross_pray",
            "beg_sniff_air_hungry", "beg_tummy_pat_plead", "beg_kawaii_head_tilt_bounce",
            "beg_cursor_follow_plead",
            "scratch_ecstasy_arch", "scratch_stretch_tiptoe", "dance_ballet_twirl"
        ):
            self.target_scale_x = 0.78
            self.target_scale_y = 1.36
        elif state in ("squeeze", "rummage_trash", "wall_slide", "falling"):
            self.target_scale_x = 0.92
            self.target_scale_y = 1.12
        elif state in ("puff", "puffed", "startled", "startled_arch", "crab_walk", "play_tail_ambush", "walk_sideways_hop"):
            self.target_scale_x = 1.34
            self.target_scale_y = 1.24
        elif state in ("drag", "climbing", "climb_spider_scramble", "climb_ninja_leap_up", "climb_inchworm_scoot", "climb_wall_scramble_fast", "climb_rope_pull_style", "climb_gecko_cling", "climb_rocket_boost", "climb_parkour_wall_zig", "jump_down"):
            self.target_scale_x = 0.90
            self.target_scale_y = 1.18
        elif state in (
            "super_jump", "high_jump", "ultra_jump", "wall_parkour",
            "laser_pounce_spin", "laser_spin_pounce", "social_leapfrog", "jump_evasive_vault",
            "jump_spiral_leap", "jump_bunny_hop_paws", "jump_running_air_kick",
            "jump_tail_helicopter", "jump_crescent_arch", "jump_flutter_kick",
            "jump_frog_leap_high", "jump_spring_pad_bound", "shadow_hunt_pounce"
        ):
            self.target_scale_x = 0.84
            self.target_scale_y = 1.26
        elif state in (
            "stretch", "stretching", "zombie_stretch", "stretch_big_arch",
            "stretch_morning_yawn", "stretch_cobra_pose", "stretch_hind_leg_shake",
            "groom_back_arch_lick", "stretch_bow_greet", "stretch_leg_kick_back",
            "stretch_twist_yawn", "stretch_ballerina_arabesque", "stretch_wave_ripple",
            "stretch_side_crescent", "stretch_front_paw_pedicure", "stretch_arch_tiptoe_high",
            "stretch_full_body_wake", "stretch_crescent_moon_bow", "stretch_dragon_awaken_arch",
            "cat_yoga_routine"
        ):
            self.target_scale_x = 1.44
            self.target_scale_y = 0.70
        elif state in ("in_glass", "glass_liquid_swirl", "glass_bubble_blow", "glass_overflow_chin", "glass_marshmallow_squish", "glass_snorkel_nose"):
            self.target_scale_x = 0.84
            self.target_scale_y = 1.22
        elif state in ("in_box", "box_peek_ears", "box_paw_ambush", "box_sleep_cozy", "box_periscope_tail", "box_jack_in_box"):
            self.target_scale_x = 0.95
            self.target_scale_y = 0.85
        elif state in ("pounce_prep", "super_jump_prep", "high_jump_prep", "ultra_jump_prep"):
            self.target_scale_x = 1.34
            self.target_scale_y = 0.64
        elif state in (
            "pouncing", "pounce_catch", "happy_hop", "backflip", "double_flip",
            "land_roll", "jump_arc_graceful", "jump_frog_bound", "play_victory_prance",
            "walk_happy_skip", "play_bunny_hop_spin", "walk_swag_hip_swing", "walk_zig_zag_play",
            "walk_dressage_pony", "walk_limp_fake_beg", "walk_tail_swish_sassy",
            "walk_stroll_carefree", "walk_proud_tail_high", "walk_curious_head_bob",
            "walk_sassy_hip_sway", "walk_happy_tail_bounce", "walk_noble_lion_march",
            "walk_breeze_trot", "ai_bestie_tandem_prance", "crowd_gentle_step_aside"
        ):
            self.target_scale_x = 1.22
            self.target_scale_y = 0.84
        elif state in (
            "eat", "eat_polite_nibble", "eat_greedy_gobble", "eat_happy_tail_wag",
            "eat_paw_hold", "eat_cheek_stuff_hamster", "eat_gourmet_sniff_bite",
            "eat_tail_helicop_feast", "eat_noodle_slurp", "eat_happy_foot_stomp",
            "eat_chef_kiss_savor", "eat_vacuum_inhale", "eat_fish_tail_slap",
            "eat_happy_hum_sway", "eat_gourmet_slow_chew", "eat_happy_cheek_wiggle",
            "eat_dainty_paw_wipe", "eat_connoisseur_nod", "eat_michelin_star_tasting",
            "drinking", "drink_dainty_sip", "drink_rapid_lap", "drink_paw_dip_lick",
            "drink_messy_splash", "drink_zen_slow_lap", "drink_milk_beard_lick",
            "drink_fountain_slurp", "drink_milk_paw_scoop", "drink_boba_chew_dance",
            "drink_boba_happy_wiggle", "drink_boba_joy_spin", "drink_boba_slurp_spin_happy",
            "drink_boba_ecstasy_glow", "drink_boba_galaxy_slurp"
        ):
            self.target_scale_x = 1.10
            self.target_scale_y = 0.88
        else:
            self.target_scale_x = 0.90
            self.target_scale_y = 1.14

    def remove_from_space(self):
        for sp in self.springs:
            try:
                self.space.remove(sp)
            except Exception:
                pass
        for b, s in zip(self.nodes, self.shapes):
            try:
                self.space.remove(b, s)
            except Exception:
                pass
        try:
            self.space.remove(self.center_body, self.center_shape)
        except Exception:
            pass

    def set_one_way_pass(self, pass_through):
        center_mask = 0b0001 if pass_through else 0b0011
        self.center_shape.filter = pymunk.ShapeFilter(group=10, categories=0b0100, mask=center_mask)
        node_flt = pymunk.ShapeFilter(group=10, categories=0b0100, mask=0b0001)
        for s in self.shapes:
            s.filter = node_flt
