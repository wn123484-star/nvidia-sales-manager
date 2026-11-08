import random

SOLITARY_FAMILY = [
    "solitary_star_contemplate", "solitary_tail_hug_shy", "solitary_turn_back",
    "solitary_zen_breath", "solitary_ear_droop_think", "solitary_quiet_paw_tuck",
    "solitary_window_rain_watch", "solitary_shadow_gaze", "solitary_cloud_daydream",
    "solitary_rain_melancholy", "solitary_moonlight_whisper"
]

QUEUE_SPECTATOR_FAMILY = [
    "queue_polite_wait_sit", "queue_curious_tiptoe_peek", "queue_impatient_paw_tap",
    "queue_cheerleader_watch", "sit_spectator_popcorn_munch", "crowd_synchronized_wave"
]

CLIFF_EDGE_FAMILY = [
    "perch_cliff_peek_down", "perch_cliff_paw_dangle", "perch_cliff_tail_balance",
    "perch_cliff_nervous_backstep", "perch_cliff_wind_sniff", "perch_cliff_star_reach"
]

MONEY_FAMILY = [
    "money_roll_bath", "money_paw_count", "money_guard_loaf",
    "money_happy_dance", "money_fan_cool_off", "money_pillow_nap_dream",
    "proud_sit", "victory_wiggle"
]

SIT_FAMILY = [
    "sitting", "sitting_tail_wrap", "blep_sit", "tail_wiggle_sit",
    "sit_polite_paws", "sit_slow_blink", "sit_ear_radar", "sit_tail_curl",
    "sit_judge_gaze", "sit_drowsy_nod", "head_tilt", "sit_sphinx_regal",
    "sit_head_bob_vibe", "sit_one_paw_up", "sit_whisker_twitch",
    "sit_bird_watch", "sit_knead_floor", "sit_shy_peek",
    "sit_grumpy_hunch", "sit_chest_puff", "sit_star_gaze",
    "sit_tail_flick_sass", "sit_yawn_stretch_paw",
    "perch_eagle_watch", "perch_tail_dangle", "perch_paw_grip", "perch_wind_breeze",
    "perch_zen_overlook_crowd", "sit_curious_chirp", "sit_royal_posture", "sit_happy_tail_coil",
    "sit_paw_wave_hi", "sit_double_ear_perk", "sit_tail_thump_sass", "sit_dreamy_sway",
    "sit_crossed_paws", "sit_neck_crane", "sit_happy_bongo",
    "sit_zen_meditate", "sit_tail_pendulum", "sit_shoulder_shrug",
    "sit_paw_lick_chill", "sit_ear_airplane", "sit_tail_flick_rythm",
    "sit_peek_side_lean", "sit_proud_vibrato",
    "sit_tail_mustache", "sit_ear_wiggle_sync", "sit_paws_up_meerkat_chill",
    "sit_paws_crossed_regal", "sit_ear_twitch_alert", "sit_tail_hug_paws",
    "sit_sun_beam_gaze", "sit_curious_lean_front", "sit_hunger_drool_watch",
    "sit_sleepy_eye_rub", "sit_tail_tip_curious_watch", "sit_paws_muffin_tuck",
    "sit_whisker_breeze_sniff", "sit_philosopher_chin", "sit_happy_ear_propeller",
    "sit_quantum_blink", "sit_royal_scepter_tail",
    "sit_cloud_counter", "sit_origami_fold_pose", "sit_ear_semaphore_signal"
] + SOLITARY_FAMILY + QUEUE_SPECTATOR_FAMILY + CLIFF_EDGE_FAMILY

LOAF_FAMILY = [
    "loaf", "loaf_tucked", "paw_tuck_loaf", "loaf_purr_toast",
    "loaf_chin_rest", "loaf_side_glance", "loaf_zen_cozy",
    "loaf_burnt_bun", "loaf_ear_flick", "loaf_tail_thump",
    "loaf_half_asleep", "loaf_boat_sway", "loaf_smug_lord",
    "loaf_warm_muffin", "loaf_alert_periscope",
    "perch_loaf_cloud", "loaf_purr_vibrate", "loaf_head_tuck_sleep",
    "loaf_cozy_cloud", "loaf_wink_toast",
    "loaf_marshmallow_puff", "loaf_curious_tilt", "loaf_sleepy_purr",
    "loaf_croissant_curve", "loaf_hover_levitate",
    "loaf_rocking_horse", "loaf_tuck_chin_sleepy", "money_guard_loaf",
    "loaf_golden_baguette", "loaf_side_tilt_doze", "loaf_tail_tuck_seal",
    "loaf_pancake_melt", "loaf_chin_rest_deep", "loaf_side_stretch_paw",
    "loaf_head_tilt_cozy", "loaf_warm_tea_bun",
    "loaf_butter_roll_glow", "loaf_ear_radar_scan", "loaf_sleepy_chin_slide",
    "loaf_imperial_throne", "loaf_cozy_tea_kettle",
    "loaf_levitating_cloud_nine", "loaf_toasted_brioche_puff",
    "loaf_zen_stone_balance", "loaf_warm_cinnamon_roll"
]

SPLOOT_FAMILY = [
    "sploot", "keyboard_sploot", "liquid_puddle", "melting",
    "sploot_frog_legs", "sploot_lazy_tail", "sploot_daydream",
    "sploot_superman", "sploot_chin_floor", "sploot_tail_propeller",
    "sploot_cheek_squish", "sploot_melted_cheese", "sploot_belly_cooler",
    "sploot_back_kick_idle", "sploot_lazy_reach",
    "sploot_wiggle_toes", "sploot_sun_nap",
    "sploot_flat_pancake", "sploot_happy_kick",
    "sploot_frog_kick", "sploot_starfish_floor", "sploot_chin_tap",
    "sploot_seal_pose", "sploot_floor_swim",
    "sploot_swimming_kick", "sploot_carpet_scoot", "sploot_tail_wag_flat",
    "sploot_skydiver_floor", "sploot_hind_leg_stretch_one", "sploot_cheek_rub_floor",
    "sploot_front_paw_reach", "sploot_belly_warm_bask", "sploot_lazy_yawn_paw",
    "sploot_side_flop", "sploot_cool_tile_hug",
    "sploot_froggy_wiggle", "sploot_pancake_sigh", "sploot_paw_drum_floor",
    "sploot_yoga_cobra_stretch", "sploot_lazy_drum_roll",
    "sploot_liquid_mercury_flow", "sploot_sunbeam_swim",
    "sploot_cliff_hang_chin", "sploot_carpet_surf_glide"
]

SLEEP_FAMILY = [
    "sleeping", "sleeping_curled", "sleeping_belly_up",
    "faceplant_sleep", "belly_up_snore", "sleep_crescent",
    "sleep_paws_over_eyes", "sleep_dream_twitch",
    "sleep_bubble_snore", "sleep_side_stretch",
    "sleep_donut_tight", "sleep_upside_down_twist", "sleep_paw_pillow",
    "sleep_snore_puff", "sleep_running_dream", "sleep_half_open_eye",
    "sleep_ear_hug", "sleep_loaf_nod",
    "sleep_moon_curl", "sleep_purr_ball",
    "sleep_tail_pillow", "sleep_whisker_twitch", "sleep_jelly_blob",
    "sleep_shrimp_curl", "sleep_head_hang", "sleep_hug_tail",
    "sleep_snore_belly_heave", "sleep_paw_twitch_dream", "sleep_curled_tight_ball",
    "sleep_paws_crossed_chin", "sleep_ear_flick_dream", "sleep_upside_down_smile",
    "sleep_deep_snore_paw", "sleep_hug_face_paws", "sleep_dream_chase_twitch",
    "sleep_side_curled_soft", "sleep_drowsy_head_bob", "sleep_exhausted_flop",
    "sleep_crescent_halo", "sleep_tail_nose_cover", "sleep_purr_tremble_soft",
    "sleep_floating_dream_cloud", "sleep_angel_wings_paws", "money_pillow_nap_dream",
    "sleep_cosmic_astral_snooze", "sleep_twitching_whiskers_symphony",
    "sleep_feather_nest_curl", "sleep_half_moon_sigh"
]

GROOM_FAMILY = [
    "grooming", "belly_groom", "groom_hind_leg", "ear_scratch",
    "chin_rub", "groom_face_wash", "groom_chest_fluff",
    "groom_paw_nibbles", "groom_tail_tip", "groom_double_paw_wash",
    "groom_shoulder_lick", "groom_fast_flea_bite", "groom_whisker_clean",
    "groom_belly_twist", "groom_ear_deep_clean",
    "groom_neck_stretch_lick", "groom_back_arch_lick",
    "groom_paw_circle", "groom_tail_base", "groom_ear_pull",
    "groom_behind_ear", "groom_rapid_chest", "groom_tail_hug_lick",
    "groom_ankle_bite", "groom_nose_swipe",
    "groom_whisker_pull", "groom_hind_toe_spread",
    "groom_tail_chase_lick", "groom_double_ear_wash", "groom_chest_proud_lick",
    "groom_back_neck_reach", "groom_belly_clean_thorough", "groom_paw_face_wash_fast",
    "groom_tail_tip_nibble", "groom_quick_ear_flick_wash",
    "groom_shoulder_blade_reach", "groom_paw_pad_deep_lick", "groom_chest_bib_smooth",
    "groom_royal_mane_fluff", "groom_velvet_ear_polish", "groom_synchronized_double_paw",
    "groom_rapid_whisker_comb", "groom_tail_fluff_fan"
]

WALK_FAMILY = [
    "walking", "walking_sneaky", "walk_tiptoe", "walk_proud_strut",
    "walk_sniff_trail", "stalk_crawl", "walk_moonwalk_glide",
    "walk_bouncy_trot", "walk_low_panther", "perch_balance_walk",
    "walk_prance_fancy", "walk_happy_skip",
    "walk_sideways_hop", "walk_stealth_wiggle",
    "walk_catwalk_model", "walk_chonk_waddle", "walk_march_soldier",
    "walk_lazy_drag", "walk_sniff_zigzag", "walk_aristocrat_pace",
    "walk_excited_scurry", "walk_tail_high_radar", "walk_retro_strut",
    "walk_curious_stop_go", "walk_ninja_tiptoe_fast",
    "walk_swag_hip_swing", "walk_zig_zag_play",
    "walk_dressage_pony", "walk_limp_fake_beg", "walk_tail_swish_sassy",
    "walk_stroll_carefree", "walk_tiptoe_shadow", "walk_proud_tail_high",
    "walk_hungry_food_search", "walk_sleepy_slow_wobble",
    "walk_velvet_glider", "walk_curious_head_bob", "walk_sassy_hip_sway",
    "walk_detective_prowl", "walk_happy_tail_bounce",
    "walk_phantom_moon_glide", "walk_noble_lion_march",
    "walk_tightrope_acrobat", "walk_breeze_trot",
    "crowd_squeeze_slip_out", "crowd_polite_tiptoe_around", "crowd_duck_under_leap"
]

RUN_FAMILY = [
    "zoomies", "run_cheetah_sprint", "run_bunny_gallop", "run_turbo_drift",
    "run_drift_corner_spark", "run_rocket_zoom",
    "run_sonic_wheel", "run_zig_zag_bolt", "run_happy_prance_sprint",
    "run_ninja_naruto", "run_tail_propeller_boost", "run_tip_toe_sprint",
    "run_parkour_bound", "run_low_missile_dash", "run_lightning_dash",
    "run_spring_bound_fast", "run_joyful_zoom_hop",
    "run_meteor_streak", "run_bouncy_gazelle", "run_supersonic_blur",
    "run_warp_speed_overdrive", "run_cyber_parkour_dash", "run_phantom_dash_through"
]

BEG_FAMILY = [
    "begging", "beg_spin", "sad_mew", "meerkat_stand",
    "sit_polite_paws", "sit_one_paw_up", "sit_paw_wave_hi",
    "beg_double_paw_wave", "beg_polite_tap", "beg_dramatic_faint",
    "beg_head_tilt_blink", "beg_tail_wrap_quiver",
    "beg_hat_in_hand", "beg_hop_bounce_plead",
    "beg_sad_violin_paw", "beg_spin_head_tilt", "beg_double_paw_pray_fast",
    "beg_bowl_tap_impatient", "beg_stomach_rumble_curl", "beg_stand_wave_frantic",
    "beg_puppy_eyes_chin_floor", "beg_paw_reach_air_grab",
    "beg_opera_singer_solo", "beg_hypnotic_pendulum_paws",
    "beg_empty_bowl_push", "beg_tummy_pat_plead", "beg_fish_phantom_grab",
    "beg_kawaii_head_tilt_bounce", "beg_floor_roll_starving", "beg_paw_cross_pray",
    "beg_sniff_air_hungry", "beg_sad_tail_droop_sit", "beg_double_ear_fold_whine",
    "beg_cursor_follow_plead"
]

STRETCH_FAMILY = [
    "stretching", "stretch_big_arch", "stretch_morning_yawn",
    "zombie_stretch", "long_cat_reach", "elevator_butt",
    "stretch_cobra_pose", "stretch_hind_leg_shake", "stretch_bow_greet",
    "stretch_sky_reach", "stretch_leg_kick_back", "stretch_twist_yawn",
    "stretch_ballerina_arabesque", "stretch_wave_ripple",
    "stretch_side_crescent", "stretch_front_paw_pedicure", "stretch_arch_tiptoe_high",
    "stretch_full_body_wake", "stretch_crescent_moon_bow", "stretch_tiptoe_tail_quiver",
    "stretch_dragon_awaken_arch", "stretch_lotus_bloom_reach", "cat_yoga_routine"
]

SPECIAL_BEHAVIOR_FAMILY = [
    "shadow_hunt_stalk", "cat_yoga_routine", "zoom_tail_tornado",
    "screen_glass_tap", "meow_serenade", "special_air_swimming",
    "special_zen_levitate_meditate", "special_invisible_piano_play",
    "ai_detective_magnifying_sniff", "ai_eureka_lightbulb_perk",
    "ai_chess_grandmaster_think", "ai_conductor_symphony",
    "ai_stargazer_constellation", "ai_shadow_boxing_champ",
    "ai_magic_cape_spin", "ai_gravity_defy_lean",
    "ai_matrix_bullet_dodge", "ai_quantum_calculation_gaze",
    "ai_food_radar_scan", "ai_cursor_hypnosis_beg"
]

PLAY_FAMILY = [
    "play_gentle_pat", "play_wiggle_warmup", "play_roll_cozy",
    "play_air_swat_combo", "play_somersault_roll", "play_tail_ambush",
    "play_pounce_feint", "play_victory_prance", "play_peekaboo_hop",
    "play_bunny_hop_spin", "play_shadow_pounce", "play_tail_somersault",
    "toy_juggle_kick", "play_yarn_quick_kick_release", "play_turn_taking_pat",
    "happy_hop", "happy_quiver", "meerkat_stand",
    "sniff_inspect", "chin_rub", "ekekek", "kneading", "air_biscuit",
    "rolling", "tail_chase", "batting", "pounce_prep",
    "super_jump_prep", "high_jump_prep", "ultra_jump_prep", "backflip"
] + SPECIAL_BEHAVIOR_FAMILY

DANCE_FAMILY = [
    "dancing", "sync_dance", "breakdance", "booty_dance",
    "sombrero_spin", "dance_headbang_rock", "dance_shuffle_step",
    "dance_tail_conductor", "dance_disco_point", "dance_moonwalk_spin",
    "dance_robot_pop_lock", "dance_ballet_twirl", "dance_hip_hop_bounce",
    "dance_salsa_shimmy", "dance_cyberpunk_neon_wave",
    "sit_head_bob_vibe", "money_happy_dance"
]

BOX_FAMILY = [
    "in_box", "box_peek_ears", "box_paw_ambush", "box_sleep_cozy",
    "box_periscope_tail", "box_jack_in_box"
]

GLASS_FAMILY = [
    "in_glass", "glass_liquid_swirl", "glass_bubble_blow", "glass_overflow_chin",
    "glass_marshmallow_squish", "glass_snorkel_nose"
]

BED_FAMILY = [
    "on_bed", "bed_knead_snuggle", "bed_belly_sprawl",
    "bed_pillow_hug", "bed_dream_bicycle"
]

ROOMBA_FAMILY = [
    "riding_roomba", "roomba_dj_spin", "roomba_king_pose",
    "roomba_surf_balance", "roomba_sleepy_loaf"
]

SCRATCH_FAMILY = [
    "post_scratch", "scratch_ecstasy_arch", "scratch_rapid_shred",
    "scratch_stretch_tiptoe", "scratch_side_hip_rub"
]

CLIMB_FAMILY = [
    "climbing", "climb_spider_scramble", "climb_ninja_leap_up",
    "climb_inchworm_scoot", "climb_wall_scramble_fast", "climb_rope_pull_style",
    "climb_gecko_cling", "climb_rocket_boost", "climb_parkour_wall_zig"
]

LASER_SWAT_FAMILY = [
    "laser_swat", "laser_rapid_drum", "laser_frenzy_spin_swat",
    "laser_stalk_freeze", "laser_double_paw_pounce_pin",
    "laser_formation_flank_left", "laser_formation_flank_right"
]

SUN_FAMILY = [
    "sun_bask", "sun_bask_stretch_roll", "sploot_sun_nap",
    "sun_bask_belly_toast", "sun_bask_paw_shield"
]

CONTAINER_STATES = set(BOX_FAMILY + GLASS_FAMILY + BED_FAMILY + ROOMBA_FAMILY + ["rummage_trash", "tube_stuck_walk"])

EAT_FAMILY = [
    "eat", "eat_polite_nibble", "eat_greedy_gobble",
    "eat_happy_tail_wag", "eat_paw_hold",
    "eat_cheek_stuff_hamster", "eat_gourmet_sniff_bite", "eat_tail_helicop_feast",
    "eat_noodle_slurp", "eat_happy_foot_stomp",
    "eat_chef_kiss_savor", "eat_vacuum_inhale",
    "eat_fish_tail_slap", "eat_happy_hum_sway", "eat_gourmet_slow_chew",
    "eat_happy_cheek_wiggle", "eat_dainty_paw_wipe", "eat_connoisseur_nod",
    "eat_michelin_star_tasting"
]

DRINK_FAMILY = [
    "drinking", "drink_dainty_sip", "drink_rapid_lap",
    "drink_paw_dip_lick", "drink_messy_splash", "drink_zen_slow_lap",
    "drink_milk_beard_lick", "drink_fountain_slurp", "drink_milk_paw_scoop",
    "drink_boba_tea", "boba_straw_slurp", "boba_pearl_chew",
    "boba_bubble_blow", "boba_cup_hug_sip", "boba_brain_freeze",
    "drink_boba_double_straw", "drink_boba_chew_dance", "drink_boba_happy_wiggle",
    "drink_boba_joy_spin", "drink_boba_slurp_spin_happy", "drink_boba_ecstasy_glow",
    "drink_boba_galaxy_slurp"
]

JUMP_FAMILY = [
    "pouncing", "jump_arc_graceful", "jump_spiral_leap",
    "jump_frog_bound", "high_jump", "ultra_jump", "super_jump",
    "jump_wave_two_paws", "jump_all_four_spread",
    "jump_bunny_hop_paws", "jump_running_air_kick",
    "jump_starfish_soar", "jump_windmill_flail",
    "jump_rocket_launch", "jump_superman_fly", "jump_tuck_cannonball",
    "jump_split_kick", "jump_tail_helicopter", "jump_cheerleader_pom",
    "jump_crescent_arch", "jump_flutter_kick",
    "jump_double_paw_clap", "jump_midair_pirouette", "jump_frog_leap_high",
    "jump_pirouette_ballet", "jump_frog_spread_kick", "jump_dolphin_arc",
    "jump_graceful_arc_leap", "jump_front_flip_air", "jump_spring_pad_bound",
    "jump_star_catch_leap", "jump_meteor_pounce", "jump_flying_squirrel_glide",
    "jump_twisting_corkscrew", "jump_astronaut_zero_g", "jump_acrobat_ribbon_twirl",
    "jump_valkyrie_sky_pierce", "jump_double_helix_twist",
    "jump_escape_sandwich", "jump_cliff_dive_swan", "jump_hurdle_clear_leap"
]

FALL_FAMILY = [
    "falling", "fall_parachute", "fall_skydiver", "fall_cat_twist",
    "fall_feather_float", "fall_bullet_dive",
    "fall_matrix_slowmo", "fall_helicopter_tail", "fall_curl_meteor",
    "fall_autumn_leaf", "fall_superhero_pose_drop", "fall_jellyfish_pulse",
    "fall_paper_plane_glide", "fall_twirling_ribbon", "fall_spiral_feather",
    "fall_cloud_cushion_drift", "fall_dandelion_seed", "fall_acrobat_tuck_drop",
    "fall_squirrel_wings_spread", "fall_zero_gravity_astronaut", "fall_maple_seed_helicop",
    "fall_gliding_flying_fox"
]

LAND_FAMILY = [
    "land_soft", "land_heavy", "land_roll", "land_superhero", "land_spring_bounce",
    "land_splat_pancake", "land_ninja_slide", "land_tiptoe_grace",
    "land_butt_bounce", "land_spin_pose", "land_gymnast_salute", "land_pudding_jiggle",
    "land_breakdance_freeze", "land_cushion_squish", "land_catwalk_pose", "land_elastic_pancake_pop",
    "land_soft_cushion", "land_hero_pose_firm", "land_happy_paw_stomp",
    "land_velvet_paw_touch", "land_martial_arts_stance", "land_olympic_10_score",
    "land_thunder_shockwave_pose", "land_zen_feather_touch",
    "land_cliff_edge_grip", "land_feather_pirouette"
]

MUTUAL_GROOM_STATES = [
    "mutual_grooming", "mutual_groom_head_top",
    "mutual_groom_cheek_nuzzle", "mutual_groom_sync_lick",
    "mutual_groom_ear_nibble", "mutual_groom_forehead_kiss",
    "mutual_groom_chin_under", "mutual_groom_back_neck",
    "mutual_groom_hug_neck", "mutual_groom_ear_gentle",
    "mutual_groom_crown_polish", "mutual_groom_bestie_forehead",
    "mutual_groom_royal_coronation", "groomed_bliss", "groomed_purr_lean"
]

SOCIAL_ACTION_STATES = [
    "patty_cake", "social_bap_duel", "social_paw_high_five",
    "social_nose_boop", "social_headbutt_bonk", "social_cheek_rub_purr",
    "social_forehead_nuzzle_warm", "social_tail_slap", "social_tail_intertwine",
    "social_cuddle_nap", "social_mirror_tilt_sync", "social_sync_tail_wag",
    "social_telepathic_forehead_link", "social_polite_bow_pass",
    "ai_bestie_secret_whisper", "ai_bestie_sync_tail_heart", "ai_bestie_tandem_prance",
    "glare_contest", "poke_tag", "social_leapfrog"
]

STATIONARY_STATES = set(
    SIT_FAMILY + LOAF_FAMILY + SPLOOT_FAMILY + SLEEP_FAMILY + GROOM_FAMILY + EAT_FAMILY + DRINK_FAMILY + BEG_FAMILY + MUTUAL_GROOM_STATES + DANCE_FAMILY + BOX_FAMILY + GLASS_FAMILY + BED_FAMILY + SCRATCH_FAMILY + LASER_SWAT_FAMILY + SUN_FAMILY + SPECIAL_BEHAVIOR_FAMILY + MONEY_FAMILY + QUEUE_SPECTATOR_FAMILY + CLIFF_EDGE_FAMILY + [
        "idle", "proud_sit", "happy_quiver", "box_scratch",
        "ekekek", "groom_fluffy_shake", "social_nose_boop",
        "social_headbutt_bonk", "social_cheek_rub_purr", "social_paw_high_five",
        "social_forehead_nuzzle_warm", "social_bap_duel", "social_tail_slap",
        "social_tail_intertwine", "social_cuddle_nap", "social_mirror_tilt_sync",
        "social_sync_tail_wag", "social_telepathic_forehead_link", "social_polite_bow_pass",
        "crowd_gentle_step_aside", "play_turn_taking_pat",
        "ai_bestie_secret_whisper", "ai_bestie_sync_tail_heart",
        "glare_contest", "patty_cake", "poke_tag", "startled",
        "startled_arch", "land_soft", "land_heavy", "land_superhero",
        "land_spring_bounce", "land_splat_pancake", "land_tiptoe_grace",
        "land_butt_bounce", "land_spin_pose", "land_gymnast_salute", "land_pudding_jiggle",
        "land_breakdance_freeze", "land_cushion_squish", "land_catwalk_pose", "land_elastic_pancake_pop",
        "land_soft_cushion", "land_hero_pose_firm", "land_happy_paw_stomp",
        "land_velvet_paw_touch", "land_martial_arts_stance", "land_olympic_10_score",
        "land_thunder_shockwave_pose", "land_zen_feather_touch",
        "land_cliff_edge_grip", "land_feather_pirouette",
        "super_jump_prep", "high_jump_prep", "ultra_jump_prep",
        "long_cat_reach", "elevator_butt", "sniff_inspect",
        "peek_edge", "victory_wiggle", "bed_bounce", "rummage_trash",
        "nudge_icon", "icon_tap_play", "shadow_box",
        "riding_roomba", "roomba_dj_spin", "roomba_king_pose", "roomba_surf_balance", "roomba_sleepy_loaf",
        "kneading", "air_biscuit", "bunny_kick", "corner_fish_out",
        "rolling", "stretching", "stretch_big_arch", "stretch_morning_yawn",
        "stretch_cobra_pose", "stretch_hind_leg_shake", "stretch_bow_greet",
        "stretch_sky_reach", "stretch_leg_kick_back", "stretch_twist_yawn",
        "stretch_ballerina_arabesque", "stretch_wave_ripple", "stretch_side_crescent",
        "stretch_front_paw_pedicure", "stretch_arch_tiptoe_high", "stretch_full_body_wake",
        "stretch_crescent_moon_bow", "stretch_tiptoe_tail_quiver",
        "stretch_dragon_awaken_arch", "stretch_lotus_bloom_reach",
        "yawning", "scratching", "pounce_prep", "batting",
        "play_gentle_pat", "play_wiggle_warmup", "play_roll_cozy",
        "play_air_swat_combo", "play_somersault_roll", "play_tail_ambush",
        "play_pounce_feint", "play_peekaboo_hop", "play_bunny_hop_spin",
        "play_shadow_pounce", "play_tail_somersault", "toy_juggle_kick",
        "play_yarn_quick_kick_release", "feather_high_swat", "feather_stalk_wiggle"
    ]
)

AIR_STATES = set(JUMP_FAMILY) | set(FALL_FAMILY) | {
    "wall_slide", "pounce_catch", "jump_evasive_vault",
    "feather_leap_grab", "wall_parkour", "jump_down", "backflip",
    "double_flip", "laser_pounce_spin", "laser_spin_pounce",
    "social_leapfrog", "shadow_hunt_pounce"
}

SOCIAL_PAIRED_STATES = set(MUTUAL_GROOM_STATES) | set(SOCIAL_ACTION_STATES)

ANIMATION_GROUPS = {
    "1. Ngồi Nghỉ, Rìa Vực & Xếp Hàng (SIT, CLIFF & QUEUE)": SIT_FAMILY,
    "2. Nằm Ổ Bánh Mì (LOAF)": LOAF_FAMILY,
    "3. Nằm Nhoài & Tan Chảy (SPLOOT)": SPLOOT_FAMILY,
    "4. Đi Ngủ & Mơ Màng (SLEEP)": SLEEP_FAMILY,
    "5. Tự Chải Chuốt & Liếm Lông (GROOM)": GROOM_FAMILY,
    "6. Đi Bộ & Lách Đám Đông (WALK & CROWD)": WALK_FAMILY,
    "7. Chạy Nước Rút (RUN)": RUN_FAMILY,
    "8. Nhảy Lên & Nhào Lộn (JUMP)": JUMP_FAMILY + ["backflip", "double_flip", "wall_parkour", "jump_down", "pounce_catch", "feather_leap_grab", "jump_evasive_vault"],
    "9. Rơi Trên Không (FALL)": FALL_FAMILY + ["wall_slide"],
    "10. Tiếp Đất (LAND)": LAND_FAMILY,
    "11. Vươn Vai & Thể Dục (STRETCH)": STRETCH_FAMILY,
    "12. Xin Ăn & Đói Bụng (BEG)": BEG_FAMILY,
    "13. Ăn Thức Ăn (EAT)": EAT_FAMILY,
    "14. Uống Sữa & Trà Sữa Trân Châu (DRINK & BOBA)": DRINK_FAMILY,
    "15. Tương Tác Đôi & Bạn Thân (SOCIAL & BESTIE)": SOCIAL_ACTION_STATES,
    "16. Tương Tác Đôi: Liếm Lông Cho Nhau (MUTUAL GROOM)": MUTUAL_GROOM_STATES,
    "17. Tương Tác Tiền Đô La & Nhảy Múa (MONEY & DANCE)": MONEY_FAMILY + DANCE_FAMILY,
    "18. Đồ Vật: Hộp, Cốc, Đệm, Roomba, Rác (CONTAINER)": BOX_FAMILY + GLASS_FAMILY + BED_FAMILY + ROOMBA_FAMILY + ["box_scratch", "rummage_trash", "tube_stuck_walk"] + SUN_FAMILY,
    "19. Đồ Chơi: Lông Vũ, Cào Móng, Laser, Icon (TOYS & ICONS)": ["feather_high_swat", "feather_stalk_wiggle", "corner_fish_out", "nudge_icon", "icon_tap_play", "carrying_icon"] + SCRATCH_FAMILY + CLIMB_FAMILY + LASER_SWAT_FAMILY,
    "20. Hành Vi Trí Tuệ AI & Đặc Biệt (AI SMART & SPECIAL)": SPECIAL_BEHAVIOR_FAMILY + ["kneading", "air_biscuit", "bunny_kick", "rolling", "tail_chase", "batting", "toy_juggle_kick", "play_yarn_quick_kick_release", "play_turn_taking_pat", "crowd_gentle_step_aside", "shadow_box", "ekekek", "startled_arch", "crab_walk", "victory_wiggle", "proud_sit", "bed_bounce"]
}


class CatStateMachine:
    def __init__(self, cat):
        self.cat = cat
        self.state = "idle"
        self.timer = 3.5

    def change_state(self, new_state, duration=5.5, allow_unique_remap=True):
        if allow_unique_remap and hasattr(self.cat, "resolve_unique_variant"):
            new_state = self.cat.resolve_unique_variant(new_state)

        if self.state == new_state and self.timer > 0.25:
            return
        prev_state = self.state
        self.state = new_state
        self.timer = max(0.2, float(duration))
        self.cat.state_blend = 0.0
        self.cat.hover_stuck_timer = 0.0
        self.cat.pick_expression_for_state(new_state)
        if hasattr(self.cat, "gain_ai_xp"):
            self.cat.gain_ai_xp(1.2)

        if new_state != "carrying_icon" and (prev_state in ("carrying_icon", "seeking_icon") or getattr(self.cat, "grabbed_icon", None) is not None):
            if hasattr(self.cat, "release_grabbed_icon_safe"):
                self.cat.release_grabbed_icon_safe()

        if prev_state in SOCIAL_PAIRED_STATES and new_state not in SOCIAL_PAIRED_STATES:
            self.cat.groom_partner = None
            self.cat.social_partner = None
            self.cat.groom_cooldown = 6.0
            self.cat.social_cooldown = 5.5

        if new_state in STATIONARY_STATES:
            self.cat.target_x = None

        reset_states = (
            set(CONTAINER_STATES) | set(AIR_STATES) | set(CLIMB_FAMILY) | {
                "drag", "land_roll", "land_spin_pose", "play_tail_somersault",
                "breakdance", "zoom_tail_tornado", "ai_magic_cape_spin"
            }
        )
        if prev_state in reset_states:
            self.cat.soft_body.reset_nodes_exact()
            self.cat.body_tilt = 0.0

        self.cat.soft_body.set_liquid_state(new_state)

    def _trigger_landing(self, vx, vy, prev_vy):
        impact = max(abs(prev_vy), abs(vy), getattr(self.cat, "peak_fall_vy", 0.0))
        self.cat.peak_fall_vy = 0.0
        self.cat.hover_stuck_timer = 0.0
        self.cat.body_tilt = 0.0
        self.cat.one_way_timer = 0.0
        self.cat.homing_pounce_active = False
        self.cat.soft_body.set_one_way_pass(False)

        if getattr(self.cat, "pounce_chain_remaining", 0) > 0:
            self.cat.snap_to_surface(brake_horizontal=True)
            if self.cat.continue_multi_jump_hunt():
                return

        if self.cat.carried_item is not None:
            self.cat.snap_to_surface(brake_horizontal=True)
            self.cat.stretch_x = 1.24
            self.cat.stretch_y = 0.76
            self.cat.spawn_particle("dust", 0, 22)
            if self.cat.carried_item.item_type == "trash_file":
                self.change_state("carrying_trash", 4.5, allow_unique_remap=False)
            else:
                self.cat.pick_escape_target()
                self.change_state("carrying", 4.0, allow_unique_remap=False)
            return

        perch = self.cat.get_supporting_perch()
        near_cliff = False
        if perch is not None:
            cx = self.cat.soft_body.center_body.position.x
            near_cliff = (cx < perch[0] + 34.0) or (cx > perch[1] - 34.0)

        if near_cliff:
            self.cat.snap_to_surface(brake_horizontal=True)
            self.cat.spawn_particle("dust", 0, 20)
            self.change_state("land_cliff_edge_grip", 0.95, allow_unique_remap=False)
            return

        if impact > 660.0:
            self.cat.snap_to_surface(brake_horizontal=True)
            self.cat.stretch_x = 1.56
            self.cat.stretch_y = 0.48
            self.cat.bob_y = 14.0
            self.cat.spawn_particle("dust", -24, 22)
            self.cat.spawn_particle("dust", 24, 22)
            heavy_pool = [
                "land_splat_pancake", "land_superhero", "land_hero_pose_firm",
                "land_thunder_shockwave_pose", "land_martial_arts_stance", "land_heavy",
                "land_butt_bounce", "land_spring_bounce", "land_pudding_jiggle",
                "land_cushion_squish", "land_elastic_pancake_pop"
            ]
            land_choice = self.cat.pick_unique_state(heavy_pool)
            if land_choice in ("land_heavy", "land_splat_pancake"):
                self.cat.spawn_particle("dizzy_star", 0, -42)
            else:
                self.cat.spawn_particle("star", 0, -36)
            self.change_state(land_choice, 1.15, allow_unique_remap=False)
        elif abs(vx) > 165.0 and impact > 290.0:
            self.cat.snap_to_surface(brake_horizontal=False)
            self.cat.spawn_particle("dust", -18, 22)
            self.cat.spawn_particle("dust", 18, 22)
            slide_pool = [
                "land_ninja_slide", "land_roll", "land_spin_pose", "land_catwalk_pose",
                "land_feather_pirouette", "land_olympic_10_score", "land_thunder_shockwave_pose",
                "land_martial_arts_stance", "land_breakdance_freeze", "land_gymnast_salute",
                "land_spring_bounce", "land_superhero"
            ]
            land_choice = self.cat.pick_unique_state(slide_pool)
            self.change_state(land_choice, 0.98, allow_unique_remap=False)
        else:
            self.cat.snap_to_surface(brake_horizontal=True)
            self.cat.stretch_x = 1.28
            self.cat.stretch_y = 0.74
            self.cat.bob_y = 8.0
            self.cat.spawn_particle("dust", -14, 22)
            self.cat.spawn_particle("dust", 14, 22)
            soft_pool = [
                "land_feather_pirouette", "land_zen_feather_touch", "land_olympic_10_score",
                "land_velvet_paw_touch", "land_tiptoe_grace", "land_gymnast_salute",
                "land_pudding_jiggle", "land_cushion_squish", "land_soft_cushion",
                "land_hero_pose_firm", "land_happy_paw_stomp", "land_martial_arts_stance",
                "land_breakdance_freeze", "land_catwalk_pose", "land_elastic_pancake_pop",
                "land_spring_bounce", "land_butt_bounce", "land_spin_pose", "land_soft"
            ]
            land_choice = self.cat.pick_unique_state(soft_pool)
            self.change_state(land_choice, 0.92, allow_unique_remap=False)

    def update(self, dt, routine_mgr):
        if getattr(self.cat, "lab_locked_state", None) is not None:
            locked_st = self.cat.lab_locked_state
            if self.state != locked_st:
                self.change_state(locked_st, 1.15, allow_unique_remap=False)
            else:
                self.timer = 0.85
            if getattr(self.cat, "lab_locked_expression", None):
                self.cat.locked_expression = self.cat.lab_locked_expression
                self.cat.expression = self.cat.lab_locked_expression
            return

        self.timer -= dt
        if self.cat.is_dragging:
            self.cat.peak_fall_vy = 0.0
            self.cat.hover_stuck_timer = 0.0
            self.cat.pounce_chain_remaining = 0
            self.cat.homing_pounce_active = False
            self.change_state("drag", 0.5, allow_unique_remap=False)
            return

        vx, vy = self.cat.soft_body.center_body.velocity
        prev_vy = getattr(self.cat, "prev_vy", 0.0)
        cx, cy = self.cat.soft_body.center_body.position
        on_surface = self.cat.is_on_surface()

        if self.state == "drag":
            if not on_surface:
                self.cat.peak_fall_vy = max(260.0, abs(vy))
                fall_st = self.cat.pick_unique_state(FALL_FAMILY)
                self.change_state(fall_st, 3.5, allow_unique_remap=False)
                return
            else:
                self._trigger_landing(vx, vy, max(prev_vy, 320.0))
                return

        if self.state in CLIMB_FAMILY:
            self.cat.hover_stuck_timer = 0.0
            if self.timer <= 0:
                self.cat.stack_cooldown = 1.6
                self.cat.snap_to_surface(brake_horizontal=True)
                perch_sits = ["perch_eagle_watch", "perch_tail_dangle", "perch_paw_grip", "perch_wind_breeze", "perch_loaf_cloud", "perch_zen_overlook_crowd", "sitting_tail_wrap"] + CLIFF_EDGE_FAMILY
                self.change_state(self.cat.pick_unique_state(perch_sits), random.uniform(6.0, 10.0), allow_unique_remap=False)
            return

        if self.state in CONTAINER_STATES:
            self.cat.hover_stuck_timer = 0.0
            rate = 2.2 if self.state in ("rummage_trash", "tube_stuck_walk") else (1.5 if self.cat.stats["energy"] > 75 else 0.95)
            self.cat.boredom_accum += dt * rate
            max_boredom = 5.5 if self.state in ("rummage_trash", "tube_stuck_walk") else 8.5
            if self.timer <= 0 or self.cat.boredom_accum >= max_boredom:
                was_rummaging = (self.state == "rummage_trash")
                was_tube = (self.state == "tube_stuck_walk")
                bin_ref = self.cat.current_container
                self.cat.boredom_accum = 0.0
                if was_rummaging:
                    self.cat.item_cooldowns["recycle_bin"] = random.uniform(30.0, 45.0)
                if was_tube:
                    self.cat.item_cooldowns["cardboard_tube"] = random.uniform(25.0, 38.0)
                self.cat.leave_container()
                if was_rummaging and bin_ref is not None and getattr(self.cat, "spawn_trash_callback", None):
                    bx, by = bin_ref.body.position
                    self.cat.spawn_trash_callback(bx, by - 36)
                self.cat.walk_away_from(self.cat.soft_body.center_body.position.x, min_dist=180.0)
            return

        if not on_surface and abs(vy) < 24.0:
            self.cat.hover_stuck_timer = getattr(self.cat, "hover_stuck_timer", 0.0) + dt
            if self.cat.hover_stuck_timer > 0.14:
                self.cat.hover_stuck_timer = 0.0
                self.cat.one_way_timer = 0.55
                self.cat.soft_body.set_one_way_pass(True)
                self.cat.soft_body.set_position(cx, cy + 10.0, vx, 210.0)
                if self.state not in AIR_STATES:
                    self.change_state(self.cat.pick_unique_state(FALL_FAMILY), 2.5, allow_unique_remap=False)
                return
        else:
            self.cat.hover_stuck_timer = 0.0

        if on_surface and vy >= -25.0 and abs(vy) < 62.0:
            self.cat.grounded_time += dt
            self.cat.air_time = 0.0
        elif not on_surface:
            self.cat.air_time += dt
            self.cat.grounded_time = 0.0
            if vy > 0:
                self.cat.peak_fall_vy = max(getattr(self.cat, "peak_fall_vy", 0.0), vy)

        if self.state not in AIR_STATES and self.state not in CLIMB_FAMILY and self.state not in RUN_FAMILY and self.state not in (
            "puffed", "carrying", "carrying_trash", "carrying_icon",
            "happy_hop", "bed_bounce", "crab_walk", "walk_happy_skip", "walk_sideways_hop",
            "ai_bestie_tandem_prance", "crowd_gentle_step_aside", "crowd_squeeze_slip_out",
            "crowd_polite_tiptoe_around", "crowd_duck_under_leap"
        ):
            if not on_surface and (vy > 135.0 or self.cat.air_time >= 0.045):
                self.cat.peak_fall_vy = max(getattr(self.cat, "peak_fall_vy", 0.0), vy, 220.0)
                if cx < 76.0 or cx > self.cat.screen_w - 76.0:
                    self.change_state("wall_slide", 2.5, allow_unique_remap=False)
                else:
                    fall_st = self.cat.pick_unique_state(FALL_FAMILY)
                    self.change_state(fall_st, 3.5, allow_unique_remap=False)
                return

        if self.state in AIR_STATES:
            if vy > 0:
                self.cat.peak_fall_vy = max(getattr(self.cat, "peak_fall_vy", 0.0), vy)
            can_land = (self.cat.one_way_timer <= 0.12) or (cy >= self.cat.screen_h - 86)
            landed = can_land and (
                (on_surface and vy >= -25.0 and abs(vy) < 75.0)
                or (self.cat.grounded_time >= 0.03)
                or (prev_vy > 70.0 and abs(vy) < 48.0)
                or (self.timer <= 0.0 and on_surface)
            )
            if landed:
                self._trigger_landing(vx, vy, prev_vy)
            return

        if on_surface and self.cat.carried_item is None and self.cat.claimed_item is None:
            hunger_limit = 64.0 if self.cat.has_trait("foodie") else 54.0
            if self.cat.stats["energy"] < 28.0 and self.state not in SLEEP_FAMILY and self.state not in ("yawning", "sit_sleepy_eye_rub", "sleep_drowsy_head_bob", "walk_sleepy_slow_wobble"):
                if self.state in SIT_FAMILY or self.state in LOAF_FAMILY or self.state in SPLOOT_FAMILY:
                    self.change_state(self.cat.pick_unique_state(["sit_sleepy_eye_rub", "sleep_drowsy_head_bob", "yawning"]), 2.8, allow_unique_remap=False)
                    return
            elif self.cat.stats["hunger"] < hunger_limit and self.state not in BEG_FAMILY and self.state not in EAT_FAMILY and self.state not in DRINK_FAMILY and self.state not in SLEEP_FAMILY and self.state not in ("walk_hungry_food_search", "ai_food_radar_scan", "ai_cursor_hypnosis_beg"):
                if self.state in SIT_FAMILY or self.state in LOAF_FAMILY or self.state in SPLOOT_FAMILY or self.state in GROOM_FAMILY:
                    if hasattr(self.cat, "trigger_smart_hunger_behavior"):
                        self.cat.trigger_smart_hunger_behavior()
                    else:
                        self.change_state(self.cat.pick_unique_state(BEG_FAMILY), random.uniform(4.2, 6.5), allow_unique_remap=False)
                    return

        if self.timer <= 0:
            if self.state in ("peek_edge", "perch_cliff_peek_down"):
                if self.state == "perch_cliff_peek_down" and random.random() < 0.45 and not self.cat.has_trait("cliff_watcher"):
                    self.cat.start_jump_down(target_x=self.cat.drop_target_x)
                elif self.state == "peek_edge":
                    self.cat.start_jump_down(target_x=self.cat.drop_target_x)
                else:
                    self.change_state(self.cat.pick_unique_state(CLIFF_EDGE_FAMILY), random.uniform(4.0, 6.5), allow_unique_remap=False)
                return
            if self.state == "seeking_icon":
                self.cat.begin_carrying_icon()
                return
            if self.state == "carrying_icon":
                self.cat.finish_icon_heist()
                return
            if self.state == "seeking_social":
                self.cat.trigger_social_arrival()
                return
            if self.state == "walk_hungry_food_search":
                self.change_state(self.cat.pick_unique_state(BEG_FAMILY), random.uniform(4.5, 6.8), allow_unique_remap=False)
                return
            if self.state in ("shadow_hunt_stalk", "ai_detective_magnifying_sniff"):
                self.cat.grounded_time = 0.0
                self.cat.peak_fall_vy = 240.0
                self.cat.soft_body.set_position(cx, cy - 10, self.cat.direction * 185.0, -340.0)
                self.cat.spawn_particle("sparkle", 28 * self.cat.direction, 16)
                self.change_state("shadow_hunt_pounce", 0.55, allow_unique_remap=False)
                return
            if self.state in ("zoom_tail_tornado", "ai_magic_cape_spin"):
                self.cat.spawn_particle("dizzy_star", 0, -40)
                self.change_state("land_pudding_jiggle", 1.2, allow_unique_remap=False)
                return
            if self.state in GROOM_FAMILY and random.random() < 0.45:
                self.cat.spawn_particle("sparkle", 0, -28)
                self.change_state("groom_fluffy_shake", 1.15, allow_unique_remap=False)
                return
            if self.state in ("play_wiggle_warmup", "play_pounce_feint", "play_shadow_pounce"):
                if not self.cat.jump_to_random_perch():
                    tx = cx + self.cat.direction * random.uniform(130, 220)
                    self.cat.perform_pounce(tx, cy - random.uniform(80, 150), style=self.cat.pick_unique_state(JUMP_FAMILY))
                return
            if self.state in LAND_FAMILY or self.state in (
                "victory_wiggle", "play_victory_prance", "proud_sit",
                "nudge_icon", "icon_tap_play", "corner_fish_out",
                "batting", "toy_juggle_kick", "play_yarn_quick_kick_release",
                "play_turn_taking_pat", "crowd_gentle_step_aside", "crowd_squeeze_slip_out",
                "crowd_polite_tiptoe_around", "crowd_duck_under_leap",
                "groom_fluffy_shake", "feather_high_swat", "feather_stalk_wiggle"
            ):
                if self.cat.is_on_perch():
                    perch_sits = ["perch_eagle_watch", "perch_tail_dangle", "perch_paw_grip", "perch_wind_breeze", "perch_loaf_cloud", "perch_zen_overlook_crowd"] + CLIFF_EDGE_FAMILY
                    next_calm = self.cat.pick_unique_state(perch_sits)
                else:
                    next_calm = self.cat.pick_unique_state(SIT_FAMILY + LOAF_FAMILY[:8])
                self.change_state(next_calm, random.uniform(5.0, 8.5), allow_unique_remap=False)
                return
            if self.state in DANCE_FAMILY or self.state in RUN_FAMILY or self.state in SOCIAL_ACTION_STATES:
                next_rest = self.cat.pick_unique_state(SIT_FAMILY + LOAF_FAMILY + SPLOOT_FAMILY[:8])
                self.change_state(next_rest, random.uniform(5.5, 9.0), allow_unique_remap=False)
                return
            self.decide_next_state(routine_mgr)

    def decide_next_state(self, routine_mgr):
        if self.cat.carried_item is not None:
            if self.cat.target_x is None:
                self.cat.pick_escape_target()
            self.change_state("carrying", 4.0, allow_unique_remap=False)
            return

        prev_s = self.state
        is_introvert = self.cat.has_trait("introvert")

        if prev_s in SLEEP_FAMILY and random.random() < 0.72:
            wake_stretch = self.cat.pick_unique_state(["stretch_dragon_awaken_arch", "stretch_full_body_wake", "stretch_morning_yawn", "stretch_twist_yawn", "stretch_big_arch", "yawning", "cat_yoga_routine"])
            self.change_state(wake_stretch, random.uniform(3.2, 4.8), allow_unique_remap=False)
            return

        hunger_thresh = 66.0 if self.cat.has_trait("foodie") else 56.0
        if self.cat.stats["hunger"] < hunger_thresh:
            if hasattr(self.cat, "trigger_smart_hunger_behavior"):
                self.cat.trigger_smart_hunger_behavior()
            else:
                beg_mode = self.cat.pick_unique_state(BEG_FAMILY + ["sit_hunger_drool_watch", "ai_food_radar_scan", "ai_cursor_hypnosis_beg"])
                self.change_state(beg_mode, random.uniform(4.5, 7.0), allow_unique_remap=False)
            return

        perch = self.cat.get_supporting_perch()
        if perch is not None:
            cx_now = self.cat.soft_body.center_body.position.x
            near_edge = (cx_now < perch[0] + 38.0) or (cx_now > perch[1] - 38.0)
            cliff_prob = 0.68 if (near_edge or self.cat.has_trait("cliff_watcher")) else 0.25
            if random.random() < cliff_prob:
                if cx_now < perch[0] + 38.0:
                    self.cat.set_direction(-1, force=True)
                elif cx_now > perch[1] - 38.0:
                    self.cat.set_direction(1, force=True)
                cliff_st = self.cat.pick_unique_state(CLIFF_EDGE_FAMILY + ["perch_eagle_watch", "perch_tail_dangle", "sploot_cliff_hang_chin"])
                self.change_state(cliff_st, random.uniform(4.2, 7.0), allow_unique_remap=False)
                return

        if (prev_s in WALK_FAMILY or prev_s in RUN_FAMILY) and random.random() < 0.42:
            pool_post = SOLITARY_FAMILY + STRETCH_FAMILY if is_introvert else STRETCH_FAMILY + SPECIAL_BEHAVIOR_FAMILY + GROOM_FAMILY[:8]
            post_walk = self.cat.pick_unique_state(pool_post)
            dur = 2.4 if post_walk in ("shadow_hunt_stalk", "zoom_tail_tornado", "ai_magic_cape_spin") else random.uniform(3.8, 6.0)
            self.change_state(post_walk, dur, allow_unique_remap=False)
            return

        music_prob = 0.75 if self.cat.has_trait("musical") else (0.18 if is_introvert else 0.48)
        if self.cat.listening_music and random.random() < music_prob:
            dance_style = self.cat.pick_unique_state(DANCE_FAMILY)
            self.change_state(dance_style, random.uniform(4.5, 7.5), allow_unique_remap=False)
            return

        sleepy_by_clock = routine_mgr.is_cat_sleepy_time(self.cat.chrono_type)
        is_peak = routine_mgr.is_cat_peak_time(self.cat.chrono_type)

        if self.cat.stats["energy"] < 30.0 or (sleepy_by_clock and random.random() < 0.55):
            if self.state not in SLEEP_FAMILY + ["yawning", "stretch_morning_yawn", "stretch_twist_yawn", "sit_drowsy_nod", "sit_sleepy_eye_rub", "sleep_drowsy_head_bob", "loaf_head_tuck_sleep"]:
                self.change_state(self.cat.pick_unique_state(["sit_sleepy_eye_rub", "sleep_drowsy_head_bob", "yawning", "stretch_morning_yawn", "sit_drowsy_nod"]), 2.8, allow_unique_remap=False)
            else:
                self.change_state(self.cat.pick_unique_state(SLEEP_FAMILY), random.uniform(11.0, 17.0), allow_unique_remap=False)
            return

        if self.state in ("yawning", "stretch_morning_yawn", "stretch_twist_yawn", "sit_drowsy_nod", "sit_sleepy_eye_rub", "sleep_drowsy_head_bob", "loaf_head_tuck_sleep") and (self.cat.stats["energy"] < 38.0 or sleepy_by_clock):
            self.change_state(self.cat.pick_unique_state(SLEEP_FAMILY), random.uniform(11.0, 17.0), allow_unique_remap=False)
            return

        hygiene_val = self.cat.stats.get("hygiene", 100.0)
        if hygiene_val < (68 if self.cat.has_trait("clean") else 44) and random.random() < 0.72:
            self.change_state(self.cat.pick_unique_state(GROOM_FAMILY), random.uniform(4.5, 7.2), allow_unique_remap=False)
            return

        social_prob = 0.03 if is_introvert else (0.62 if self.cat.has_trait("affectionate") else 0.42)
        if (self.cat.social_cooldown <= 0 or self.cat.groom_cooldown <= 0) and random.random() < social_prob:
            if self.cat.seek_social_partner():
                return

        if self.cat.icon_mgr and self.cat.icon_mgr.enabled and self.cat.icon_nudge_cooldown <= 0:
            icon_prob = 0.56 if (self.cat.has_trait("icon_organizer") or self.cat.has_trait("icon_thief") or self.cat.has_trait("mischievous")) else (0.38 if (self.cat.has_trait("playful") or self.cat.has_trait("curious")) else 0.22)
            if random.random() < icon_prob:
                if self.cat.seek_desktop_icon_play():
                    return

        _, cy = self.cat.soft_body.center_body.position
        floor_cats_cnt = sum(
            1 for o in getattr(self.cat, "other_cats_ref", [])
            if getattr(o, "alive_flag", True) and o.soft_body.center_body.position.y >= self.cat.screen_h - 140
        )
        crowded_floor = floor_cats_cnt >= 5

        if (cy < self.cat.screen_h - 320 or self.cat.standing_on_cat is not None) and not crowded_floor and not self.cat.has_trait("cliff_watcher") and random.random() < (0.18 if self.cat.has_trait("climber") else 0.30):
            if self.cat.start_jump_down():
                return

        vertical_chance = 0.65 if crowded_floor else (0.52 if (self.cat.has_trait("climber") or self.cat.has_trait("acrobat") or self.cat.has_trait("parkour_master") or self.cat.has_trait("cliff_watcher") or self.cat.has_trait("hyperactive") or is_introvert) else (0.26 if is_peak else 0.18))
        if random.random() < vertical_chance and self.cat.can_jump():
            if self.cat.jump_to_random_perch():
                return

        buckets = ["sit", "loaf", "sploot", "groom", "walk", "run", "stretch", "play", "special"]
        base_w = [14.0, 12.0, 10.0, 11.0, 14.0, 8.0, 8.0, 12.0, 9.0]

        if is_introvert or self.cat.has_trait("zen_master") or self.cat.has_trait("daydreamer"):
            base_w[0] += 10.0
            base_w[1] += 8.0
            base_w[6] += 6.0
            base_w[8] += 8.0
        if self.cat.has_trait("lazy"):
            base_w[1] += 12.0
            base_w[2] += 12.0
        if self.cat.has_trait("clean"):
            base_w[3] += 16.0
        if self.cat.has_trait("playful") or self.cat.has_trait("hyperactive") or self.cat.has_trait("acrobat") or self.cat.has_trait("parkour_master"):
            base_w[4] += 6.0
            base_w[5] += 12.0
            base_w[7] += 12.0
        if self.cat.has_trait("shadow_stalker") or self.cat.has_trait("curious"):
            base_w[4] += 8.0
            base_w[8] += 10.0

        bw = getattr(self.cat, "ai_bucket_weights", {})
        adj_weights = [max(0.05, float(w) * float(bw.get(b_key, 1.0))) for w, b_key in zip(base_w, buckets)]
        try:
            cat_bucket = random.choices(buckets, weights=adj_weights)[0]
        except Exception:
            cat_bucket = random.choice(buckets)

        for b_key in buckets:
            cur_w = float(bw.get(b_key, 1.0))
            if b_key == cat_bucket:
                bw[b_key] = max(0.55, cur_w * 0.88)
            else:
                bw[b_key] = min(1.65, cur_w + 0.04)

        if cat_bucket == "sit":
            pool_sit = SOLITARY_FAMILY + SIT_FAMILY[:15] if is_introvert else SIT_FAMILY
            next_s = self.cat.pick_unique_state(pool_sit)
            self.change_state(next_s, random.uniform(4.2, 7.2), allow_unique_remap=False)
        elif cat_bucket == "loaf":
            next_s = self.cat.pick_unique_state(LOAF_FAMILY)
            self.change_state(next_s, random.uniform(5.0, 8.5), allow_unique_remap=False)
        elif cat_bucket == "sploot":
            next_s = self.cat.pick_unique_state(SPLOOT_FAMILY)
            self.change_state(next_s, random.uniform(4.8, 8.0), allow_unique_remap=False)
        elif cat_bucket == "groom":
            next_s = self.cat.pick_unique_state(GROOM_FAMILY)
            self.change_state(next_s, random.uniform(4.2, 6.8), allow_unique_remap=False)
        elif cat_bucket == "walk":
            if self.cat.is_on_perch():
                next_s = random.choice(["perch_balance_walk", "walk_tightrope_acrobat"])
            else:
                next_s = self.cat.pick_unique_state(WALK_FAMILY)
            self.cat.pick_random_target()
            self.change_state(next_s, random.uniform(4.2, 7.2), allow_unique_remap=False)
        elif cat_bucket == "run":
            if self.cat.is_on_perch():
                next_s = "walk_tightrope_acrobat"
            else:
                next_s = self.cat.pick_unique_state(RUN_FAMILY)
            self.cat.pick_random_target()
            self.change_state(next_s, random.uniform(3.8, 6.2), allow_unique_remap=False)
        elif cat_bucket == "stretch":
            next_s = self.cat.pick_unique_state(STRETCH_FAMILY)
            if next_s == "zombie_stretch":
                self.cat.pick_random_target()
            self.change_state(next_s, random.uniform(3.5, 5.5), allow_unique_remap=False)
        elif cat_bucket == "special":
            next_s = self.cat.pick_unique_state(SPECIAL_BEHAVIOR_FAMILY)
            dur = 2.4 if next_s in ("shadow_hunt_stalk", "ai_detective_magnifying_sniff", "zoom_tail_tornado", "ai_magic_cape_spin") else random.uniform(4.0, 6.2)
            self.change_state(next_s, dur, allow_unique_remap=False)
        else:
            next_s = self.cat.pick_unique_state(PLAY_FAMILY)
            if next_s == "backflip":
                if not self.cat.perform_backflip():
                    self.change_state(self.cat.pick_unique_state(SIT_FAMILY), 5.0, allow_unique_remap=False)
            elif next_s in ("super_jump_prep", "high_jump_prep", "ultra_jump_prep"):
                self.change_state(next_s, 0.50, allow_unique_remap=False)
            elif next_s == "pounce_prep":
                self.change_state("pounce_prep", 0.45, allow_unique_remap=False)
            elif next_s in ("happy_hop", "play_victory_prance"):
                self.cat.pick_random_target()
                self.change_state(next_s, random.uniform(4.2, 6.8), allow_unique_remap=False)
            else:
                self.change_state(next_s, random.uniform(4.2, 6.8), allow_unique_remap=False)
