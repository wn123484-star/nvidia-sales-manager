import math
import random
import time
from PySide6.QtGui import QColor, QPen, QBrush, QPainterPath, QFont
from PySide6.QtCore import Qt, QPointF, QRectF
from src.physics.soft_body import LiquidSoftBody
from src.behavior.state_machine import (
    CatStateMachine, STATIONARY_STATES, AIR_STATES, SOCIAL_PAIRED_STATES,
    SIT_FAMILY, LOAF_FAMILY, SPLOOT_FAMILY, SLEEP_FAMILY, GROOM_FAMILY,
    WALK_FAMILY, STRETCH_FAMILY, PLAY_FAMILY, EAT_FAMILY, DRINK_FAMILY,
    JUMP_FAMILY, FALL_FAMILY, LAND_FAMILY, MUTUAL_GROOM_STATES
)
from src.behavior.state_machine import RUN_FAMILY, BEG_FAMILY
from src.behavior.state_machine import DANCE_FAMILY, BOX_FAMILY, GLASS_FAMILY, BED_FAMILY, ROOMBA_FAMILY, SCRATCH_FAMILY, CLIMB_FAMILY, LASER_SWAT_FAMILY, SUN_FAMILY, CONTAINER_STATES
from src.behavior.state_machine import SPECIAL_BEHAVIOR_FAMILY
from src.behavior.state_machine import SOLITARY_FAMILY, MONEY_FAMILY, SOCIAL_ACTION_STATES
from src.behavior.routine import TRAIT_TYPES, CONFLICTING_TRAITS, sanitize_traits
from src.behavior.state_machine import QUEUE_SPECTATOR_FAMILY
from src.behavior.state_machine import CLIFF_EDGE_FAMILY


def lerp(a, b, t):
    if t <= 0.0:
        return a
    if t >= 1.0:
        return b
    smooth_t = 1.0 - math.exp(-t * 1.45)
    return a + (b - a) * min(1.0, max(0.0, smooth_t))


EYE_IRIS_COLORS = {
    "amber": ("#d97706", "#d97706"),
    "emerald": ("#10b981", "#10b981"),
    "sapphire": ("#0284c7", "#0284c7"),
    "gold": ("#eab308", "#eab308"),
    "amethyst": ("#9333ea", "#9333ea"),
    "ruby": ("#e11d48", "#e11d48"),
    "cyan_ice": ("#06b6d4", "#06b6d4"),
    "jade_lime": ("#84cc16", "#84cc16"),
    "sunset_orange": ("#f97316", "#f97316"),
    "sakura_rose": ("#f472b6", "#f472b6"),
    "heterochromia": ("#0284c7", "#eab308"),
    "hetero_rose_ice": ("#f472b6", "#06b6d4"),
    "hetero_emerald_gold": ("#10b981", "#eab308"),
    "obsidian": ("#1e293b", "#1e293b")
}

STATE_EXPR_POOL = {
    "eat": ["eat_nom_squeeze", "eat_savor_bliss", "eat_wide_chomp", "eat_chew_puff", "eat_starry_feast", "lick_lips_yummy", "hamster_pouch_munch", "gourmet_chef_kiss", "michelin_star_bliss"],
    "eat_polite_nibble": ["michelin_star_bliss", "gourmet_chef_kiss", "eat_savor_bliss"],
    "eat_greedy_gobble": ["eat_wide_chomp", "hamster_pouch_munch", "eat_starry_feast"],
    "eat_happy_tail_wag": ["eat_starry_feast", "sparkle_bliss_squint", "pure_joy_beam"],
    "eat_paw_hold": ["eat_nom_squeeze", "hamster_pouch_munch", "focused"],
    "eat_cheek_stuff_hamster": ["hamster_pouch_munch", "eat_chew_puff", "pure_joy_beam"],
    "eat_gourmet_sniff_bite": ["michelin_star_bliss", "gourmet_chef_kiss", "royal_monocle_smirk"],
    "eat_gourmet_slow_chew": ["michelin_star_bliss", "gourmet_chef_kiss", "royal_monocle_smirk"],
    "eat_chef_kiss_savor": ["michelin_star_bliss", "gourmet_chef_kiss", "sparkle_bliss_squint"],
    "eat_michelin_star_tasting": ["michelin_star_bliss", "royal_monocle_smirk", "gourmet_chef_kiss"],
    "eat_connoisseur_nod": ["royal_monocle_smirk", "michelin_star_bliss", "zen_lotus_smile"],
    "eat_vacuum_inhale": ["eat_wide_chomp", "hamster_pouch_munch", "zoomie_eyes"],
    "eat_fish_tail_slap": ["starry_hyped_grin", "eat_starry_feast", "pure_joy_beam"],
    "eat_happy_hum_sway": ["michelin_star_bliss", "gourmet_chef_kiss", "zen_lotus_smile"],
    "eat_happy_cheek_wiggle": ["hamster_pouch_munch", "sparkle_bliss_squint", "pure_joy_beam"],
    "eat_dainty_paw_wipe": ["royal_monocle_smirk", "gourmet_chef_kiss", "lick_lips_yummy"],
    "eat_tail_helicop_feast": ["eat_starry_feast", "pure_joy_beam", "hamster_pouch_munch"],
    "eat_noodle_slurp": ["eat_wide_chomp", "lick_lips_yummy", "hamster_pouch_munch"],
    "eat_happy_foot_stomp": ["starry_hyped_grin", "pure_joy_beam", "eat_starry_feast"],
    "drinking": ["drink_lap_squint", "drink_milk_stache", "zen_lotus_smile"],
    "drink_dainty_sip": ["royal_monocle_smirk", "zen_lotus_smile", "drink_lap_squint"],
    "drink_rapid_lap": ["drink_milk_stache", "drink_lap_squint", "pure_joy_beam"],
    "drink_paw_dip_lick": ["cool_smirk_wink", "lick_lips_yummy", "zen_lotus_smile"],
    "drink_messy_splash": ["drink_milk_stache", "pure_joy_beam", "hyper_derp_cross"],
    "drink_zen_slow_lap": ["zen_aura_glow", "zen_lotus_smile", "sparkle_bliss_squint"],
    "drink_milk_beard_lick": ["drink_milk_stache", "lick_lips_yummy", "uwu"],
    "drink_fountain_slurp": ["starry_hyped_grin", "drink_lap_squint", "pure_joy_beam"],
    "drink_milk_paw_scoop": ["royal_monocle_smirk", "cool_smirk_wink", "lick_lips_yummy"],
    "drink_boba_tea": ["boba_chew_bliss", "sparkle_bliss_squint", "star_struck_blush"],
    "boba_straw_slurp": ["boba_chew_bliss", "eat_wide_chomp", "galaxy_eyes"],
    "boba_pearl_chew": ["boba_chew_bliss", "hamster_pouch_munch", "pure_joy_beam"],
    "boba_bubble_blow": ["boba_chew_bliss", "sleepy_drool_bubble", "uwu"],
    "boba_cup_hug_sip": ["lovestruck_sparkle", "boba_chew_bliss", "zen_lotus_smile"],
    "boba_brain_freeze": ["brain_freeze_shock", "dizzy_spiral", "scared_wide"],
    "drink_boba_double_straw": ["boba_chew_bliss", "hamster_pouch_munch", "starry_hyped_grin"],
    "drink_boba_chew_dance": ["boba_chew_bliss", "starry_hyped_grin", "pure_joy_beam"],
    "drink_boba_happy_wiggle": ["boba_chew_bliss", "lovestruck_sparkle", "sparkle_bliss_squint"],
    "drink_boba_joy_spin": ["boba_chew_bliss", "starry_hyped_grin", "galaxy_eyes"],
    "drink_boba_slurp_spin_happy": ["boba_chew_bliss", "pure_joy_beam", "lovestruck_sparkle"],
    "drink_boba_ecstasy_glow": ["astral_dreamy_halo", "boba_chew_bliss", "sparkle_bliss_squint"],
    "drink_boba_galaxy_slurp": ["astral_dreamy_halo", "galaxy_eyes", "boba_chew_bliss"],
    "money_roll_bath": ["money_eyes", "gold_coin_eyes", "cash_rain_bliss", "rich_sunglasses_gold"],
    "money_paw_count": ["royal_monocle_smirk", "gold_coin_eyes", "money_eyes", "diamond_sparkle_eyes"],
    "money_guard_loaf": ["rich_sunglasses_gold", "royal_monocle_smirk", "money_eyes", "tsundere_blush_glare"],
    "money_happy_dance": ["cash_rain_bliss", "money_eyes", "gold_coin_eyes", "diamond_sparkle_eyes"],
    "money_fan_cool_off": ["royal_monocle_smirk", "rich_sunglasses_gold", "cool_smirk_wink"],
    "money_pillow_nap_dream": ["cash_rain_bliss", "money_eyes", "gold_coin_eyes"],
    "queue_polite_wait_sit": ["zen_lotus_smile", "curious", "uwu"],
    "queue_curious_tiptoe_peek": ["curious", "confused_question", "starry_hyped_grin"],
    "queue_impatient_paw_tap": ["tsundere_blush_glare", "pouty_hungry_cheeks", "side_eye"],
    "queue_cheerleader_watch": ["starry_hyped_grin", "pure_joy_beam", "lovestruck_sparkle"],
    "sit_spectator_popcorn_munch": ["hamster_pouch_munch", "curious", "prankster_snicker"],
    "crowd_synchronized_wave": ["pure_joy_beam", "starry_hyped_grin", "lovestruck_sparkle"],
    "crowd_gentle_step_aside": ["zen_lotus_smile", "royal_monocle_smirk", "content_purr"],
    "social_polite_bow_pass": ["zen_lotus_smile", "royal_monocle_smirk", "content_purr"],
    "play_turn_taking_pat": ["pure_joy_beam", "cool_smirk_wink", "uwu"],
    "laser_formation_flank_left": ["laser_target_lock", "matrix_code_eyes", "focused"],
    "laser_formation_flank_right": ["laser_target_lock", "matrix_code_eyes", "focused"],
    "perch_zen_overlook_crowd": ["royal_monocle_smirk", "zen_aura_glow", "proud"],
    "solitary_star_contemplate": ["astral_dreamy_halo", "zen_aura_glow", "introvert_calm_gaze"],
    "solitary_tail_hug_shy": ["tsundere_blush_glare", "introvert_shy_glance", "blush_shy"],
    "solitary_turn_back": ["tsundere_blush_glare", "introvert_calm_gaze", "deadpan"],
    "solitary_zen_breath": ["zen_aura_glow", "zen_lotus_smile", "zen_peace"],
    "solitary_ear_droop_think": ["introvert_shy_glance", "sleepy_teardrop_yawn", "sleepy_blink"],
    "solitary_quiet_paw_tuck": ["introvert_calm_gaze", "zen_aura_glow", "zen_peace"],
    "solitary_window_rain_watch": ["introvert_calm_gaze", "astral_dreamy_halo", "sleepy_teardrop_yawn"],
    "solitary_rain_melancholy": ["sleepy_teardrop_yawn", "introvert_calm_gaze", "crying_tears"],
    "solitary_shadow_gaze": ["matrix_code_eyes", "introvert_calm_gaze", "curious"],
    "solitary_cloud_daydream": ["astral_dreamy_halo", "zen_aura_glow", "galaxy_eyes"],
    "special_zen_levitate_meditate": ["zen_aura_glow", "astral_dreamy_halo", "zen_lotus_smile"],
    "special_air_swimming": ["pudding_wobble_eyes", "starry_hyped_grin", "pure_joy_beam"],
    "special_invisible_piano_play": ["royal_monocle_smirk", "sparkle_bliss_squint", "pure_joy_beam"],
    "ai_detective_magnifying_sniff": ["matrix_code_eyes", "royal_monocle_smirk", "sniff_scrunch"],
    "ai_eureka_lightbulb_perk": ["matrix_code_eyes", "starry_hyped_grin", "hyper_lightning_eyes"],
    "ai_chess_grandmaster_think": ["matrix_code_eyes", "royal_monocle_smirk", "focused"],
    "ai_quantum_calculation_gaze": ["matrix_code_eyes", "cyber_visor_glow", "laser_target_lock"],
    "ai_matrix_bullet_dodge": ["cyber_visor_glow", "matrix_code_eyes", "superman_hero_glare"],
    "ai_conductor_symphony": ["royal_monocle_smirk", "michelin_star_bliss", "zen_lotus_smile"],
    "ai_stargazer_constellation": ["astral_dreamy_halo", "galaxy_eyes", "zen_aura_glow"],
    "ai_shadow_boxing_champ": ["valkyrie_heroic_fierce", "superman_hero_glare", "hyper_lightning_eyes"],
    "ai_magic_cape_spin": ["royal_monocle_smirk", "cool_smirk_wink", "prankster_snicker"],
    "ai_gravity_defy_lean": ["cyber_visor_glow", "pixel_sunglasses", "cool_smirk_wink"],
    "ai_food_radar_scan": ["fish_daydream_eyes", "starving_sparkle_plead", "laser_target_lock"],
    "ai_cursor_hypnosis_beg": ["fish_daydream_eyes", "starving_sparkle_plead", "hypno_eyes"],
    "ai_bestie_secret_whisper": ["prankster_snicker", "lovestruck_sparkle", "cool_smirk_wink"],
    "ai_bestie_sync_tail_heart": ["lovestruck_sparkle", "heart_pupils", "astral_dreamy_halo"],
    "ai_bestie_tandem_prance": ["starry_hyped_grin", "pure_joy_beam", "lovestruck_sparkle"],
    "sit_quantum_blink": ["matrix_code_eyes", "cyber_visor_glow", "galaxy_eyes"],
    "sit_royal_scepter_tail": ["royal_monocle_smirk", "proud", "cat_smirk_fang"],
    "loaf_levitating_cloud_nine": ["astral_dreamy_halo", "zen_aura_glow", "zen_lotus_smile"],
    "loaf_toasted_brioche_puff": ["michelin_star_bliss", "content_purr", "zen_lotus_smile"],
    "sploot_liquid_mercury_flow": ["pudding_wobble_eyes", "cyber_visor_glow", "brain_empty"],
    "sploot_sunbeam_swim": ["astral_dreamy_halo", "sparkle_bliss_squint", "pure_joy_beam"],
    "sleep_cosmic_astral_snooze": ["astral_dreamy_halo", "zen_aura_glow", "zen_lotus_smile"],
    "sleep_twitching_whiskers_symphony": ["sleepy_teardrop_yawn", "zen_lotus_smile", "content_purr"],
    "groom_velvet_ear_polish": ["michelin_star_bliss", "sparkle_bliss_squint", "content_purr"],
    "groom_synchronized_double_paw": ["sparkle_bliss_squint", "pure_joy_beam", "uwu"],
    "walk_phantom_moon_glide": ["cyber_visor_glow", "astral_dreamy_halo", "cool_smirk_wink"],
    "walk_noble_lion_march": ["valkyrie_heroic_fierce", "royal_monocle_smirk", "proud"],
    "run_warp_speed_overdrive": ["cyber_visor_glow", "hyper_lightning_eyes", "valkyrie_heroic_fierce"],
    "run_cyber_parkour_dash": ["cyber_visor_glow", "matrix_code_eyes", "superman_hero_glare"],
    "jump_valkyrie_sky_pierce": ["valkyrie_heroic_fierce", "superman_hero_glare", "hyper_lightning_eyes"],
    "jump_double_helix_twist": ["cyber_visor_glow", "galaxy_eyes", "pudding_wobble_eyes"],
    "fall_zero_gravity_astronaut": ["astral_dreamy_halo", "cyber_visor_glow", "galaxy_eyes"],
    "fall_maple_seed_helicop": ["pudding_wobble_eyes", "dizzy_spiral", "starry_hyped_grin"],
    "land_thunder_shockwave_pose": ["valkyrie_heroic_fierce", "hyper_lightning_eyes", "superman_hero_glare"],
    "land_zen_feather_touch": ["zen_aura_glow", "zen_lotus_smile", "astral_dreamy_halo"],
    "stretch_dragon_awaken_arch": ["valkyrie_heroic_fierce", "hyper_lightning_eyes", "zen_aura_glow"],
    "stretch_lotus_bloom_reach": ["zen_aura_glow", "astral_dreamy_halo", "zen_lotus_smile"],
    "begging": ["starving_sparkle_plead", "fish_daydream_eyes", "teary_chibi_beg", "pleading", "drooling"],
    "beg_spin": ["starving_sparkle_plead", "fish_daydream_eyes", "teary_chibi_beg", "uwu"],
    "sad_mew": ["teary_chibi_beg", "pouty_hungry_cheeks", "crying_tears", "pleading"],
    "beg_double_paw_wave": ["starving_sparkle_plead", "fish_daydream_eyes", "teary_chibi_beg", "drooling"],
    "beg_polite_tap": ["starving_sparkle_plead", "teary_chibi_beg", "pleading", "lovestruck_sparkle"],
    "beg_dramatic_faint": ["dramatic_teary_wail", "teary_chibi_beg", "dizzy_spiral"],
    "beg_head_tilt_blink": ["starving_sparkle_plead", "teary_chibi_beg", "lovestruck_sparkle"],
    "beg_tail_wrap_quiver": ["teary_chibi_beg", "pouty_hungry_cheeks", "dramatic_teary_wail"],
    "beg_hat_in_hand": ["starving_sparkle_plead", "teary_chibi_beg", "pleading"],
    "beg_hop_bounce_plead": ["fish_daydream_eyes", "starving_sparkle_plead", "teary_chibi_beg"],
    "beg_sad_violin_paw": ["teary_chibi_beg", "pouty_hungry_cheeks", "crying_tears"],
    "beg_spin_head_tilt": ["starving_sparkle_plead", "fish_daydream_eyes", "uwu"],
    "beg_double_paw_pray_fast": ["starving_sparkle_plead", "fish_daydream_eyes", "teary_chibi_beg"],
    "beg_opera_singer_solo": ["opera_dramatic_vibrato", "dramatic_teary_wail", "crying_tears"],
    "beg_hypnotic_pendulum_paws": ["fish_daydream_eyes", "hypno_eyes", "starving_sparkle_plead"],
    "beg_puppy_eyes_chin_floor": ["starving_sparkle_plead", "teary_chibi_beg", "pleading"],
    "beg_paw_reach_air_grab": ["fish_daydream_eyes", "starving_sparkle_plead", "drooling"],
    "beg_bowl_tap_impatient": ["pouty_hungry_cheeks", "tsundere_blush_glare", "starving_sparkle_plead"],
    "beg_stomach_rumble_curl": ["pouty_hungry_cheeks", "teary_chibi_beg", "crying_tears"],
    "beg_stand_wave_frantic": ["fish_daydream_eyes", "opera_dramatic_vibrato", "starving_sparkle_plead"],
    "beg_empty_bowl_push": ["pouty_hungry_cheeks", "teary_chibi_beg", "starving_sparkle_plead"],
    "beg_tummy_pat_plead": ["fish_daydream_eyes", "pouty_hungry_cheeks", "drooling"],
    "beg_fish_phantom_grab": ["fish_daydream_eyes", "starving_sparkle_plead", "drooling"],
    "beg_kawaii_head_tilt_bounce": ["starving_sparkle_plead", "teary_chibi_beg", "lovestruck_sparkle"],
    "beg_floor_roll_starving": ["dramatic_teary_wail", "pouty_hungry_cheeks", "teary_chibi_beg"],
    "beg_paw_cross_pray": ["starving_sparkle_plead", "fish_daydream_eyes", "teary_chibi_beg"],
    "beg_sniff_air_hungry": ["fish_daydream_eyes", "sniff_scrunch", "drooling"],
    "beg_sad_tail_droop_sit": ["pouty_hungry_cheeks", "teary_chibi_beg", "crying_tears"],
    "beg_double_ear_fold_whine": ["teary_chibi_beg", "starving_sparkle_plead", "pouty_hungry_cheeks"],
    "beg_cursor_follow_plead": ["starving_sparkle_plead", "fish_daydream_eyes", "teary_chibi_beg"],
    "sit_hunger_drool_watch": ["fish_daydream_eyes", "drooling", "starving_sparkle_plead"],
    "walk_hungry_food_search": ["fish_daydream_eyes", "pouty_hungry_cheeks", "sniff_scrunch"],
    "sit_sleepy_eye_rub": ["sleepy_teardrop_yawn", "sleepy_yawn_tears", "sleepy_blink"],
    "sleep_drowsy_head_bob": ["sleepy_teardrop_yawn", "sleepy_blink", "zen_peace"],
    "sleep_exhausted_flop": ["sleepy_drool_bubble", "brain_empty", "deadpan"],
    "social_telepathic_forehead_link": ["matrix_code_eyes", "zen_aura_glow", "astral_dreamy_halo"],
    "mutual_groom_royal_coronation": ["royal_monocle_smirk", "lovestruck_sparkle", "sparkle_bliss_squint"],
    "dance_cyberpunk_neon_wave": ["cyber_visor_glow", "rich_sunglasses_gold", "starry_hyped_grin"],
    "proud_sit": ["royal_monocle_smirk", "money_eyes", "gold_coin_eyes", "proud"],
    "victory_wiggle": ["starry_hyped_grin", "money_eyes", "diamond_sparkle_eyes", "pure_joy_beam"]
}


class CatEntity:
    def __init__(
        self, space, x, y, breed_key, breeds_data, screen_w, screen_h,
        cat_id=1, name=None, chrono_type=None, trait_type=None, traits=None,
        perches=None, icon_mgr=None, spawn_trash_cb=None
    ):
        self.space = space
        self.cat_id = cat_id
        self.alive_flag = True
        self.breed_key = breed_key
        self.breeds_data = breeds_data
        default_key = "cow" if "cow" in breeds_data else next(iter(breeds_data))
        self.breed = breeds_data.get(breed_key, breeds_data[default_key])
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.perches = perches or []
        self.icon_mgr = icon_mgr
        self.spawn_trash_callback = spawn_trash_cb
        self.other_cats_ref = []

        self.name = name if name else f"Mèo #{cat_id}"
        valid_chronos = ("morning", "afternoon", "evening", "night")
        self.chrono_type = chrono_type if chrono_type in valid_chronos else random.choice(valid_chronos)

        seed_traits = []
        if isinstance(traits, list) and traits:
            seed_traits = list(traits)
        elif isinstance(self.breed.get("defaultTraits"), list) and self.breed.get("defaultTraits"):
            seed_traits = list(self.breed["defaultTraits"])
        elif trait_type:
            seed_traits = [trait_type]

        self.traits = sanitize_traits(seed_traits, fill_random=True, min_count=3, max_count=5)
        self.trait_type = self.traits[0]

        self.eye_color = self.breed.get("eyeColor", random.choice(list(EYE_IRIS_COLORS.keys())))
        self.tail_style = self.breed.get("tailStyle", random.choice(["normal", "long", "short", "bobtail", "fluffy"]))

        self.state_play_counts = {}
        self.expr_play_counts = {}
        self.ai_bucket_weights = {
            "sit": 1.0, "loaf": 1.0, "sploot": 1.0, "groom": 1.0,
            "walk": 1.0, "run": 1.0, "stretch": 1.0, "play": 1.0, "special": 1.0
        }
        self.ai_memory = {
            "xp": 0.0,
            "level": 1,
            "mood_state": "playful",
            "item_preferences": {},
            "social_bonds": {},
            "bestie_name": ""
        }
        self.recent_states = []
        self.recent_expressions = []

        self.soft_body = LiquidSoftBody(space, x, y, radius=34, num_nodes=12, group_id=10)
        self.direction = 1
        self.dir_flip_cooldown = 0.0
        self.groom_cooldown = 0.0
        self.social_cooldown = 0.0
        self.stack_cooldown = 0.0
        self.container_cooldown = 0.0
        self.icon_nudge_cooldown = 0.0
        self.expr_cooldown = 0.0
        self.food_seek_timer = 0.0
        self.toy_seek_timer = 0.0
        self.boredom_accum = 0.0
        self.one_way_timer = 0.0
        self.evade_cooldown = 0.0
        self.prev_vy = 0.0
        self.peak_fall_vy = 0.0
        self.grounded_time = 0.2
        self.air_time = 0.0
        self.state_blend = 1.0
        self.expression = "normal"
        self.locked_expression = "normal"

        self.pounce_chain_remaining = 0
        self.pounce_target_item = None
        self.pounce_target_pos = None
        self.homing_pounce_active = False

        all_item_keys = (
            "cat_grass_pot", "money_stack", "recycle_bin", "auto_feeder",
            "scratcher", "feather_wand", "cardboard_tube", "yarn",
            "bell_ball", "mouse_toy", "rubber_duck", "trash_file",
            "sunbeam", "boombox"
        )
        self.item_cooldowns = {k: 0.0 for k in all_item_keys}
        self.item_interest_accum = {k: 0.0 for k in all_item_keys}

        self.anim_time = random.uniform(0.0, 10.0)
        self.target_x = None
        self.target_y = None
        self.drop_target_x = None
        self.climb_target_x = None
        self.climb_target_y = None
        self.groom_partner = None
        self.social_partner = None
        self.last_x = x
        self.stuck_timer = 0.0
        self.is_dragging = False
        self.is_petted = False
        self.pet_accum = 0.0
        self.listening_music = False
        self.standing_on_cat = None
        self.current_container = None
        self.carried_item = None
        self.claimed_item = None
        self.corner_toy_ref = None
        self.grabbed_icon = None
        self.icon_target = None
        self.icon_heist_dest = None
        self.jump_cooldown = 0.0
        self.laser_offset = ((cat_id % 5) - 2) * 38.0

        self.stretch_x = 1.0
        self.stretch_y = 1.0
        self.bob_y = 0.0
        self.rear_bob_y = 0.0
        self.body_tilt = 0.0
        self.head_off_x = 34.0
        self.head_off_y = -28.0
        self.head_rot = 0.0
        self.eye_open = 1.0
        self.pupil_scale = 1.0
        self.neck_ext = 0.0
        self.ear_scale_y = 1.0
        self.ear_spread = 0.0
        self.leg_ext = 1.0
        self.tongue_ext = 1.0
        self.tail_scale = 1.0
        self.blink_timer = random.uniform(3.0, 6.5)
        self.afterimages = []

        self.stats = {"hunger": 100.0, "happiness": 85.0, "energy": 100.0, "hygiene": 95.0}
        self.particles = []
        self.fsm = CatStateMachine(self)

    def set_breed(self, key):
        if key in self.breeds_data:
            self.breed_key = key
            self.breed = self.breeds_data[key]
            if "eyeColor" in self.breed:
                self.eye_color = self.breed["eyeColor"]
            if "tailStyle" in self.breed:
                self.tail_style = self.breed["tailStyle"]
            if isinstance(self.breed.get("defaultTraits"), list) and self.breed["defaultTraits"]:
                self.traits = sanitize_traits(self.breed["defaultTraits"], fill_random=True, min_count=3, max_count=5)
                self.trait_type = self.traits[0]

    def pick_unique_state(self, candidates):
        if not candidates:
            return "sitting"
        if not hasattr(self, "recent_states"):
            self.recent_states = []
        if not hasattr(self, "state_play_counts"):
            self.state_play_counts = {}

        used_by_others = {
            o.fsm.state for o in self.other_cats_ref
            if o is not self and getattr(o, "alive_flag", True) and hasattr(o, "fsm")
        }
        cur_state = getattr(self.fsm, "state", None) if hasattr(self, "fsm") else None
        recent_set = set(self.recent_states[-min(len(candidates) - 1, 24):]) if len(candidates) > 1 else set()

        pool = [s for s in candidates if s not in used_by_others and s not in recent_set and s != cur_state]
        if not pool:
            pool = [s for s in candidates if s not in used_by_others and s != cur_state]
        if not pool:
            pool = [s for s in candidates if s != cur_state] or list(candidates)

        try:
            weights = [max(0.001, 1.0 / ((1.0 + max(0, int(self.state_play_counts.get(s, 0)))) ** 1.75)) for s in pool]
            chosen = random.choices(pool, weights=weights, k=1)[0]
        except Exception:
            chosen = random.choice(pool)

        self.state_play_counts[chosen] = self.state_play_counts.get(chosen, 0) + 1
        self.recent_states.append(chosen)
        if len(self.recent_states) > 36:
            self.recent_states.pop(0)
        return chosen

    def resolve_unique_variant(self, new_state):
        if new_state in SOCIAL_PAIRED_STATES:
            return new_state
        families = (
            SIT_FAMILY, LOAF_FAMILY, SPLOOT_FAMILY, SLEEP_FAMILY,
            GROOM_FAMILY, WALK_FAMILY, RUN_FAMILY, BEG_FAMILY,
            STRETCH_FAMILY, EAT_FAMILY, DRINK_FAMILY, FALL_FAMILY,
            LAND_FAMILY, JUMP_FAMILY, SPECIAL_BEHAVIOR_FAMILY
        )
        used_states = {
            o.fsm.state for o in self.other_cats_ref
            if o is not self and getattr(o, "alive_flag", True) and hasattr(o, "fsm")
        }
        if new_state not in used_states:
            return new_state
        for fam in families:
            if new_state in fam:
                return self.pick_unique_state(fam)
        return new_state

    def get_supporting_perch(self):
        if self.one_way_timer > 0.05:
            return None
        cx, cy = self.soft_body.center_body.position
        foot_y = cy + 31.0
        for (x1, x2, py) in self.perches:
            if (x1 - 16.0) <= cx <= (x2 + 16.0) and abs(foot_y - py) <= 16.0:
                return (x1, x2, py)
        return None

    def is_on_perch(self):
        return self.get_supporting_perch() is not None

    def is_on_surface(self):
        if self.standing_on_cat is not None or self.current_container is not None:
            return True
        if self.is_on_perch():
            return True
        _, cy = self.soft_body.center_body.position
        return (cy + 31.0) >= (self.screen_h - 48.0 - 7.0)

    def snap_to_surface(self, brake_horizontal=False):
        if self.is_dragging or self.current_container is not None or self.standing_on_cat is not None:
            return
        cx, cy = self.soft_body.center_body.position
        vx, vy = self.soft_body.center_body.velocity
        perch = self.get_supporting_perch()
        if perch is not None and vy >= -20.0:
            x1, x2, py = perch
            margin = 14.0 if self.fsm.state in CLIFF_EDGE_FAMILY else 22.0
            safe_x = max(x1 + margin, min(x2 - margin, cx))
            if (cx <= x1 + 26.0 or cx >= x2 - 26.0) and self.fsm.state in WALK_FAMILY and getattr(self, "lab_locked_state", None) is None:
                self.set_direction(-1 if cx <= x1 + 26.0 else 1, force=True)
                self.target_x = None
                cliff_choice = self.pick_unique_state(CLIFF_EDGE_FAMILY)
                if cliff_choice == "perch_cliff_nervous_backstep":
                    safe_x = max(x1 + 36.0, min(x2 - 36.0, cx))
                self.soft_body.set_position(safe_x, py - 31.0, 0.0, 0.0)
                self.fsm.change_state(cliff_choice, random.uniform(3.2, 5.2), allow_unique_remap=False)
                return
            new_vx = 0.0 if (brake_horizontal or self.fsm.state in STATIONARY_STATES) else vx * 0.78
            self.soft_body.set_position(safe_x, py - 31.0, new_vx, 0.0)
            return
        floor_y = self.screen_h - 48.0
        if (cy + 31.0) >= (floor_y - 6.0) and vy >= -15.0:
            new_vx = 0.0 if (brake_horizontal or self.fsm.state in STATIONARY_STATES) else vx
            self.soft_body.set_position(cx, floor_y - 31.0, new_vx, 0.0)

    def pick_expression_for_state(self, st):
        if not hasattr(self, "recent_expressions"):
            self.recent_expressions = []
        if not hasattr(self, "expr_play_counts"):
            self.expr_play_counts = {}

        is_hungry_now = self.stats.get("hunger", 100.0) < (64.0 if self.has_trait("foodie") else 54.0)
        is_beg_state = st in BEG_FAMILY or st in ("sit_hunger_drool_watch", "walk_hungry_food_search", "ai_food_radar_scan", "ai_cursor_hypnosis_beg")

        urgent_states = {
            "drag", "startled", "startled_arch", "puffed",
            "falling", "boba_brain_freeze", "beg_dramatic_faint",
            "sleep_exhausted_flop"
        }
        if (
            getattr(self, "lab_locked_state", None) is None
            and st not in urgent_states
            and not is_beg_state
            and not is_hungry_now
            and getattr(self, "expr_cooldown", 0.0) > 0.0
            and getattr(self, "locked_expression", None)
        ):
            self.expression = self.locked_expression
            return

        hungry_expr_pool = [
            "starving_sparkle_plead", "fish_daydream_eyes", "pouty_hungry_cheeks",
            "teary_chibi_beg", "pleading", "drooling", "dramatic_teary_wail", "crying_tears"
        ]

        if is_beg_state:
            pool = list(STATE_EXPR_POOL.get(st, hungry_expr_pool))
        elif is_hungry_now and st not in SLEEP_FAMILY and st not in EAT_FAMILY and st not in DRINK_FAMILY:
            pool = list(hungry_expr_pool)
        elif st in STATE_EXPR_POOL:
            pool = list(STATE_EXPR_POOL[st])
        elif st in SLEEP_FAMILY or st in ("sit_sleepy_eye_rub", "walk_sleepy_slow_wobble"):
            pool = ["zen_peace", "zen_lotus_smile", "content_purr", "sleepy_blink", "sleepy_drool_bubble", "sleepy_yawn_tears", "sleepy_teardrop_yawn"]
        elif st in LOAF_FAMILY:
            pool = ["content_purr", "zen_peace", "zen_lotus_smile", "smug", "sleepy_blink", "cool_smirk_wink", "cat_smirk_fang", "wink_left"]
        elif st in SPLOOT_FAMILY:
            pool = ["derp", "blep", "hyper_derp_cross", "pudding_wobble_eyes", "zen_peace", "sleepy_blink", "brain_empty", "deadpan"]
        elif st in GROOM_FAMILY:
            pool = ["content_purr", "sparkle_bliss_squint", "focused", "wink_left", "blush_shy", "lick_lips_yummy"]
        elif st in SIT_FAMILY:
            pool = [
                "normal", "content_purr", "uwu", "curious", "wink_right", "wink_left",
                "pure_joy_beam", "galaxy_eyes", "lovestruck_sparkle", "confused_question",
                "cat_smirk_fang", "cool_smirk_wink", "zen_lotus_smile", "side_eye"
            ]
        elif st in WALK_FAMILY:
            pool = ["normal", "curious", "focused", "proud", "cool_smirk_wink", "pure_joy_beam"]
        else:
            pool = ["normal", "content_purr", "uwu", "curious", "sparkle_bliss_squint"]

        recent_e = set(self.recent_expressions[-min(len(pool) - 1, 14):]) if len(pool) > 1 else set()
        cand_e = [e for e in pool if e not in recent_e] or pool
        try:
            weights = [max(0.001, 1.0 / ((1.0 + max(0, int(self.expr_play_counts.get(e, 0)))) ** 1.65)) for e in cand_e]
            chosen_e = random.choices(cand_e, weights=weights, k=1)[0]
        except Exception:
            chosen_e = random.choice(cand_e)

        self.expr_play_counts[chosen_e] = self.expr_play_counts.get(chosen_e, 0) + 1
        self.recent_expressions.append(chosen_e)
        if len(self.recent_expressions) > 22:
            self.recent_expressions.pop(0)

        self.locked_expression = chosen_e
        self.expression = self.locked_expression
        self.expr_cooldown = 2.4 if is_beg_state else 3.8

    def seek_social_partner(self):
        if not self.other_cats_ref or self.has_trait("introvert"):
            return False
        cx, cy = self.soft_body.center_body.position
        bonds = self.ai_memory.get("social_bonds", {}) if hasattr(self, "ai_memory") else {}
        candidates = []
        for other in self.other_cats_ref:
            if other is self or not getattr(other, "alive_flag", True) or other.has_trait("introvert"):
                continue
            if other.current_container is not None or other.is_dragging or other.fsm.state in AIR_STATES:
                continue
            ox, oy = other.soft_body.center_body.position
            dist_x = abs(ox - cx)
            if abs(oy - cy) < 55.0 and 50.0 <= dist_x <= 660.0:
                bond_score = float(bonds.get(str(other.name), 15.0))
                effective_score = dist_x - bond_score * 3.2
                candidates.append((effective_score, other))
        if not candidates:
            return False
        candidates.sort(key=lambda item: item[0])
        partner = candidates[0][1]
        ox, _ = partner.soft_body.center_body.position
        self.social_partner = partner
        side = -1 if cx < ox else 1
        self.target_x = max(90.0, min(self.screen_w - 90.0, ox + side * 40.0))
        self.fsm.change_state("seeking_social", 4.2, allow_unique_remap=False)
        return True

    def trigger_social_arrival(self):
        p = self.social_partner
        cx, cy = self.soft_body.center_body.position
        if p is None or not getattr(p, "alive_flag", True) or p.current_container is not None or p.is_dragging:
            self.social_partner = None
            self.fsm.change_state(self.pick_unique_state(SIT_FAMILY), 7.0, allow_unique_remap=False)
            return
        ox, oy = p.soft_body.center_body.position
        if math.hypot(ox - cx, oy - cy) > 145.0 or abs(oy - cy) > 48.0:
            self.social_partner = None
            self.fsm.change_state(self.pick_unique_state(SIT_FAMILY), 7.0, allow_unique_remap=False)
            return
        self.start_paired_interaction(p, ox - cx)

    def start_paired_interaction(self, other, dx):
        cx, cy = self.soft_body.center_body.position
        ox, oy = other.soft_body.center_body.position
        min_pair_x = min(cx, ox) - 18.0
        max_pair_x = max(cx, ox) + 18.0
        mid_pair_x = (cx + ox) * 0.5

        for third in getattr(self, "other_cats_ref", []):
            if third is self or third is other or not getattr(third, "alive_flag", True) or third.current_container is not None:
                continue
            tx, ty = third.soft_body.center_body.position
            if abs(ty - cy) < 42.0 and min_pair_x <= tx <= max_pair_x:
                escape_sign = -1.0 if tx < mid_pair_x else 1.0
                escape_x = max(75.0, min(self.screen_w - 75.0, mid_pair_x + escape_sign * 82.0))
                third.one_way_timer = 0.45
                third.soft_body.set_one_way_pass(True)
                if third.can_jump():
                    third.grounded_time = 0.0
                    third.peak_fall_vy = 240.0
                    third.soft_body.set_position(tx, ty - 14.0, escape_sign * 210.0, -390.0)
                    third.fsm.change_state("jump_escape_sandwich", 0.58, allow_unique_remap=False)
                else:
                    third.soft_body.set_position(escape_x, ty, escape_sign * 140.0, 0.0)
                    third.fsm.change_state("crowd_squeeze_slip_out", 1.2, allow_unique_remap=False)

        self.set_direction(1 if dx >= 0 else -1, force=True)
        other.set_direction(-self.direction, force=True)

        self.record_social_bond(other, boost=5.5)
        if hasattr(other, "record_social_bond"):
            other.record_social_bond(self, boost=5.5)

        bonds = self.ai_memory.get("social_bonds", {}) if hasattr(self, "ai_memory") else {}
        bond_val = float(bonds.get(str(other.name), 20.0))
        is_bestie = bond_val >= 45.0

        roll = random.random()
        if is_bestie and roll < 0.28:
            self.social_partner = other
            other.social_partner = self
            self.social_cooldown = 7.0
            other.social_cooldown = 7.0
            dur = random.uniform(5.0, 7.5)
            bestie_mode = random.choice(["ai_bestie_sync_tail_heart", "ai_bestie_secret_whisper", "ai_bestie_tandem_prance", "mutual_groom_bestie_forehead"])
            self.fsm.change_state(bestie_mode, dur, allow_unique_remap=False)
            other.fsm.change_state(bestie_mode, dur, allow_unique_remap=False)
            self.spawn_particle("heart", 18 * self.direction, -32)
            other.spawn_particle("heart", 18 * other.direction, -32)
        elif roll < 0.42:
            self.social_partner = other
            other.social_partner = self
            self.social_cooldown = 7.5
            other.social_cooldown = 7.5
            dur = random.uniform(5.2, 8.0)
            mode = random.choice(["patty_cake", "social_bap_duel", "social_paw_high_five"])
            self.fsm.change_state(mode, dur, allow_unique_remap=False)
            other.fsm.change_state(mode, dur, allow_unique_remap=False)
            self.spawn_particle("sparkle", 24 * self.direction, -20)
            other.spawn_particle("sparkle", 24 * other.direction, -20)
        elif roll < 0.72:
            self.groom_partner = other
            other.groom_partner = self
            self.groom_cooldown = 7.5
            other.groom_cooldown = 7.5
            dur = random.uniform(6.0, 9.0)
            lick_style = random.choice([
                "mutual_grooming", "mutual_groom_head_top",
                "mutual_groom_cheek_nuzzle", "mutual_groom_sync_lick",
                "mutual_groom_ear_nibble", "mutual_groom_forehead_kiss",
                "mutual_groom_chin_under", "mutual_groom_back_neck",
                "mutual_groom_hug_neck", "mutual_groom_ear_gentle",
                "mutual_groom_crown_polish", "mutual_groom_bestie_forehead"
            ])
            self.fsm.change_state(lick_style, dur, allow_unique_remap=False)
            if lick_style == "mutual_groom_sync_lick":
                other.fsm.change_state("mutual_groom_sync_lick", dur, allow_unique_remap=False)
            else:
                other.fsm.change_state(random.choice(["groomed_bliss", "groomed_purr_lean", "mutual_grooming"]), dur, allow_unique_remap=False)
            self.spawn_particle("heart", 18 * self.direction, -28)
        elif roll < 0.88:
            self.social_partner = other
            other.social_partner = self
            self.social_cooldown = 8.0
            other.social_cooldown = 8.0
            dur = random.uniform(4.0, 6.0)
            close_mode = random.choice([
                "social_nose_boop", "social_headbutt_bonk", "social_cheek_rub_purr",
                "social_forehead_nuzzle_warm", "social_tail_intertwine",
                "social_mirror_tilt_sync", "social_sync_tail_wag"
            ])
            self.fsm.change_state(close_mode, dur, allow_unique_remap=False)
            other.fsm.change_state(close_mode, dur, allow_unique_remap=False)
            self.spawn_particle("heart", 18 * self.direction, -26)
        else:
            self.social_partner = other
            other.social_partner = self
            self.social_cooldown = 11.0
            other.social_cooldown = 11.0
            dur = random.uniform(8.0, 13.0)
            self.fsm.change_state("social_cuddle_nap", dur, allow_unique_remap=False)
            other.fsm.change_state("social_cuddle_nap", dur, allow_unique_remap=False)
            self.spawn_particle("heart", 16 * self.direction, -26)

    def perform_evasive_vault(self, other):
        cx, cy = self.soft_body.center_body.position
        ox, _ = other.soft_body.center_body.position
        jump_dir = 1 if (ox >= cx and self.direction >= 0) else (-1 if ox < cx else self.direction)
        self.set_direction(jump_dir, force=True)
        self.evade_cooldown = 1.5
        self.jump_cooldown = 0.85
        self.grounded_time = 0.0
        self.peak_fall_vy = 260.0
        self.one_way_timer = 0.35
        self.soft_body.set_one_way_pass(True)
        self.soft_body.set_position(cx + jump_dir * 10.0, cy - 14.0, jump_dir * 255.0, -445.0)
        vault_style = random.choice([
            "jump_evasive_vault", "jump_wave_two_paws", "jump_all_four_spread",
            "jump_starfish_soar", "jump_windmill_flail", "jump_bunny_hop_paws"
        ])
        self.fsm.change_state(vault_style, 0.58, allow_unique_remap=False)
        self.spawn_particle("dust", 0, 18)

    def start_multi_jump_hunt(self, target_item=None, target_pos=None):
        if target_item is not None and getattr(self, "pounce_target_item", None) is target_item:
            self.toy_jump_attempts = getattr(self, "toy_jump_attempts", 0) + 1
        else:
            self.toy_jump_attempts = 1
        self.pounce_target_item = target_item
        self.pounce_target_pos = target_pos

        if self.toy_jump_attempts > 3:
            self.toy_jump_attempts = 0
            self.pounce_chain_remaining = 0
            if target_item is not None and getattr(target_item, "alive", False):
                tx, ty = target_item.body.position
                self.start_climbing(tx, ty - 18.0)
                return True
            return False

        cx, cy = self.soft_body.center_body.position
        if target_item is not None and getattr(target_item, "alive", False):
            tx, ty = target_item.body.position
        elif target_pos is not None:
            tx, ty = target_pos
        else:
            return False
        dist = math.hypot(tx - cx, ty - cy)
        if self.toy_jump_attempts == 3:
            self.pounce_chain_remaining = 1
        elif dist > 340.0:
            self.pounce_chain_remaining = random.choices([2, 3], weights=[60, 40])[0]
        elif dist > 170.0:
            self.pounce_chain_remaining = random.choices([1, 2], weights=[55, 45])[0]
        else:
            self.pounce_chain_remaining = 1
        return self.continue_multi_jump_hunt()

    def continue_multi_jump_hunt(self):
        cx, cy = self.soft_body.center_body.position
        tx, ty = None, None
        ivx, ivy = 0.0, 0.0
        if self.pounce_target_item is not None:
            if getattr(self.pounce_target_item, "alive", False) and not self.pounce_target_item.is_dragging:
                tx, ty = self.pounce_target_item.body.position
                ivx, ivy = self.pounce_target_item.body.velocity
            else:
                self.pounce_chain_remaining = 0
                self.pounce_target_item = None
                return False
        elif self.pounce_target_pos is not None:
            tx, ty = self.pounce_target_pos
        else:
            self.pounce_chain_remaining = 0
            return False

        self.pounce_chain_remaining = max(0, self.pounce_chain_remaining - 1)
        pred_x = max(70.0, min(self.screen_w - 70.0, tx + ivx * 0.18))
        pred_y = max(75.0, min(self.screen_h - 50.0, ty + ivy * 0.12))
        dx = pred_x - cx
        dy = pred_y - cy

        if self.pounce_chain_remaining > 0 and dy >= -140.0:
            self.homing_pounce_active = False
            step_ratio = 0.55 if self.pounce_chain_remaining == 1 else 0.45
            hop_tx = cx + dx * step_ratio
            hop_ty = cy + min(0.0, dy * step_ratio) - random.uniform(35, 65)
            hop_style = self.pick_unique_state(JUMP_FAMILY)
            self.perform_pounce(hop_tx, hop_ty, style=hop_style)
            return True

        self.pounce_chain_remaining = 0
        is_third_try = getattr(self, "toy_jump_attempts", 1) >= 3
        self.homing_pounce_active = True if is_third_try else (random.random() < 0.90)

        if dy < -320.0:
            return self.perform_ultra_jump(pred_x, pred_y - 16.0)
        elif dy < -150.0:
            return self.perform_high_jump(pred_x, pred_y - 16.0)
        else:
            self.perform_pounce_catch(pred_x, pred_y - 12.0)
            return True

    def get_crowd_priority(self):
        st = self.fsm.state
        if self.is_dragging or self.current_container is not None or st in CONTAINER_STATES:
            return 4
        if st in EAT_FAMILY or st in DRINK_FAMILY or st in SOCIAL_PAIRED_STATES:
            return 4
        if st in SCRATCH_FAMILY or st in MONEY_FAMILY or st in LASER_SWAT_FAMILY or st in ("feather_high_swat", "feather_stalk_wiggle", "corner_fish_out", "sniff_inspect", "chin_rub"):
            return 3
        if st in STATIONARY_STATES:
            return 2
        return 1

    def resolve_free_target_x(self, desired_x, min_spacing=66.0):
        cx, cy = self.soft_body.center_body.position
        perch = self.get_supporting_perch()
        if perch is not None:
            min_x, max_x = perch[0] + 28.0, perch[1] - 28.0
        else:
            min_x, max_x = 110.0, self.screen_w - 110.0
        desired_x = max(min_x, min(max_x, float(desired_x)))

        occupied_x = []
        for o in getattr(self, "other_cats_ref", []):
            if o is self or not getattr(o, "alive_flag", True) or o.current_container is not None:
                continue
            ox, oy = o.soft_body.center_body.position
            if abs(oy - cy) < 52.0:
                occupied_x.append(ox)
                if o.target_x is not None and o.cat_id < self.cat_id:
                    occupied_x.append(float(o.target_x))

        if not occupied_x:
            return desired_x

        if all(abs(desired_x - ox) >= min_spacing for ox in occupied_x):
            return desired_x

        for step in range(1, 14):
            for sign in (1, -1):
                cand = desired_x + sign * step * (min_spacing * 0.85)
                if min_x <= cand <= max_x and all(abs(cand - ox) >= min_spacing * 0.82 for ox in occupied_x):
                    return cand
        return desired_x

    def pick_random_target(self):
        perch = self.get_supporting_perch()
        if perch is not None:
            x1, x2, _ = perch
            raw_x = random.uniform(x1 + 32.0, x2 - 32.0)
        else:
            raw_x = random.uniform(140.0, self.screen_w - 140.0)
        self.target_x = self.resolve_free_target_x(raw_x)

    def walk_away_from(self, hazard_x, min_dist=200.0):
        perch = self.get_supporting_perch()
        if perch is not None:
            x1, x2, _ = perch
            self.target_x = x2 - 34.0 if hazard_x < (x1 + x2) * 0.5 else x1 + 34.0
            self.fsm.change_state("perch_balance_walk", random.uniform(3.0, 5.0), allow_unique_remap=False)
            return
        candidates = [random.uniform(150.0, self.screen_w - 150.0) for _ in range(8)]
        far_cands = [c for c in candidates if abs(c - hazard_x) >= min_dist]
        self.target_x = random.choice(far_cands) if far_cands else (
            self.screen_w - 180.0 if hazard_x < self.screen_w * 0.5 else 180.0
        )
        self.fsm.change_state(self.pick_unique_state(WALK_FAMILY), random.uniform(4.0, 6.5), allow_unique_remap=False)

    def leave_container(self):
        if self.current_container is not None:
            ctype = self.current_container.item_type
            if ctype in self.item_cooldowns:
                self.item_cooldowns[ctype] = random.uniform(26.0, 40.0)
            if self.current_container.occupied_by == self:
                self.current_container.occupied_by = None
            if ctype == "cardboard_tube" and self.current_container.alive:
                cx, cy = self.soft_body.center_body.position
                self.current_container.set_position(cx + 36 * self.direction, cy - 10, self.direction * 190.0, -210.0)
            self.current_container = None
        self.container_cooldown = random.uniform(18.0, 28.0)
        self.boredom_accum = 0.0
        if self.fsm.state in CONTAINER_STATES:
            cx, cy = self.soft_body.center_body.position
            hop_vx = random.choice([-1, 1]) * random.uniform(140.0, 210.0)
            self.set_direction(1 if hop_vx >= 0 else -1, force=True)
            self.soft_body.set_position(cx, cy - 28, hop_vx, -320.0)
            self.fsm.change_state("pouncing", 0.60, allow_unique_remap=False)
            self.spawn_particle("dust", 0, 15)

    def release_carried_item(self):
        if self.carried_item is not None:
            item = self.carried_item
            self.carried_item = None
            if item.alive:
                cx, cy = self.soft_body.center_body.position
                item.carried_by = None
                item.set_position(cx + 28 * self.direction, cy + 5, 0, 0)

    def spawn_particle(self, p_type, off_x=None, off_y=-42.0):
        crowded_mode = len(getattr(self, "other_cats_ref", [])) >= 6
        max_p = 4 if crowded_mode else 10
        if len(self.particles) >= max_p:
            return
        self.particles.append({
            "type": p_type,
            "x": random.uniform(-22, 22) if off_x is None else off_x,
            "y": off_y,
            "vx": random.uniform(-20, 20),
            "vy": random.uniform(-48, -22),
            "life": 1.0
        })

    def feed(self, amount=35.0, mode="eat"):
        self.stats["hunger"] = min(100.0, self.stats["hunger"] + amount)
        self.stats["happiness"] = min(100.0, self.stats["happiness"] + 12.0)
        eat_st = self.pick_unique_state(EAT_FAMILY) if mode == "eat" else mode
        self.fsm.change_state(eat_st, 2.8, allow_unique_remap=False)
        self.spawn_particle("heart")

    def sleep_cmd(self):
        self.leave_container()
        self.release_carried_item()
        chosen_sleep = self.pick_unique_state(SLEEP_FAMILY)
        self.fsm.change_state(chosen_sleep, 20.0, allow_unique_remap=False)

    def can_jump(self):
        vy = self.soft_body.center_body.velocity.y
        return (self.is_on_surface() or abs(vy) < 35.0) and self.jump_cooldown <= 0 and self.current_container is None

    def jump_to_random_perch(self):
        if not self.perches or not self.can_jump():
            return False
        cx, cy = self.soft_body.center_body.position
        high_pref = self.has_trait("climber") or self.has_trait("acrobat")

        candidates = []
        for (x1, x2, py) in self.perches:
            tx = random.uniform(x1 + 38, x2 - 38)
            ty = py - 31.0
            dx = abs(tx - cx)
            dy = cy - ty
            if abs(dy) < 35 and dx < 140:
                continue
            if dx < 760 and dy > -180:
                weight = 3 if (high_pref and dy > 80) else 1
                for _ in range(weight):
                    candidates.append((tx, ty, dy))

        if not candidates:
            return False

        tx, ty, dy = random.choice(candidates)
        if dy > 420:
            return self.perform_ultra_jump(tx, ty)
        elif dy > 240:
            if random.random() < 0.30:
                self.start_climbing(tx, ty)
                return True
            return self.perform_high_jump(tx, ty)
        elif dy > 140 and random.random() < 0.28:
            self.start_climbing(tx, ty)
            return True
        else:
            j_style = self.pick_unique_state(JUMP_FAMILY)
            self.perform_pounce(tx, ty, style=j_style)
            return True

    def perform_pounce(self, target_x, target_y, style="pouncing"):
        self.leave_container()
        cx, cy = self.soft_body.center_body.position
        dx = target_x - cx
        dy = target_y - cy
        self.set_direction(1 if dx >= 0 else -1, force=True)

        flight_t = max(0.46, min(0.88, math.hypot(dx, dy) / 550.0))
        vx = max(-720.0, min(720.0, dx / flight_t))
        vy = max(-1440.0, min(-420.0, (dy - 0.5 * 980.0 * (flight_t ** 2)) / flight_t))

        self.standing_on_cat = None
        self.grounded_time = 0.0
        self.peak_fall_vy = 250.0
        self.soft_body.set_one_way_pass(True)
        self.soft_body.set_position(cx, cy - 12, vx, vy)
        self.fsm.change_state(style, flight_t + 0.20, allow_unique_remap=False)
        self.jump_cooldown = 0.95
        self.spawn_particle("dust", 0, 20)

    def perform_high_jump(self, target_x=None, target_y=None):
        self.leave_container()
        cx, cy = self.soft_body.center_body.position
        if target_x is None or target_y is None:
            target_x = cx + self.direction * random.uniform(90, 220)
            target_y = max(120.0, cy - random.uniform(260, 420))
        dx = target_x - cx
        dy = min(-200.0, target_y - cy)
        self.set_direction(1 if dx >= 0 else -1, force=True)
        flight_t = max(0.56, min(0.95, math.hypot(dx, dy) / 560.0))
        vx = max(-740.0, min(740.0, dx / flight_t))
        vy = max(-1480.0, min(-640.0, (dy - 0.5 * 980.0 * (flight_t ** 2)) / flight_t))
        self.standing_on_cat = None
        self.grounded_time = 0.0
        self.peak_fall_vy = 360.0
        self.soft_body.set_one_way_pass(True)
        self.soft_body.set_position(cx, cy - 14, vx, vy)
        j_state = self.pick_unique_state([
            "high_jump", "jump_rocket_launch", "jump_superman_fly",
            "jump_tuck_cannonball", "jump_split_kick", "jump_tail_helicopter",
            "jump_cheerleader_pom", "jump_crescent_arch", "jump_flutter_kick",
            "jump_wave_two_paws", "jump_all_four_spread", "jump_starfish_soar",
            "jump_windmill_flail", "jump_running_air_kick"
        ])
        self.fsm.change_state(j_state, flight_t + 0.24, allow_unique_remap=False)
        self.jump_cooldown = 1.15
        self.spawn_particle("dust", -12, 20)
        self.spawn_particle("dust", 12, 20)
        return True

    def perform_ultra_jump(self, target_x=None, target_y=None):
        self.leave_container()
        cx, cy = self.soft_body.center_body.position
        if target_x is None or target_y is None:
            if self.perches:
                top_p = min(self.perches, key=lambda p: p[2])
                target_x = random.uniform(top_p[0] + 35, top_p[1] - 35)
                target_y = top_p[2] - 31.0
            else:
                target_x = cx + self.direction * random.uniform(110, 260)
                target_y = max(90.0, cy - random.uniform(440, 660))
        dx = target_x - cx
        dy = min(-320.0, target_y - cy)
        self.set_direction(1 if dx >= 0 else -1, force=True)
        flight_t = max(0.65, min(1.08, math.hypot(dx, dy) / 580.0))
        vx = max(-780.0, min(780.0, dx / flight_t))
        vy = max(-1720.0, min(-820.0, (dy - 0.5 * 980.0 * (flight_t ** 2)) / flight_t))
        self.standing_on_cat = None
        self.grounded_time = 0.0
        self.peak_fall_vy = 480.0
        self.soft_body.set_one_way_pass(True)
        self.soft_body.set_position(cx, cy - 16, vx, vy)
        j_state = self.pick_unique_state([
            "ultra_jump", "jump_rocket_launch", "jump_superman_fly",
            "jump_starfish_soar", "jump_windmill_flail", "jump_tail_helicopter",
            "jump_split_kick", "jump_cheerleader_pom", "jump_wave_two_paws"
        ])
        self.fsm.change_state(j_state, flight_t + 0.28, allow_unique_remap=False)
        self.jump_cooldown = 1.35
        self.spawn_particle("star", 0, -10)
        self.spawn_particle("dust", -18, 22)
        self.spawn_particle("dust", 18, 22)
        return True

    def cancel_actions(self):
        self.target_x = None
        self.target_y = None
        self.pounce_chain_remaining = 0
        self.homing_pounce_active = False
        self.release_carried_item()
        self.release_grabbed_icon_safe()
        if self.claimed_item is not None:
            if self.claimed_item.claimed_by == self:
                self.claimed_item.claimed_by = None
            self.claimed_item = None
        if self.fsm.state in WALK_FAMILY or self.fsm.state in RUN_FAMILY or self.fsm.state in ("laser_swat", "laser_rapid_drum", "pounce_prep", "carrying", "seeking_icon", "carrying_icon", "seeking_social"):
            self.fsm.change_state(self.pick_unique_state(SIT_FAMILY), 5.0, allow_unique_remap=False)

    def ai_sense_step(self, dt, mouse_pos, mouse_speed, items, other_cats, routine_mgr, laser_active):
        try:
            self.other_cats_ref = other_cats or []
            self.last_mouse_pos = mouse_pos
            self.anim_time += dt
            self.state_blend = min(1.0, self.state_blend + dt * 4.5)
            for attr in ("jump_cooldown", "dir_flip_cooldown", "groom_cooldown", "social_cooldown", "stack_cooldown", "container_cooldown", "icon_nudge_cooldown", "one_way_timer", "evade_cooldown", "expr_cooldown"):
                val = getattr(self, attr, 0.0)
                if val > 0.0:
                    setattr(self, attr, max(0.0, val - dt))

            for k in list(self.item_cooldowns.keys()):
                if self.item_cooldowns[k] > 0.0:
                    self.item_cooldowns[k] = max(0.0, self.item_cooldowns[k] - dt)
                elif k in self.item_interest_accum and self.item_interest_accum[k] > 0.0:
                    self.item_interest_accum[k] = max(0.0, self.item_interest_accum[k] - dt * 0.35)

            cx, cy = self.soft_body.center_body.position
            mdx = mouse_pos[0] - cx
            mdy = mouse_pos[1] - cy
            dist_mouse_sq = mdx * mdx + mdy * mdy
            dist_mouse = math.sqrt(dist_mouse_sq) if dist_mouse_sq < 62500.0 else 999.0
            self.mouse_near_factor = max(0.0, min(1.0, (240.0 - dist_mouse) / 180.0)) if not self.is_dragging else 0.0

            if dist_mouse < 105.0 and not self.is_dragging and mouse_speed > 950.0 and self.evade_cooldown <= 0.0 and getattr(self, "lab_locked_state", None) is None:
                if (self.has_trait("acrobat") or self.has_trait("hyperactive") or self.has_trait("playful")) and self.fsm.state in SIT_FAMILY:
                    self.evade_cooldown = 6.0
                    self.set_direction(1 if mdx >= 0 else -1, force=True)
                    self.fsm.change_state("ai_matrix_bullet_dodge", 1.8, allow_unique_remap=False)
                elif self.has_trait("curious") and self.fsm.state in SIT_FAMILY:
                    self.evade_cooldown = 6.0
                    self.fsm.change_state("ai_quantum_calculation_gaze", 2.5, allow_unique_remap=False)

            if dist_mouse < 72.0 and not self.is_dragging and 10.0 < mouse_speed <= 900.0:
                self.pet_accum += dt * 3.0
            else:
                self.pet_accum = max(0.0, self.pet_accum - dt * 1.4)

            self.is_petted = self.pet_accum > 0.5
            if self.is_petted:
                self.stats["happiness"] = min(100.0, self.stats["happiness"] + dt * 5.5)
                self.gain_ai_xp(dt * 2.5)
                if self.pet_accum > 2.2 and self.fsm.state not in ("rolling", "play_roll_cozy", "elevator_butt", "drag", "in_glass", "in_box", "climbing", "rummage_trash"):
                    self.fsm.change_state(self.pick_unique_state(["rolling", "play_roll_cozy", "elevator_butt", "chin_rub"]), 5.0, allow_unique_remap=False)
                if random.random() < 0.07:
                    self.spawn_particle("heart")

            hunger_decay = 0.34 if self.has_trait("foodie") else 0.24
            self.stats["hunger"] = max(0.0, self.stats["hunger"] - dt * hunger_decay)

            if self.fsm.state in SLEEP_FAMILY or self.fsm.state in BED_FAMILY or self.fsm.state in SUN_FAMILY or self.fsm.state in ("social_cuddle_nap", "box_sleep_cozy", "roomba_sleepy_loaf"):
                self.stats["energy"] = min(100.0, self.stats["energy"] + dt * 2.8)
            elif self.fsm.state in LOAF_FAMILY:
                self.stats["energy"] = min(100.0, self.stats["energy"] + dt * 0.45)
            else:
                e_decay = 0.32 if (self.fsm.state in RUN_FAMILY or self.fsm.state in AIR_STATES) else (0.24 if self.has_trait("hyperactive") else 0.19)
                self.stats["energy"] = max(0.0, self.stats["energy"] - dt * e_decay)

            if self.stats["hunger"] < 48.0:
                mood = "hangry"
            elif self.stats["energy"] < 28.0:
                mood = "drowsy"
            elif self.stats["happiness"] > 90.0 and self.stats["energy"] > 65.0:
                mood = "ecstatic"
            elif self.has_trait("zen_master") or self.has_trait("introvert"):
                mood = "serene"
            elif self.has_trait("curious") or self.has_trait("shadow_stalker"):
                mood = "curious"
            else:
                mood = "playful"
            if hasattr(self, "ai_memory") and isinstance(self.ai_memory, dict):
                self.ai_memory["mood_state"] = mood

            if self.stats["hunger"] < 50.0 and random.random() < 0.03:
                self.spawn_particle("hungry_fish", 0, -45)
            if self.stats["energy"] < 30.0 and random.random() < 0.03:
                self.spawn_particle("zzz", 0, -42)

            hygiene = self.stats.get("hygiene", 95.0)
            if self.fsm.state in GROOM_FAMILY or self.fsm.state in MUTUAL_GROOM_STATES:
                hygiene = min(100.0, hygiene + dt * 8.5)
                if random.random() < 0.04:
                    self.spawn_particle("sparkle", 16 * self.direction, -22)
            else:
                dirt_rate = 0.25 if self.fsm.state == "rummage_trash" else (0.14 if self.fsm.state in ("eat", "rolling", "zoomies") else 0.05)
                hygiene = max(0.0, hygiene - dt * dirt_rate)
            self.stats["hygiene"] = hygiene

            if self.is_petted:
                self.expression = "heart_pupils" if self.pet_accum > 1.8 else ("star_struck_blush" if self.pet_accum > 1.0 else "love_eyes")
            else:
                self.expression = self.locked_expression

            self.update_kinematics(dt)
        except Exception:
            pass

    def physics_act_step(self, dt, mouse_pos, items, other_cats, routine_mgr, laser_active):
        dt = min(0.033, max(0.004, float(dt)))
        self.other_cats_ref = other_cats or []

        if self.current_container is not None and not getattr(self.current_container, "alive", False):
            self.current_container = None
        if self.carried_item is not None and not getattr(self.carried_item, "alive", False):
            self.carried_item = None
        if self.claimed_item is not None and not getattr(self.claimed_item, "alive", False):
            self.claimed_item = None
        if self.pounce_target_item is not None and not getattr(self.pounce_target_item, "alive", False):
            self.pounce_target_item = None
        if self.corner_toy_ref is not None and not getattr(self.corner_toy_ref, "alive", False):
            self.corner_toy_ref = None
        if self.social_partner is not None and not getattr(self.social_partner, "alive_flag", False):
            self.social_partner = None
        if self.groom_partner is not None and not getattr(self.groom_partner, "alive_flag", False):
            self.groom_partner = None

        vy_now = self.soft_body.center_body.velocity.y
        cx, cy = self.soft_body.center_body.position

        if self.fsm.state in CLIMB_FAMILY and not self.is_dragging:
            self.soft_body.set_one_way_pass(True)
            tx = self.climb_target_x if self.climb_target_x is not None else cx
            ty = self.climb_target_y if self.climb_target_y is not None else cy - 160
            dx = tx - cx
            dy = ty - cy
            dist = math.hypot(dx, dy)
            if dist < 26 or cy < 80:
                self.soft_body.set_one_way_pass(False)
                self.stack_cooldown = 1.6
                self.soft_body.set_position(tx, ty, 0.0, 0.0)
                self.snap_to_surface(brake_horizontal=True)
                self.fsm.change_state(self.pick_unique_state(["perch_eagle_watch", "perch_tail_dangle", "perch_paw_grip", "perch_loaf_cloud"]), random.uniform(7.5, 12.5), allow_unique_remap=False)
            else:
                safe_dist = max(1.0, dist)
                climb_speed = 215.0 if self.fsm.state in ("climb_spider_scramble", "climb_rocket_boost", "climb_parkour_wall_zig") else 190.0
                wiggle_x = math.sin(self.anim_time * (24.0 if self.fsm.state in ("climb_spider_scramble", "climb_parkour_wall_zig") else 15.0)) * 16.0
                vx = (dx / safe_dist) * climb_speed + wiggle_x
                vy = (dy / safe_dist) * climb_speed
                self.set_direction(1 if dx >= 0 else -1)
                self.soft_body.set_position(cx + vx * dt, cy + vy * dt, vx, vy)
                self.soft_body.maintain_shape(dt, stationary=False)
            self.last_x = cx
            self.prev_vy = vy_now
            return

        if self.homing_pounce_active and self.fsm.state in ("pounce_catch", "high_jump", "ultra_jump", "pouncing", "feather_leap_grab", "jump_meteor_pounce") and not self.is_dragging:
            htx, hty = None, None
            if self.pounce_target_item is not None and getattr(self.pounce_target_item, "alive", False):
                htx, hty = self.pounce_target_item.body.position
            elif self.pounce_target_pos is not None:
                htx, hty = self.pounce_target_pos
            if htx is not None and hty is not None:
                hdx = htx - cx
                hdy = hty - cy
                hdist = math.hypot(hdx, hdy)
                if 18.0 < hdist < 320.0:
                    cur_vx, cur_vy = self.soft_body.center_body.velocity
                    desired_vx = max(-680.0, min(680.0, hdx * 4.2))
                    steer_vy = cur_vy + max(-45.0, min(45.0, hdy * 0.8))
                    self.soft_body.center_body.velocity = (lerp(cur_vx, desired_vx, 0.32), steer_vy)

        if self.fsm.state == "wall_slide" and not self.is_dragging:
            vx_cur, vy_cur = self.soft_body.center_body.velocity
            self.soft_body.center_body.velocity = (vx_cur * 0.5, min(vy_cur, 135.0))
        elif self.fsm.state in ("fall_parachute", "fall_dandelion_seed", "fall_cloud_cushion_drift", "jump_starfish_soar", "jump_flying_squirrel_glide") and not self.is_dragging:
            vx_cur, vy_cur = self.soft_body.center_body.velocity
            sway_vx = math.sin(self.anim_time * 8.0) * 65.0
            self.soft_body.center_body.velocity = (lerp(vx_cur, sway_vx, 0.15), min(vy_cur, 310.0))
        elif self.fsm.state in ("fall_skydiver", "fall_paper_plane_glide") and not self.is_dragging:
            vx_cur, vy_cur = self.soft_body.center_body.velocity
            glide_vx = math.cos(self.anim_time * 6.5) * 110.0
            self.soft_body.center_body.velocity = (lerp(vx_cur, glide_vx, 0.12), min(vy_cur, 380.0))

        pass_through = (vy_now < -35.0) or (self.one_way_timer > 0.0)
        self.soft_body.set_one_way_pass(pass_through)

        is_stat = (self.fsm.state in STATIONARY_STATES) and not self.is_dragging
        on_perch_now = self.is_on_perch()
        self.soft_body.maintain_shape(dt, stationary=is_stat, on_perch=on_perch_now)
        if is_stat and abs(vy_now) < 38.0:
            self.snap_to_surface(brake_horizontal=True)

        if self.is_dragging:
            self.leave_container()
            self.release_carried_item()
            self.release_grabbed_icon_safe()

        if self.fsm.state in RUN_FAMILY or self.fsm.state in (
            "pouncing", "pounce_catch", "super_jump", "high_jump", "ultra_jump",
            "wall_parkour", "backflip", "double_flip", "laser_pounce_spin", "laser_spin_pounce",
            "land_roll", "land_ninja_slide", "social_leapfrog", "jump_evasive_vault",
            "feather_leap_grab", "jump_starfish_soar", "jump_windmill_flail",
            "jump_meteor_pounce", "jump_flying_squirrel_glide", "jump_twisting_corkscrew"
        ):
            if len(self.afterimages) < 5 and random.random() < 0.45:
                self.afterimages.append({"x": cx, "y": cy, "dir": self.direction, "life": 0.18})
            if self.fsm.state in ("run_turbo_drift", "run_drift_corner_spark", "run_meteor_streak") and random.random() < 0.32:
                self.spawn_particle("dust", -22 * self.direction, 20)
        for img in self.afterimages[:]:
            img["life"] -= dt
            if img["life"] <= 0:
                self.afterimages.remove(img)

        prev_state = self.fsm.state
        self.fsm.update(dt, routine_mgr)

        if prev_state == "super_jump_prep" and self.fsm.state != "super_jump_prep" and not self.is_dragging:
            self.perform_super_jump()
        elif prev_state == "high_jump_prep" and self.fsm.state != "high_jump_prep" and not self.is_dragging:
            self.perform_high_jump()
        elif prev_state == "ultra_jump_prep" and self.fsm.state != "ultra_jump_prep" and not self.is_dragging:
            self.perform_ultra_jump()
        elif prev_state == "pounce_prep" and self.fsm.state != "pounce_prep" and not self.is_dragging:
            if laser_active:
                tx, ty = mouse_pos[0] + self.laser_offset, mouse_pos[1]
                self.start_multi_jump_hunt(target_pos=(tx, ty))
            elif not self.jump_to_random_perch():
                tx = cx + self.direction * random.uniform(140, 240)
                ty = cy - random.uniform(80, 160)
                self.perform_pounce(tx, ty, style=self.pick_unique_state(JUMP_FAMILY))
        elif prev_state == "poke_tag" and self.fsm.state != "poke_tag" and not self.is_dragging:
            if not self.jump_to_random_perch():
                self.start_climbing(cx - self.direction * 140, max(120.0, cy - 280.0))

        self.listening_music = False
        self.handle_cat_interactions(other_cats, cx, cy, dt, laser_active)

        if self.carried_item is not None:
            if not self.carried_item.alive or self.carried_item.is_dragging:
                self.carried_item = None
            else:
                jaw_x = cx + self.head_off_x + 14 * self.direction
                jaw_y = cy + self.head_off_y + self.bob_y + 12
                self.carried_item.set_position(jaw_x, jaw_y, 0, 0)

        if self.grabbed_icon is not None:
            self.heist_hold_timer = getattr(self, "heist_hold_timer", 0.0) + dt
            if self.fsm.state != "carrying_icon" or self.heist_hold_timer > 3.8 or laser_active or self.is_dragging:
                self.release_grabbed_icon_safe()
            elif self.icon_mgr:
                jaw_x = cx + self.head_off_x + 12 * self.direction
                jaw_y = cy + self.head_off_y + self.bob_y + 8
                self.icon_mgr.move_grabbed_icon(self.cat_id, jaw_x, jaw_y)
        elif self.icon_mgr and hasattr(self.icon_mgr, "grabbed_icons") and self.cat_id in self.icon_mgr.grabbed_icons:
            self.release_grabbed_icon_safe()

        if laser_active and not self.is_dragging:
            self.leave_container()
            self.release_carried_item()
            self.release_grabbed_icon_safe()
            self.handle_laser_behavior(mouse_pos, cx, cy, dt)
        else:
            if self.fsm.state in LASER_SWAT_FAMILY:
                self.fsm.change_state(self.pick_unique_state(SIT_FAMILY), 5.0, allow_unique_remap=False)
            self.handle_items(items, cx, cy, dt, other_cats)

        if self.fsm.state == "corner_fish_out" and not self.is_dragging:
            if self.corner_toy_ref is not None and self.corner_toy_ref.alive:
                tx, ty = self.corner_toy_ref.body.position
                center_dir = 1.0 if tx < self.screen_w * 0.5 else -1.0
                self.set_direction(-1 if center_dir > 0 else 1, force=True)
                if self.fsm.timer < 0.55:
                    self.corner_toy_ref.set_position(tx + center_dir * 48.0, ty - 16.0, center_dir * random.uniform(280.0, 380.0), -240.0)
                    self.spawn_particle("sparkle", 28 * self.direction, -8)
                    self.corner_toy_ref = None
                    self.fsm.change_state("victory_wiggle", 2.0, allow_unique_remap=False)

        if self.fsm.state == "tube_stuck_walk" and not self.is_dragging:
            back_vx = -self.direction * 110.0
            self.soft_body.center_body.velocity = (back_vx, self.soft_body.center_body.velocity.y)
            if self.current_container is not None and self.current_container.alive:
                self.current_container.set_position(cx + self.head_off_x, cy + self.head_off_y, 0, 0)
            if cx < 90 or cx > self.screen_w - 90:
                self.direction *= -1

        if self.icon_mgr is not None and self.icon_mgr.enabled and self.icon_nudge_cooldown <= 0 and not self.is_dragging:
            nudge_chance = 0.042 if self.has_trait("mischievous") else (0.026 if (self.has_trait("playful") or self.has_trait("curious")) else 0.016)
            if (self.fsm.state in WALK_FAMILY or self.fsm.state in RUN_FAMILY or self.fsm.state in ("idle", "sitting")) and random.random() < nudge_chance:
                if self.icon_mgr.nudge_icon_near(cx, cy, self.direction * random.randint(36, 78), random.randint(-32, 32)):
                    self.icon_nudge_cooldown = 4.5 if self.has_trait("mischievous") else 6.5
                    self.fsm.change_state(random.choice(["icon_tap_play", "nudge_icon"]), 1.8, allow_unique_remap=False)
                    self.spawn_particle("sparkle", 24 * self.direction, -10)

        if self.fsm.state in ("drift_skid", "land_ninja_slide", "land_graceful_slide") and not self.is_dragging:
            slide_spd = self.direction * (160.0 if self.fsm.state in ("land_ninja_slide", "land_graceful_slide") else 110.0) * max(0.0, min(1.2, self.fsm.timer))
            if not self.is_on_perch():
                self.soft_body.center_body.velocity = (slide_spd, self.soft_body.center_body.velocity.y)
            if random.random() < 0.28:
                self.spawn_particle("dust", -22 * self.direction, 20)
        elif self.fsm.state == "land_roll" and not self.is_dragging:
            if not self.is_on_perch():
                self.soft_body.center_body.velocity = (self.direction * 185.0, self.soft_body.center_body.velocity.y)
        elif self.fsm.state in ("sploot_floor_swim", "sploot_carpet_scoot") and not self.is_dragging:
            if not self.is_on_perch():
                self.soft_body.center_body.velocity = (self.direction * 45.0 * abs(math.sin(self.anim_time * 8.0)), self.soft_body.center_body.velocity.y)
        elif self.fsm.state in ("dance_shuffle_step", "dance_salsa_shimmy") and not self.is_dragging:
            if not self.is_on_perch():
                shuf_vx = math.sin(self.anim_time * 12.0) * 75.0
                self.soft_body.center_body.velocity = (shuf_vx, self.soft_body.center_body.velocity.y)

        if self.fsm.state in ("tail_chase", "beg_spin", "beg_spin_head_tilt", "sombrero_spin", "land_spin_pose", "roomba_dj_spin", "dance_ballet_twirl", "drink_boba_joy_spin", "drink_boba_slurp_spin_happy") and not self.is_dragging:
            spin_rate = 9.0 if self.fsm.state in ("sombrero_spin", "land_spin_pose", "roomba_dj_spin", "dance_ballet_twirl") else 5.5
            self.direction = 1 if int(self.anim_time * spin_rate) % 2 == 0 else -1

        if self.fsm.state in ("dancing", "sync_dance", "booty_dance", "dance_tail_conductor") and not self.is_dragging:
            phase = time.perf_counter() * 4.5 if self.fsm.state == "sync_dance" else self.anim_time * 4.5
            self.direction = 1 if math.sin(phase) >= 0 else -1

        move_states = set(WALK_FAMILY) | set(RUN_FAMILY) | {
            "carrying", "carrying_trash", "seeking_icon", "carrying_icon",
            "seeking_social", "happy_hop", "crab_walk", "zombie_stretch", "play_victory_prance"
        }
        if self.fsm.state in move_states and not self.is_dragging:
            if (cx < 95 or cx > self.screen_w - 95) and (self.fsm.state in RUN_FAMILY or self.fsm.state == "happy_hop") and self.can_jump() and random.random() < 0.30:
                self.perform_wall_parkour()
                self.last_x = cx
                self.prev_vy = vy_now
                return

            perch = self.get_supporting_perch()
            if perch is not None and self.target_x is not None and self.fsm.state not in ("seeking_icon", "carrying_icon", "carrying_trash"):
                px1, px2, _ = perch
                if px1 - 40 <= self.target_x <= px2 + 40:
                    self.target_x = max(px1 + 26.0, min(px2 - 26.0, self.target_x))

            if self.fsm.state == "seeking_social":
                p = self.social_partner
                if p is not None and getattr(p, "alive_flag", True) and p.current_container is None:
                    ox, _ = p.soft_body.center_body.position
                    self.target_x = ox + (-44.0 if cx < ox else 44.0)
                else:
                    self.social_partner = None
                    self.target_x = None

            if self.target_x is None:
                if self.fsm.state == "carrying":
                    self.pick_escape_target(other_cats)
                elif self.fsm.state == "carrying_trash":
                    bins = [it for it in items if it.alive and it.item_type == "recycle_bin"]
                    if bins:
                        self.target_x = bins[0].body.position.x
                    else:
                        self.release_carried_item()
                        self.fsm.change_state(self.pick_unique_state(SIT_FAMILY), 4.0, allow_unique_remap=False)
                else:
                    self.pick_random_target()

            if abs(cx - self.last_x) < 1.0 and self.fsm.state != "walk_curious_stop_go":
                self.stuck_timer += dt
                if self.stuck_timer > 0.60:
                    self.stuck_timer = 0.0
                    if self.fsm.state in ("carrying", "carrying_trash") and self.carried_item is not None:
                        item = self.carried_item
                        self.release_carried_item()
                        self.target_x = None
                        if item.item_type in ("fish", "meat", "cheese", "sushi"):
                            self.claimed_item = item
                            item.claimed_by = self
                            self.fsm.change_state(self.pick_unique_state(EAT_FAMILY), 2.5, allow_unique_remap=False)
                        else:
                            self.fsm.change_state(self.pick_unique_state(SIT_FAMILY), 5.0, allow_unique_remap=False)
                    elif self.fsm.state == "carrying_icon":
                        self.finish_icon_heist()
                    elif self.fsm.state == "seeking_social":
                        self.trigger_social_arrival()
                    elif cy < self.screen_h - 220:
                        self.start_jump_down(target_x=self.target_x)
                    else:
                        if self.can_jump() and random.random() < 0.55:
                            self.soft_body.set_position(cx, cy - 10, -self.direction * 170, -340)
                        self.pick_random_target()
            else:
                self.stuck_timer = 0.0

            if self.target_x is not None:
                dx = self.target_x - cx
                if abs(dx) < 36:
                    if self.fsm.state in RUN_FAMILY:
                        if random.random() < 0.38:
                            self.fsm.change_state("drift_skid", 0.55, allow_unique_remap=False)
                        else:
                            self.pick_random_target()
                    elif self.fsm.state in ("stalk_crawl", "walk_stealth_wiggle"):
                        self.target_x = None
                        self.fsm.change_state("pounce_prep", 0.45, allow_unique_remap=False)
                    elif self.fsm.state == "seeking_icon":
                        self.begin_carrying_icon()
                    elif self.fsm.state == "carrying_icon":
                        self.finish_icon_heist()
                    elif self.fsm.state == "seeking_social":
                        self.trigger_social_arrival()
                    elif self.fsm.state == "carrying_trash":
                        if self.carried_item is not None:
                            self.carried_item.remove()
                            self.carried_item = None
                        self.target_x = None
                        self.stats["hygiene"] = min(100.0, self.stats.get("hygiene", 90.0) + 12.0)
                        self.stats["happiness"] = min(100.0, self.stats["happiness"] + 15.0)
                        self.spawn_particle("sparkle", 0, -36)
                        self.fsm.change_state("proud_sit", 4.5, allow_unique_remap=False)
                    elif self.fsm.state == "carrying":
                        item = self.carried_item
                        self.release_carried_item()
                        self.target_x = None
                        if item is not None and item.item_type in ("fish", "meat", "cheese", "sushi"):
                            self.claimed_item = item
                            item.claimed_by = self
                            self.fsm.change_state(self.pick_unique_state(EAT_FAMILY), 2.5, allow_unique_remap=False)
                        else:
                            self.fsm.change_state(self.pick_unique_state(SIT_FAMILY), 7.0, allow_unique_remap=False)
                    else:
                        self.target_x = None
                        self.snap_to_surface(brake_horizontal=True)
                        self.fsm.change_state(self.pick_unique_state(SIT_FAMILY + LOAF_FAMILY[:6]), random.uniform(5.0, 8.5), allow_unique_remap=False)
                else:
                    if abs(dx) > 28:
                        self.set_direction(1 if dx > 0 else -1)
                    if self.fsm.state in ("run_cheetah_sprint", "run_turbo_drift", "run_lightning_dash", "run_meteor_streak", "run_sonic_wheel"):
                        speed = 415.0
                    elif self.fsm.state in ("zoomies", "run_ninja_naruto", "run_tail_propeller_boost"):
                        speed = 380.0
                    elif self.fsm.state in ("run_bunny_gallop", "run_spring_bound_fast", "run_joyful_zoom_hop", "run_bouncy_gazelle"):
                        speed = 330.0
                    elif laser_active:
                        speed = 235.0
                    elif self.fsm.state in ("carrying", "carrying_trash", "carrying_icon", "walk_excited_scurry"):
                        speed = 185.0
                    elif self.fsm.state in ("happy_hop", "walk_bouncy_trot", "seeking_social", "play_victory_prance", "walk_prance_fancy", "walk_happy_skip", "walk_retro_strut", "walk_march_soldier", "walk_tail_high_radar", "walk_proud_tail_high", "walk_dressage_pony"):
                        speed = 155.0
                    elif self.fsm.state in ("crab_walk", "walk_proud_strut", "walk_sideways_hop", "walk_catwalk_model", "walk_sassy_hip_sway", "walk_tail_swish_sassy"):
                        speed = 128.0
                    elif self.fsm.state == "walk_curious_stop_go":
                        speed = 140.0 if math.sin(self.anim_time * 3.8) > -0.25 else 0.0
                    elif self.fsm.state in ("walk_lazy_drag", "walk_sleepy_slow_wobble", "walk_chonk_waddle", "walk_aristocrat_pace"):
                        speed = 65.0 if self.fsm.state in ("walk_lazy_drag", "walk_sleepy_slow_wobble") else 88.0
                    elif self.fsm.state in ("stalk_crawl", "walking_sneaky", "walk_tiptoe", "walk_tiptoe_shadow", "walk_velvet_glider", "walk_sniff_trail", "walk_sniff_zigzag", "walk_hungry_food_search", "walk_low_panther", "perch_balance_walk", "zombie_stretch", "walk_stealth_wiggle"):
                        speed = 82.0
                    else:
                        speed = 125.0
                    vy = self.soft_body.center_body.velocity.y
                    if self.fsm.state in ("run_bunny_gallop", "run_spring_bound_fast", "run_joyful_zoom_hop", "run_bouncy_gazelle") and abs(vy) < 25 and random.random() < 0.25:
                        vy = -265.0
                    elif self.fsm.state in ("happy_hop", "walk_bouncy_trot", "crab_walk", "play_victory_prance", "walk_prance_fancy", "walk_happy_skip", "walk_sideways_hop") and abs(vy) < 25 and random.random() < 0.14:
                        vy = -235.0
                    self.soft_body.center_body.velocity = (self.direction * speed, vy)

        self.enforce_screen_bounds()
        self.last_x = cx
        self.prev_vy = vy_now

        if self.fsm.state in SLEEP_FAMILY or self.fsm.state in BED_FAMILY or self.fsm.state in SUN_FAMILY or self.fsm.state in ("social_cuddle_nap", "box_sleep_cozy"):
            if random.random() < 0.025:
                self.spawn_particle("zzz" if self.fsm.state not in SUN_FAMILY else "sparkle")
        elif self.fsm.state in ("kneading", "air_biscuit", "loaf_purr_toast", "loaf_purr_vibrate", "sit_knead_floor", "sit_happy_bongo", "bed_knead_snuggle", "special_invisible_piano_play") and random.random() < 0.06:
            self.spawn_particle("music")
        elif self.fsm.state in BEG_FAMILY and random.random() < 0.04:
            self.spawn_particle("hungry_fish", 0, -48)

        for p in self.particles[:]:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["life"] -= dt * 0.85
            if p["life"] <= 0:
                self.particles.remove(p)

    def handle_laser_behavior(self, mouse_pos, cx, cy, dt):
        lx, ly = mouse_pos
        same_plane_cats = [
            o for o in getattr(self, "other_cats_ref", [])
            if getattr(o, "alive_flag", True) and o.current_container is None
            and abs(o.soft_body.center_body.position.y - cy) < 65.0
        ]
        if len(same_plane_cats) > 1:
            same_plane_cats.sort(key=lambda c: (c.soft_body.center_body.position.x, c.cat_id))
            my_rank = next((i for i, c in enumerate(same_plane_cats) if c is self), 0)
            center_idx = (len(same_plane_cats) - 1) * 0.5
            slot_offset = (my_rank - center_idx) * 58.0
            dist_rank = abs(my_rank - center_idx)
        else:
            slot_offset = 0.0
            dist_rank = 0.0

        target_lx = max(85.0, min(self.screen_w - 85.0, lx + slot_offset))
        dx = target_lx - cx
        dy = ly - cy

        if abs(lx - cx) > 24.0:
            self.set_direction(1 if (lx - cx) > 0 else -1)

        if dist_rank <= 1.1 and dy < -95.0 and abs(lx - cx) < 340.0 and self.can_jump() and random.random() < 0.25:
            self.start_multi_jump_hunt(target_pos=(target_lx, ly))
            return

        if dist_rank <= 1.1 and 55.0 <= abs(dx) <= 210.0 and abs(dy) < 70.0 and self.can_jump() and random.random() < 0.12:
            if random.random() < 0.35:
                self.leave_container()
                self.grounded_time = 0.0
                self.peak_fall_vy = 260.0
                self.soft_body.set_one_way_pass(True)
                self.soft_body.set_position(cx, cy - 12, self.direction * 240.0, -450.0)
                self.fsm.change_state(random.choice(["laser_pounce_spin", "laser_spin_pounce"]), 0.65, allow_unique_remap=False)
                self.jump_cooldown = 1.1
            else:
                self.start_multi_jump_hunt(target_pos=(target_lx, ly))
            return

        if abs(dx) < 38.0:
            self.target_x = None
            vx, vy = self.soft_body.center_body.velocity
            self.soft_body.center_body.velocity = (vx * 0.25, vy)
            if self.fsm.state not in AIR_STATES and self.fsm.state != "pounce_prep":
                if dist_rank <= 0.6:
                    swat_mode = self.pick_unique_state(["laser_swat", "laser_rapid_drum", "laser_frenzy_spin_swat", "laser_double_paw_pounce_pin"])
                elif slot_offset < 0:
                    swat_mode = random.choice(["laser_formation_flank_left", "laser_stalk_freeze", "feather_stalk_wiggle"])
                else:
                    swat_mode = random.choice(["laser_formation_flank_right", "laser_stalk_freeze", "feather_stalk_wiggle"])
                self.fsm.change_state(swat_mode, 0.70, allow_unique_remap=False)
        else:
            if self.fsm.state not in AIR_STATES and self.fsm.state != "pounce_prep":
                self.target_x = target_lx
                if self.fsm.state not in WALK_FAMILY:
                    self.fsm.state = "walking"

    def handle_cat_interactions(self, other_cats, cx, cy, dt, laser_active):
        self.standing_on_cat = None
        if self.current_container is not None or self.fsm.state in AIR_STATES or self.fsm.state in CLIMB_FAMILY:
            return

        if self.fsm.state not in SOCIAL_PAIRED_STATES and not self.is_dragging and getattr(self, "lab_locked_state", None) is None:
            for cat_a in other_cats:
                if cat_a is self or not getattr(cat_a, "alive_flag", True) or cat_a.fsm.state not in SOCIAL_PAIRED_STATES:
                    continue
                cat_b = cat_a.social_partner or cat_a.groom_partner
                if cat_b is None or cat_b is self or not getattr(cat_b, "alive_flag", True):
                    continue
                ax, ay = cat_a.soft_body.center_body.position
                bx, by = cat_b.soft_body.center_body.position
                if abs(cy - ay) < 42.0 and abs(cy - by) < 42.0:
                    left_bound = min(ax, bx) - 22.0
                    right_bound = max(ax, bx) + 22.0
                    if left_bound <= cx <= right_bound:
                        pair_mid = (ax + bx) * 0.5
                        esc_dir = -1.0 if (cx < pair_mid or (abs(cx - pair_mid) < 4.0 and self.cat_id % 2 == 0)) else 1.0
                        self.set_direction(int(esc_dir), force=True)
                        self.one_way_timer = 0.50
                        self.soft_body.set_one_way_pass(True)
                        if self.can_jump():
                            self.grounded_time = 0.0
                            self.peak_fall_vy = 250.0
                            self.jump_cooldown = 0.85
                            self.soft_body.set_position(cx + esc_dir * 12.0, cy - 16.0, esc_dir * 235.0, -425.0)
                            self.fsm.change_state("jump_escape_sandwich", 0.58, allow_unique_remap=False)
                            self.spawn_particle("dust", 0, 18)
                        else:
                            safe_out_x = max(70.0, min(self.screen_w - 70.0, pair_mid + esc_dir * 86.0))
                            self.soft_body.set_position(safe_out_x, cy, esc_dir * 155.0, 0.0)
                            self.target_x = self.resolve_free_target_x(safe_out_x + esc_dir * 45.0)
                            self.fsm.change_state("crowd_squeeze_slip_out", 1.3, allow_unique_remap=False)
                        return

        if (self.has_trait("introvert") or self.has_trait("peacekeeper")) and getattr(self, "lab_locked_state", None) is None and not self.is_dragging:
            close_others = [
                o for o in other_cats
                if o is not self and o.current_container is None
                and abs(o.soft_body.center_body.position.x - cx) < 105.0
                and abs(o.soft_body.center_body.position.y - cy) < 42.0
            ]
            if len(close_others) >= 2 and self.fsm.state not in WALK_FAMILY:
                avg_ox = sum(o.soft_body.center_body.position.x for o in close_others) / len(close_others)
                self.walk_away_from(avg_ox, min_dist=250.0)
                return

        if self.fsm.state in SOCIAL_ACTION_STATES:
            p = self.social_partner
            if p is not None and p.alive_flag and p.current_container is None and self.fsm.timer > 0.15:
                ox, oy = p.soft_body.center_body.position
                dist_p = math.hypot(ox - cx, oy - cy)
                if dist_p <= 185 and abs(oy - cy) < 48:
                    mid_x = (cx + ox) * 0.5
                    side_sign = -1.0 if (cx < ox or (abs(cx - ox) < 2.0 and self.cat_id < p.cat_id)) else 1.0
                    if self.fsm.state in ("patty_cake", "social_bap_duel", "social_paw_high_five", "glare_contest"):
                        spacing = 46.0
                    elif self.fsm.state in ("social_nose_boop", "social_headbutt_bonk", "social_cheek_rub_purr", "social_forehead_nuzzle_warm", "social_telepathic_forehead_link", "ai_bestie_secret_whisper"):
                        spacing = 34.0
                    elif self.fsm.state == "social_cuddle_nap":
                        spacing = 26.0
                    else:
                        spacing = 42.0
                    desired_x = mid_x + side_sign * spacing
                    self.set_direction((-1 if ox >= cx else 1) if self.fsm.state in ("social_tail_slap", "social_tail_intertwine", "ai_bestie_sync_tail_heart") else (1 if ox >= cx else -1), force=True)
                    self.soft_body.set_position(lerp(cx, desired_x, 0.32), cy, 0, self.soft_body.center_body.velocity.y)
                    self.stats["happiness"] = min(100.0, self.stats["happiness"] + dt * 6.0)
                    if self.fsm.state in ("patty_cake", "social_bap_duel", "social_paw_high_five") and random.random() < 0.08:
                        self.spawn_particle("sparkle" if random.random() < 0.65 else "heart", 24 * self.direction, -18)
                    elif self.fsm.state in ("social_headbutt_bonk", "social_cheek_rub_purr", "social_tail_intertwine", "ai_bestie_sync_tail_heart") and random.random() < 0.08:
                        self.spawn_particle("heart", 18 * self.direction, -24)
                    return
            if getattr(self, "lab_locked_state", None) is None:
                self.social_partner = None
                self.social_cooldown = 6.5
                self.fsm.change_state(self.pick_unique_state(SIT_FAMILY), 5.5, allow_unique_remap=False)
            return

        if self.fsm.state in MUTUAL_GROOM_STATES:
            p = self.groom_partner
            if p is not None and p.alive_flag and p.current_container is None and self.fsm.timer > 0.15:
                ox, oy = p.soft_body.center_body.position
                dist_p = math.hypot(ox - cx, oy - cy)
                if dist_p <= 165 and abs(oy - cy) < 44:
                    mid_x = (cx + ox) * 0.5
                    side_sign = -1.0 if (cx < ox or (abs(cx - ox) < 2.0 and self.cat_id < p.cat_id)) else 1.0
                    desired_x = mid_x + side_sign * 36.0
                    self.set_direction(1 if ox >= cx else -1, force=True)
                    self.soft_body.set_position(lerp(cx, desired_x, 0.32), cy, 0, self.soft_body.center_body.velocity.y)
                    self.stats["hygiene"] = min(100.0, self.stats.get("hygiene", 90.0) + dt * 10.0)
                    self.stats["happiness"] = min(100.0, self.stats["happiness"] + dt * 7.5)
                    if random.random() < 0.08:
                        self.spawn_particle("heart" if self.fsm.state in ("groomed_bliss", "groomed_purr_lean", "mutual_groom_cheek_nuzzle", "mutual_groom_forehead_kiss") else "sparkle", 18 * self.direction, -28)
                    return
            if getattr(self, "lab_locked_state", None) is None:
                self.groom_partner = None
                self.groom_cooldown = 6.5
                self.fsm.change_state(self.pick_unique_state(SIT_FAMILY), 5.5, allow_unique_remap=False)
            return

        my_prio = self.get_crowd_priority()
        moving_group = set(WALK_FAMILY) | set(RUN_FAMILY) | {"carrying", "carrying_trash", "carrying_icon", "happy_hop", "seeking_icon", "seeking_social"}

        for other in other_cats:
            if other is self or not getattr(other, "alive_flag", True) or other.current_container is not None:
                continue
            ox, oy = other.soft_body.center_body.position
            dx = ox - cx
            dy = oy - cy
            if abs(dy) >= 34.0:
                continue
            dist = abs(dx)

            if dist < 22.0 and not self.is_dragging and self.fsm.state not in SOCIAL_PAIRED_STATES:
                other_prio = other.get_crowd_priority() if hasattr(other, "get_crowd_priority") else 2
                if my_prio < other_prio or (my_prio == other_prio and self.cat_id > other.cat_id):
                    sep_sign = -1.0 if (self.cat_id % 2 == 0) else 1.0
                    if abs(dx) >= 2.0:
                        sep_sign = -1.0 if dx > 0 else 1.0
                    step_out_x = max(65.0, min(self.screen_w - 65.0, ox + sep_sign * 58.0))
                    self.soft_body.set_position(step_out_x, cy, 0.0, self.soft_body.center_body.velocity.y)
                    return

            if dist < 86.0 and not self.is_dragging and self.fsm.state in moving_group and (dx * self.direction > 0):
                other_prio = other.get_crowd_priority() if hasattr(other, "get_crowd_priority") else 2
                if other_prio >= 2:
                    if self.target_x is not None and abs(self.target_x - ox) < 68.0:
                        stop_slot = ox - self.direction * 66.0
                        self.target_x = None
                        self.soft_body.set_position(lerp(cx, stop_slot, 0.35), cy, 0.0, self.soft_body.center_body.velocity.y)
                        if not laser_active:
                            wait_st = self.pick_unique_state(QUEUE_SPECTATOR_FAMILY + ["social_polite_bow_pass"])
                            self.fsm.change_state(wait_st, random.uniform(3.2, 5.2), allow_unique_remap=False)
                        return
                    elif self.evade_cooldown <= 0.0 and self.can_jump():
                        self.perform_evasive_vault(other)
                        return
                    else:
                        self.one_way_timer = max(self.one_way_timer, 0.25)
                        self.soft_body.set_one_way_pass(True)

            if 44.0 <= dist <= 130.0 and not laser_active and not self.is_dragging:
                if not self.has_trait("introvert") and not other.has_trait("introvert"):
                    calm_pool = set(SIT_FAMILY + LOAF_FAMILY + GROOM_FAMILY) | {"idle"}
                    if self.fsm.state in calm_pool and other.fsm.state in calm_pool:
                        social_chance = 0.075 if self.has_trait("affectionate") else 0.048
                        if (self.social_cooldown <= 0 and getattr(other, "social_cooldown", 0.0) <= 0 and random.random() < social_chance) or (self.groom_cooldown <= 0 and getattr(other, "groom_cooldown", 0.0) <= 0 and random.random() < social_chance):
                            self.start_paired_interaction(other, dx)
                            return

            if dist < 56.0 and not self.is_dragging and self.fsm.state not in SOCIAL_PAIRED_STATES:
                other_prio = other.get_crowd_priority() if hasattr(other, "get_crowd_priority") else 2
                if my_prio < other_prio or (my_prio == other_prio and self.cat_id > other.cat_id):
                    sep_dir = -1.0 if dx > 0 else 1.0
                    if abs(dx) < 3.0:
                        sep_dir = 1.0 if self.cat_id % 2 == 0 else -1.0
                    target_sep_x = ox + sep_dir * 58.0
                    clamped_sep_x = max(55.0, min(self.screen_w - 55.0, target_sep_x))
                    new_x = lerp(cx, clamped_sep_x, 0.25)
                    cur_vx, cur_vy = self.soft_body.center_body.velocity
                    if self.fsm.state in STATIONARY_STATES:
                        self.soft_body.set_position(new_x, cy, 0.0, cur_vy)
                    else:
                        self.soft_body.set_position(new_x, cy, cur_vx * 0.5, cur_vy)

    def count_cats_at_item(self, item, other_cats, radius=82.0):
        if not other_cats or item is None:
            return 0
        ix, iy = item.body.position
        cnt = 0
        for o in other_cats:
            if o is self or not getattr(o, "alive_flag", True) or o.current_container is not None:
                continue
            ox, oy = o.soft_body.center_body.position
            if abs(ox - ix) < radius and abs(oy - iy) < 55.0:
                cnt += 1
        return cnt

    def handle_items(self, items, cx, cy, dt, other_cats=None):
        if self.fsm.state in CONTAINER_STATES:
            if self.current_container is None or not self.current_container.alive or self.current_container.is_dragging:
                self.leave_container()
                return
            if self.fsm.state == "tube_stuck_walk":
                return
            ix, iy = self.current_container.body.position
            if self.fsm.state in ROOMBA_FAMILY:
                if self.fsm.state != "roomba_dj_spin":
                    self.direction = self.current_container.direction
                self.soft_body.set_position(ix, iy - 22, self.current_container.body.velocity.x, 0)
                self.stats["happiness"] = min(100.0, self.stats["happiness"] + dt * 6.5)
                return
            if self.fsm.state == "rummage_trash":
                self.current_container.wobble = 1.0
                self.soft_body.set_position(ix, iy - 16, 0, 0)
                if random.random() < 0.14:
                    self.spawn_particle("crumb", random.uniform(-22, 22), -24)
                return
            offset_y = -6 if self.fsm.state in GLASS_FAMILY else (-14 if self.fsm.state in BED_FAMILY else -10)
            self.soft_body.set_position(ix, iy + offset_y, 0, 0)
            self.stats["happiness"] = min(100.0, self.stats["happiness"] + dt * 5.0)
            if self.fsm.state in BED_FAMILY:
                self.stats["energy"] = min(100.0, self.stats["energy"] + dt * 5.5)
                if self.stats["energy"] >= 96.0 and self.boredom_accum > 3.5:
                    self.leave_container()
            return

        if self.carried_item is not None or self.fsm.state in AIR_STATES or self.fsm.state in SOCIAL_PAIRED_STATES or self.fsm.state in CLIMB_FAMILY or self.fsm.state in ("peek_edge", "corner_fish_out", "carrying_icon", "seeking_icon", "seeking_social"):
            return

        calm_seek_states = set(SIT_FAMILY + LOAF_FAMILY + BEG_FAMILY) | {"idle", "scratching"}
        prefs = self.ai_memory.get("item_preferences", {}) if hasattr(self, "ai_memory") else {}

        for item in items:
            if not item.alive:
                continue
            ix, iy = item.body.position
            dx = ix - cx
            dy = iy - cy
            dist = math.hypot(dx, dy)

            if item.item_type == "auto_feeder" and dist < 115 and abs(dy) < 55 and not self.is_dragging:
                if self.stats["hunger"] >= 88.0 and self.claimed_item is None:
                    self.item_cooldowns["auto_feeder"] = 18.0
                    self.walk_away_from(ix, min_dist=240.0)
                    return
                elif self.stats["hunger"] < 88.0 and self.item_cooldowns.get("auto_feeder", 0.0) <= 0.0 and getattr(item, "dispense_cooldown", 0.0) <= 0.0:
                    item.ready_to_dispense = True
                    self.item_cooldowns["auto_feeder"] = 10.0

            if item.item_type == "sunbeam" and dist < 85 and abs(dy) < 42 and not self.is_dragging:
                if self.count_cats_at_item(item, other_cats, radius=75.0) < 2:
                    self.stats["energy"] = min(100.0, self.stats["energy"] + dt * 3.5)
                    self.stats["happiness"] = min(100.0, self.stats["happiness"] + dt * 4.5)
                    if self.fsm.state in ("idle", "sitting", "walking") and random.random() < 0.06:
                        self.fsm.change_state(self.pick_unique_state(SUN_FAMILY), random.uniform(7.0, 12.0), allow_unique_remap=False)
                        return

            if item.item_type == "boombox" and dist < 290:
                self.listening_music = True
                self.stats["happiness"] = min(100.0, self.stats["happiness"] + dt * 3.0)
                if self.fsm.state in calm_seek_states and random.random() < (0.05 if self.has_trait("musical") else 0.025):
                    self.fsm.change_state(self.pick_unique_state(DANCE_FAMILY), random.uniform(5.0, 8.0), allow_unique_remap=False)

            if item.item_type == "balloon" and dist < 58:
                item.remove()
                self.stats["happiness"] = max(0.0, self.stats["happiness"] - 15.0)
                self.fsm.change_state("startled_arch", 2.4, allow_unique_remap=False)
                self.soft_body.apply_impulse(0, -580)
                self.spawn_particle("water")
                return

            if item.item_type == "butterfly" and dist < 440 and not item.is_dragging:
                self.set_direction(1 if dx >= 0 else -1)
                if dist < 72:
                    item.base_hover_y = random.uniform(120.0, 360.0)
                    item.direction *= -1
                    self.stats["happiness"] = min(100.0, self.stats["happiness"] + 10.0)
                    self.record_item_preference("butterfly", 3.0)
                    self.pounce_chain_remaining = 0
                    self.toy_jump_attempts = 0
                    self.homing_pounce_active = False
                    self.spawn_particle("sparkle", 0, -30)
                    if random.random() < 0.40:
                        self.perform_backflip()
                    return
                elif self.can_jump() and abs(dx) < 340 and dy < -35 and self.count_cats_at_item(item, other_cats, radius=120.0) < 2:
                    if random.random() < 0.14:
                        self.start_multi_jump_hunt(target_item=item)
                        return
                    elif self.fsm.state in calm_seek_states:
                        self.fsm.change_state(self.pick_unique_state(["ekekek", "long_cat_reach", "meerkat_stand", "sit_bird_watch"]), 3.0, allow_unique_remap=False)
                        return

        bins = [it for it in items if it.alive and it.item_type == "recycle_bin"]
        if bins and self.item_cooldowns.get("recycle_bin", 0.0) <= 0.0:
            for item in items:
                if item.alive and item.item_type == "trash_file" and item.ready_for_cleanup and item.carried_by is None:
                    ix, iy = item.body.position
                    dist = math.hypot(ix - cx, iy - cy)
                    if dist < 58 and abs(iy - cy) < 48 and not self.is_dragging:
                        self.carried_item = item
                        item.carried_by = self
                        self.target_x = bins[0].body.position.x
                        self.fsm.change_state("carrying_trash", 5.0, allow_unique_remap=False)
                        return
                    elif dist < 420 and self.fsm.state in calm_seek_states and self.count_cats_at_item(item, other_cats, radius=90.0) == 0:
                        self.target_x = ix
                        self.fsm.change_state("walking", 4.5, allow_unique_remap=False)
                        return

        feeders = [it for it in items if it.alive and it.item_type == "auto_feeder"]
        edible_types = ("fish", "meat", "cheese", "sushi", "milk", "boba_tea", "catnip")
        best_food = None
        if self.claimed_item is not None and self.claimed_item.alive and self.claimed_item.carried_by is None:
            if self.claimed_item.item_type in edible_types:
                best_food = self.claimed_item

        if best_food is None:
            best_score = 999999.0
            for item in items:
                if not item.alive or item.carried_by is not None:
                    continue
                if item.item_type in edible_types:
                    if item.claimed_by is None or item.claimed_by == self:
                        near_feeder = any(abs(item.body.position.x - fd.body.position.x) < 180 for fd in feeders)
                        if near_feeder and self.stats["hunger"] >= 92.0 and item.consume_progress == 0.0:
                            hungry_others = any(o is not self and o.stats.get("hunger", 100.0) < 88.0 for o in (other_cats or []))
                            if hungry_others:
                                continue
                        d = math.hypot(item.body.position.x - cx, item.body.position.y - cy)
                        pref_bonus = float(prefs.get(item.item_type, 10.0)) * 2.2
                        score = d - pref_bonus
                        if score < best_score:
                            best_score = score
                            best_food = item

        if best_food is not None:
            if getattr(self, "last_food_ref", None) is not best_food:
                self.last_food_ref = best_food
                self.food_jump_attempts = 0
            best_food.claimed_by = self
            self.claimed_item = best_food
            self.food_seek_timer += dt
            ix, iy = best_food.body.position
            dx = ix - cx
            dy = iy - cy
            dist = math.hypot(dx, dy)

            if dist >= 66 or abs(dy) >= 56:
                if self.food_seek_timer > 2.4:
                    self.food_seek_timer = 0.0
                    self.food_jump_attempts = getattr(self, "food_jump_attempts", 0) + 1
                    if self.food_jump_attempts >= 3 or dy < -190 or (dy < -55 and self.has_trait("climber")):
                        self.food_jump_attempts = 0
                        self.start_climbing(ix, iy - 18.0)
                        return
                    elif dy < -50 and self.can_jump():
                        self.homing_pounce_active = True
                        self.pounce_target_item = best_food
                        self.perform_pounce(ix, iy - 22.0, style=self.pick_unique_state(JUMP_FAMILY))
                        return
                    elif dy > 55:
                        self.start_jump_down(target_x=ix)
                        return
                    else:
                        self.start_climbing(ix, iy - 16.0)
                        return

                if dy > 65 and not self.is_dragging:
                    self.set_direction(1 if dx >= 0 else -1, force=True)
                    self.drop_target_x = ix
                    if abs(dx) < 240:
                        self.soft_body.center_body.velocity = (0, self.soft_body.center_body.velocity.y)
                        self.fsm.change_state("peek_edge", 0.28, allow_unique_remap=False)
                    else:
                        self.start_jump_down(target_x=ix)
                    return

                if dy < -68 and self.can_jump():
                    self.food_jump_attempts = getattr(self, "food_jump_attempts", 0) + 1
                    climb_prefer = (
                        self.food_jump_attempts >= 3
                        or dy < -280
                        or abs(dx) > 520
                        or (self.has_trait("climber") and random.random() < 0.65)
                        or random.random() < 0.42
                    )
                    if climb_prefer:
                        self.food_jump_attempts = 0
                        self.start_climbing(ix, iy - 18.0)
                    elif dy < -180:
                        self.homing_pounce_active = True
                        self.pounce_target_item = best_food
                        self.perform_high_jump(ix, iy - 20.0)
                    else:
                        self.homing_pounce_active = True
                        self.pounce_target_item = best_food
                        self.perform_pounce(ix, iy - 22.0, style=self.pick_unique_state(JUMP_FAMILY))
                    return

            if best_food.item_type == "boba_tea":
                if dist < 68 and abs(dy) < 56 and not self.is_dragging:
                    self.food_seek_timer = 0.0
                    self.food_jump_attempts = 0
                    self.set_direction(1 if ix >= cx else -1)
                    self.soft_body.center_body.velocity = (0, self.soft_body.center_body.velocity.y)
                    boba_states = [
                        "drink_boba_tea", "boba_straw_slurp", "boba_pearl_chew",
                        "boba_bubble_blow", "boba_cup_hug_sip", "boba_brain_freeze",
                        "drink_boba_double_straw", "drink_boba_chew_dance",
                        "drink_boba_happy_wiggle", "drink_boba_joy_spin",
                        "drink_boba_slurp_spin_happy", "drink_boba_ecstasy_glow", "drink_boba_galaxy_slurp"
                    ]
                    if self.fsm.state not in boba_states:
                        self.fsm.change_state(self.pick_unique_state(boba_states), 2.8, allow_unique_remap=False)
                    else:
                        self.fsm.timer = max(self.fsm.timer, 0.85)
                    self.stats["hunger"] = min(100.0, self.stats["hunger"] + dt * 22.0)
                    self.stats["happiness"] = min(100.0, self.stats["happiness"] + dt * 12.0)
                    if random.random() < 0.20:
                        self.spawn_particle("heart" if random.random() < 0.5 else "sparkle", 28 * self.direction, -14)
                    if best_food.consume_step(dt, rate=0.45):
                        self.record_item_preference("boba_tea", 4.0)
                        self.claimed_item = None
                        self.spawn_particle("heart")
                        self.fsm.change_state(self.pick_unique_state(["victory_wiggle", "play_victory_prance"]), 2.5, allow_unique_remap=False)
                    return
                else:
                    self.target_x = ix - 22 * (1 if ix >= cx else -1)
                    if self.fsm.state not in WALK_FAMILY:
                        self.fsm.change_state("walking", 4.5, allow_unique_remap=False)
                    return

            if best_food.item_type == "milk":
                if dist < 66 and abs(dy) < 54 and not self.is_dragging:
                    self.food_seek_timer = 0.0
                    self.food_jump_attempts = 0
                    self.set_direction(1 if ix >= cx else -1)
                    self.soft_body.center_body.velocity = (0, self.soft_body.center_body.velocity.y)
                    milk_states = [
                        "drinking", "drink_dainty_sip", "drink_rapid_lap",
                        "drink_paw_dip_lick", "drink_messy_splash", "drink_zen_slow_lap",
                        "drink_milk_beard_lick", "drink_fountain_slurp", "drink_milk_paw_scoop"
                    ]
                    if self.fsm.state not in milk_states:
                        self.fsm.change_state(self.pick_unique_state(milk_states), 2.6, allow_unique_remap=False)
                    else:
                        self.fsm.timer = max(self.fsm.timer, 0.80)
                    self.stats["hunger"] = min(100.0, self.stats["hunger"] + dt * 20.0)
                    self.stats["happiness"] = min(100.0, self.stats["happiness"] + dt * 7.0)
                    if random.random() < 0.20:
                        self.spawn_particle("milk_drop", 34 * self.direction, -6)
                    if best_food.consume_step(dt, rate=0.48):
                        self.record_item_preference("milk", 3.5)
                        self.claimed_item = None
                        self.spawn_particle("heart")
                        self.walk_away_from(ix, min_dist=180.0)
                    return
                else:
                    self.target_x = ix - 24 * (1 if ix >= cx else -1)
                    if self.fsm.state not in WALK_FAMILY:
                        self.fsm.change_state("walking", 4.5, allow_unique_remap=False)
                    return

            if best_food.item_type in ("fish", "meat", "cheese", "sushi"):
                if dist < 66 and abs(dy) < 56 and not self.is_dragging:
                    self.food_seek_timer = 0.0
                    self.food_jump_attempts = 0
                    carry_chance = 0.32 if self.has_trait("climber") or self.has_trait("foodie") else 0.16
                    if best_food.consume_progress == 0.0 and random.random() < carry_chance:
                        self.carried_item = best_food
                        best_food.carried_by = self
                        best_food.claimed_by = self
                        best_food.consume_progress = 0.06
                        if not (random.random() < 0.50 and self.jump_to_random_perch()):
                            self.pick_escape_target(other_cats)
                            self.fsm.change_state("carrying", 3.2, allow_unique_remap=False)
                        return
                    self.set_direction(1 if ix >= cx else -1)
                    self.soft_body.center_body.velocity = (0, self.soft_body.center_body.velocity.y)
                    if self.fsm.state not in EAT_FAMILY:
                        self.fsm.change_state(self.pick_unique_state(EAT_FAMILY), 2.6, allow_unique_remap=False)
                    else:
                        self.fsm.timer = max(self.fsm.timer, 0.80)
                    self.stats["hunger"] = min(100.0, self.stats["hunger"] + dt * 26.0)
                    self.stats["happiness"] = min(100.0, self.stats["happiness"] + dt * 9.0)
                    if random.random() < 0.22:
                        self.spawn_particle("crumb", 32 * self.direction, -8)
                    if best_food.consume_step(dt, rate=0.55):
                        self.record_item_preference(best_food.item_type, 4.0)
                        self.claimed_item = None
                        self.spawn_particle("heart")
                        if any(abs(ix - fd.body.position.x) < 190 for fd in feeders):
                            self.walk_away_from(ix, min_dist=210.0)
                        else:
                            self.fsm.change_state(self.pick_unique_state(["victory_wiggle", "play_victory_prance"]), 2.4, allow_unique_remap=False)
                    return
                else:
                    self.target_x = ix
                    if self.fsm.state not in WALK_FAMILY:
                        self.fsm.change_state("walking", 4.5, allow_unique_remap=False)
                    return

            if best_food.item_type == "catnip":
                if dist < 60 and abs(dy) < 54:
                    self.food_seek_timer = 0.0
                    self.food_jump_attempts = 0
                    best_food.remove()
                    self.record_item_preference("catnip", 5.0)
                    self.claimed_item = None
                    self.stats["happiness"] = 100.0
                    self.stats["energy"] = 100.0
                    self.pick_random_target()
                    self.fsm.change_state(self.pick_unique_state(RUN_FAMILY), 7.5, allow_unique_remap=False)
                    self.spawn_particle("star")
                    return
                else:
                    self.target_x = ix
                    if self.fsm.state not in WALK_FAMILY:
                        self.fsm.change_state("walking", 4.5, allow_unique_remap=False)
                    return
        else:
            self.food_seek_timer = 0.0

        for item in items:
            if not item.alive or item.carried_by is not None:
                continue
            ix, iy = item.body.position
            dx = ix - cx
            dy = iy - cy
            dist = math.hypot(dx, dy)
            crowd_near = self.count_cats_at_item(item, other_cats, radius=82.0)

            if item.item_type == "feather_wand":
                if self.item_cooldowns.get("feather_wand", 0.0) > 0.0:
                    continue
                if dist < 86 and abs(dy) < 62 and not self.is_dragging:
                    if crowd_near >= 2:
                        self.item_cooldowns["feather_wand"] = random.uniform(6.0, 10.0)
                        self.set_direction(1 if ix >= cx else -1, force=True)
                        self.fsm.change_state(self.pick_unique_state(QUEUE_SPECTATOR_FAMILY), random.uniform(3.5, 5.5), allow_unique_remap=False)
                        return
                    self.item_interest_accum["feather_wand"] = self.item_interest_accum.get("feather_wand", 0.0) + dt * 1.25
                    stand_side = -1 if (cx < ix or (abs(cx - ix) < 10 and self.cat_id % 2 == 0)) else 1
                    desired_x = ix + stand_side * 42.0
                    self.set_direction(1 if ix >= cx else -1, force=True)
                    self.target_x = None
                    self.soft_body.set_position(lerp(cx, desired_x, 0.25), cy, 0, self.soft_body.center_body.velocity.y)
                    item.wobble = 1.0
                    self.stats["happiness"] = min(100.0, self.stats["happiness"] + dt * 7.5)
                    if self.item_interest_accum["feather_wand"] >= 4.0:
                        self.item_interest_accum["feather_wand"] = 0.0
                        self.item_cooldowns["feather_wand"] = random.uniform(22.0, 34.0)
                        self.record_item_preference("feather_wand", 3.0)
                        self.walk_away_from(ix, min_dist=200.0)
                        return
                    if self.can_jump() and random.random() < 0.045:
                        self.grounded_time = 0.0
                        self.peak_fall_vy = 280.0
                        self.soft_body.set_one_way_pass(True)
                        self.soft_body.set_position(cx, cy - 14, self.direction * 95.0, -490.0)
                        self.fsm.change_state("feather_leap_grab", 0.68, allow_unique_remap=False)
                        self.jump_cooldown = 1.05
                        self.spawn_particle("sparkle", 12 * self.direction, -48)
                        return
                    if self.fsm.state not in ("feather_high_swat", "feather_stalk_wiggle"):
                        chosen_fw = "feather_high_swat" if random.random() < 0.72 else "feather_stalk_wiggle"
                        self.fsm.change_state(chosen_fw, random.uniform(2.6, 3.8), allow_unique_remap=False)
                    return
                elif dist < 380 and abs(dy) < 65 and crowd_near < 2 and self.fsm.state in calm_seek_states and random.random() < 0.09:
                    slot_sign = -1 if cx < ix else 1
                    self.target_x = self.resolve_free_target_x(ix + slot_sign * 44.0)
                    self.fsm.change_state("stalk_crawl", 4.2, allow_unique_remap=False)
                    return

            if item.item_type in ("cat_grass_pot", "money_stack", "scratcher"):
                itype = item.item_type
                if self.item_cooldowns.get(itype, 0.0) > 0.0:
                    continue
                if dist < 82 and abs(dy) < 55 and not self.is_dragging:
                    if crowd_near >= 2:
                        self.item_cooldowns[itype] = random.uniform(6.0, 10.0)
                        self.set_direction(1 if ix >= cx else -1, force=True)
                        self.fsm.change_state(self.pick_unique_state(QUEUE_SPECTATOR_FAMILY), random.uniform(3.5, 5.5), allow_unique_remap=False)
                        return
                    self.item_interest_accum[itype] = self.item_interest_accum.get(itype, 0.0) + dt * 1.3
                    stand_side = -1 if cx < ix else 1
                    desired_x = ix + stand_side * 42.0
                    self.set_direction(1 if dx >= 0 else -1)
                    self.target_x = None
                    self.soft_body.set_position(lerp(cx, desired_x, 0.22), cy, 0, self.soft_body.center_body.velocity.y)
                    item.wobble = 1.0
                    self.stats["happiness"] = min(100.0, self.stats["happiness"] + dt * 6.5)
                    if self.item_interest_accum[itype] >= 3.8:
                        self.item_interest_accum[itype] = 0.0
                        self.item_cooldowns[itype] = random.uniform(24.0, 38.0)
                        self.record_item_preference(itype, 3.0)
                        self.walk_away_from(ix, min_dist=210.0)
                        return
                    if itype == "cat_grass_pot" and self.fsm.state not in ("sniff_inspect", "chin_rub"):
                        self.fsm.change_state(random.choice(["sniff_inspect", "chin_rub"]), 3.2, allow_unique_remap=False)
                    elif itype == "money_stack":
                        if self.fsm.state not in MONEY_FAMILY:
                            self.fsm.change_state(self.pick_unique_state(MONEY_FAMILY), 3.4, allow_unique_remap=False)
                        if self.expr_cooldown <= 0.0 and self.expression not in ("money_eyes", "gold_coin_eyes", "diamond_sparkle_eyes", "cash_rain_bliss", "rich_sunglasses_gold"):
                            m_expr = random.choice(["money_eyes", "gold_coin_eyes", "diamond_sparkle_eyes", "cash_rain_bliss", "rich_sunglasses_gold"])
                            self.locked_expression = m_expr
                            self.expression = m_expr
                            self.expr_cooldown = 4.0
                    elif itype == "scratcher":
                        if self.fsm.state not in SCRATCH_FAMILY:
                            self.fsm.change_state(self.pick_unique_state(SCRATCH_FAMILY), 4.5, allow_unique_remap=False)
                        elif random.random() < 0.14:
                            self.spawn_particle("crumb", 26 * self.direction, -12)
                    return
                elif dist < 380 and abs(dy) < 65 and crowd_near < 2 and self.fsm.state in calm_seek_states and random.random() < 0.08:
                    slot_sign = -1 if cx < ix else 1
                    self.target_x = self.resolve_free_target_x(ix + slot_sign * 42.0)
                    self.fsm.change_state("walking", 4.5, allow_unique_remap=False)
                    return

            if item.item_type in ("cardboard_tube", "recycle_bin", "roomba", "glass", "box", "bed"):
                itype = item.item_type
                if self.container_cooldown <= 0 and self.item_cooldowns.get(itype, 0.0) <= 0.0 and item.occupied_by is None:
                    if dist < 66 and abs(dy) < 50 and not self.is_dragging:
                        if itype == "bed" and self.stats["energy"] >= 78.0 and random.random() < 0.5:
                            self.set_direction(1 if dx >= 0 else -1)
                            self.soft_body.set_position(ix, iy - 22, 0, -220)
                            self.fsm.change_state(self.pick_unique_state(["bed_bounce", "kneading", "air_biscuit"]), random.uniform(4.0, 6.0), allow_unique_remap=False)
                            self.container_cooldown = 14.0
                            self.spawn_particle("star", 0, -30)
                            return
                        item.occupied_by = self
                        self.current_container = item
                        self.boredom_accum = 0.0
                        self.record_item_preference(itype, 3.0)
                        if itype == "box":
                            st_name = self.pick_unique_state(BOX_FAMILY)
                        elif itype == "glass":
                            st_name = self.pick_unique_state(GLASS_FAMILY)
                        elif itype == "bed":
                            st_name = self.pick_unique_state(BED_FAMILY)
                        elif itype == "roomba":
                            st_name = self.pick_unique_state(ROOMBA_FAMILY)
                        elif itype == "cardboard_tube":
                            st_name = "tube_stuck_walk"
                        else:
                            st_name = "rummage_trash"
                        self.fsm.change_state(st_name, random.uniform(5.5, 9.0), allow_unique_remap=False)
                        if itype in ("glass", "bed", "box"):
                            off_y = -6 if itype == "glass" else (-14 if itype == "bed" else -10)
                            self.soft_body.set_position(ix, iy + off_y, 0, 0)
                            self.spawn_particle("heart" if itype != "bed" else "zzz")
                        return
                    elif dist < 390 and abs(dy) < 65 and crowd_near == 0 and self.fsm.state in calm_seek_states and random.random() < 0.08:
                        self.target_x = self.resolve_free_target_x(ix)
                        self.fsm.change_state("walking", 4.8, allow_unique_remap=False)
                        return

            if item.item_type in ("yarn", "mouse_toy", "bell_ball", "trash_file", "rubber_duck") and dist < 280 and not self.is_dragging:
                itype = item.item_type
                if self.item_cooldowns.get(itype, 0.0) > 0.0:
                    continue

                if crowd_near >= 2 and dist < 110:
                    self.item_cooldowns[itype] = random.uniform(6.0, 10.0)
                    self.set_direction(1 if ix >= cx else -1, force=True)
                    self.fsm.change_state(self.pick_unique_state(QUEUE_SPECTATOR_FAMILY), random.uniform(3.2, 5.0), allow_unique_remap=False)
                    return

                near_corner = (ix < 92.0 or ix > self.screen_w - 92.0)
                if near_corner and abs(dy) < 60 and itype in ("yarn", "bell_ball", "rubber_duck"):
                    stand_x = 122.0 if ix < 92.0 else self.screen_w - 122.0
                    if abs(cx - stand_x) > 34.0:
                        self.target_x = stand_x
                        self.fsm.change_state("walking", 3.0, allow_unique_remap=False)
                    else:
                        self.soft_body.center_body.velocity = (0, self.soft_body.center_body.velocity.y)
                        self.corner_toy_ref = item
                        self.item_cooldowns[itype] = random.uniform(16.0, 24.0)
                        self.fsm.change_state("corner_fish_out", 1.2, allow_unique_remap=False)
                    return

                if dy < -85 and crowd_near < 2 and self.can_jump() and random.random() < 0.08:
                    if random.random() < 0.45:
                        self.start_climbing(ix, iy - 18.0)
                    else:
                        self.start_multi_jump_hunt(target_item=item)
                    return

                if itype == "mouse_toy" and crowd_near < 2 and 90 <= dist <= 220 and abs(dy) < 55 and self.can_jump() and random.random() < 0.06:
                    self.start_multi_jump_hunt(target_item=item)
                    return

                if abs(dy) < 58:
                    if dist < 66:
                        self.pounce_chain_remaining = 0
                        self.toy_jump_attempts = 0
                        self.toy_seek_timer = 0.0
                        self.homing_pounce_active = False
                        self.set_direction(1 if dx >= 0 else -1)
                        self.item_interest_accum[itype] = self.item_interest_accum.get(itype, 0.0) + 1.35

                        if itype in ("mouse_toy", "rubber_duck") and random.random() < 0.28:
                            self.carried_item = item
                            item.carried_by = self
                            self.item_cooldowns[itype] = random.uniform(18.0, 28.0)
                            self.pick_escape_target(other_cats)
                            self.fsm.change_state("carrying", 3.5, allow_unique_remap=False)
                            return

                        item.wobble = 1.0
                        if itype == "rubber_duck":
                            self.spawn_particle("music", 20 * self.direction, -20)
                        push_dir = 1 if (ix > 120 and (self.direction > 0 or ix < self.screen_w - 120)) else (-1 if ix > self.screen_w - 120 else self.direction)
                        item.body.apply_impulse_at_local_point((push_dir * 275, -145), (0, 0))
                        self.soft_body.center_body.velocity = (0, self.soft_body.center_body.velocity.y)

                        if self.item_interest_accum[itype] >= 2.5:
                            self.item_interest_accum[itype] = 0.0
                            self.item_cooldowns[itype] = random.uniform(18.0, 28.0)
                            self.record_item_preference(itype, 3.0)
                            self.fsm.change_state("play_yarn_quick_kick_release", 1.4, allow_unique_remap=False)
                        else:
                            self.fsm.change_state(random.choice(["batting", "play_gentle_pat", "toy_juggle_kick", "play_turn_taking_pat"]), 1.8, allow_unique_remap=False)
                        self.stats["happiness"] = min(100.0, self.stats["happiness"] + 6.0)
                        return
                    elif self.fsm.state in calm_seek_states and crowd_near < 2 and random.random() < 0.12:
                        self.target_x = self.resolve_free_target_x(ix)
                        self.fsm.change_state("stalk_crawl" if random.random() < 0.35 else "walking", 3.5, allow_unique_remap=False)
                        return

    def update_kinematics(self, dt):
        t = self.anim_time
        st = self.fsm.state
        vx, vy = self.soft_body.center_body.velocity

        target_sx, target_sy = 1.0, 1.0
        target_bob, target_rear_bob, target_tilt = 0.0, 0.0, 0.0
        target_hx, target_hy, target_hrot = 32.0 * self.direction, -24.0, 0.0
        target_eye, target_pupil, target_neck = 1.0, 1.0, 0.0
        target_ear_sy, target_ear_sp = 1.0, 0.0
        target_leg_ext, target_tongue_ext, target_tail_sc = 1.0, 1.0, 1.0

        self.blink_timer -= dt
        if self.blink_timer <= 0:
            target_eye = 0.05
            if self.blink_timer <= -0.16:
                self.blink_timer = random.uniform(3.2, 6.8)

        v_seed = sum((idx + 1) * ord(ch) for idx, ch in enumerate(st))
        v_freq = 3.0 + (v_seed % 9) * 1.1
        v_tilt_bias = ((v_seed % 7) - 3) * 3.2
        v_ear_bias = ((v_seed % 5) - 2) * 4.5
        safe_timer = 0.85 if (getattr(self, "lab_locked_state", None) is not None or self.fsm.timer > 2.5) else max(0.15, min(1.15, self.fsm.timer))

        if st in ("backflip", "double_flip", "laser_pounce_spin", "laser_spin_pounce", "land_roll", "play_somersault_roll", "play_tail_somersault", "social_leapfrog", "jump_spiral_leap", "jump_midair_pirouette"):
            dur = 0.92 if st == "double_flip" else 0.72
            if getattr(self, "lab_locked_state", None) is not None:
                progress = (t * 1.35) % 1.0
            else:
                progress = max(0.0, min(1.0, (dur - safe_timer) / max(0.2, dur)))
            rot_mult = 720.0 if st == "double_flip" else 360.0
            spin_dir = -1 if st in ("backflip", "double_flip") else 1
            self.body_tilt = spin_dir * progress * rot_mult * self.direction
            target_sx, target_sy = 1.10, 0.88
            target_hx, target_hy = 26.0 * self.direction, -20.0
            speed = 12.0 * dt
            self.stretch_x = lerp(self.stretch_x, target_sx, speed)
            self.stretch_y = lerp(self.stretch_y, target_sy, speed)
            self.head_off_x = lerp(self.head_off_x, target_hx, speed)
            self.head_off_y = lerp(self.head_off_y, target_hy, speed)
            return

        if st == "zoom_tail_tornado":
            self.direction = 1 if int(t * 16.0) % 2 == 0 else -1
            self.body_tilt = math.sin(t * 28.0) * 18.0
            target_sx, target_sy = 1.18, 0.86
            target_bob = -abs(math.sin(t * 24.0)) * 10.0
            target_hx, target_hy = 22.0 * self.direction, -24.0
            target_tail_sc = 1.55
            if random.random() < 0.25:
                self.spawn_particle("dust", random.uniform(-24, 24), 20)
        elif st == "cat_yoga_routine":
            phase = int(t * 0.8) % 3
            if phase == 0:
                target_sx, target_sy = 1.42, 0.72
                target_bob, target_rear_bob = 14.0, -14.0
                target_hx, target_hy = 38.0 * self.direction, -8.0
            elif phase == 1:
                target_sx, target_sy = 1.36, 0.76
                target_bob, target_rear_bob = -10.0, 12.0
                target_hx, target_hy = 26.0 * self.direction, -42.0
                target_hrot = -18.0 * self.direction
            else:
                target_sx, target_sy = 0.82, 1.32
                target_bob, target_rear_bob = -12.0, 6.0
                target_hx, target_hy = 18.0 * self.direction, -44.0
            target_eye = 0.1
        elif st == "shadow_hunt_stalk":
            target_sx, target_sy = 1.38, 0.64
            target_bob = 13.0
            target_rear_bob = 5.0 + math.sin(t * 34.0) * 5.5
            target_hx = 40.0 * self.direction
            target_hy = -6.0
            target_hrot = 16.0 * self.direction
            target_pupil = 1.48
            target_ear_sp = 18.0
        elif st == "screen_glass_tap":
            tap_w = math.sin(t * 14.0)
            target_sx, target_sy = 0.82, 1.28
            target_bob = -8.0 + abs(tap_w) * 3.0
            target_rear_bob = 8.0
            target_hx = 10.0 * self.direction
            target_hy = -42.0
            target_hrot = tap_w * 8.0
            target_pupil = 1.38
        elif st == "meow_serenade":
            sing = abs(math.sin(t * 8.0))
            target_sx, target_sy = 0.86, 1.20 + sing * 0.08
            target_bob = -6.0 - sing * 4.0
            target_rear_bob = 8.0
            target_hx = 20.0 * self.direction
            target_hy = -40.0 - sing * 5.0
            target_hrot = -15.0 * self.direction
            if random.random() < 0.08:
                self.spawn_particle("music", 24 * self.direction, -38)
        elif st in ("drink_boba_tea", "boba_straw_slurp", "boba_pearl_chew"):
            slurp = abs(math.sin(t * (22.0 if st == "boba_straw_slurp" else 14.0)))
            target_sx, target_sy = 0.88, 1.16
            target_bob = -6.0 + slurp * 2.5
            target_rear_bob = 8.0
            target_hx = 20.0 * self.direction
            target_hy = -34.0 + slurp * 2.0
            target_hrot = 8.0 * self.direction
        elif st == "breakdance":
            self.body_tilt = math.sin(t * 10.0) * 20.0 + 175.0
            self.direction = 1 if math.cos(t * 7.0) >= 0 else -1
            target_sx, target_sy = 1.12, 0.86
            target_bob = -4.0 + abs(math.sin(t * 12.0)) * 5.0
        elif st in ("run_cheetah_sprint", "run_rocket_zoom"):
            stride = math.sin(t * 22.0)
            target_sx = 1.38 + stride * 0.14
            target_sy = 0.66 - stride * 0.08
            target_bob = -abs(stride) * 7.0 + 6.0
            target_rear_bob = -abs(math.cos(t * 22.0)) * 7.0 + 6.0
            target_hx = 44.0 * self.direction
            target_hy = -12.0
            target_ear_sp = 22.0
            target_leg_ext = 1.42
            target_tail_sc = 1.45
        elif st == "run_bunny_gallop":
            gallop = abs(math.sin(t * 16.0))
            target_sx = 1.16 - gallop * 0.12
            target_sy = 0.86 + gallop * 0.16
            target_bob = -gallop * 14.0
            target_rear_bob = -abs(math.cos(t * 16.0)) * 12.0
            target_hx = 32.0 * self.direction
            target_hy = -28.0 - gallop * 8.0
            target_leg_ext = 1.28
        elif st in ("run_turbo_drift", "run_drift_corner_spark"):
            target_sx, target_sy = 1.28, 0.78
            target_tilt = 14.0 * self.direction
            target_bob = math.sin(t * 36.0) * 2.5 + 6.0
            target_rear_bob = -math.sin(t * 36.0) * 2.5 + 6.0
            target_hx = 40.0 * self.direction
            target_hy = -16.0
            target_ear_sp = 24.0
            target_tail_sc = 1.5
        elif st == "land_splat_pancake":
            if getattr(self, "lab_locked_state", None) is not None:
                rec = 0.45 + 0.50 * ((math.sin(t * 3.2) + 1.0) * 0.5)
            else:
                rec = max(0.0, min(1.0, safe_timer / 1.15))
            target_sx = 1.18 + 0.46 * rec
            target_sy = 0.86 - 0.36 * rec
            target_bob, target_rear_bob = 14.0 * rec, 14.0 * rec
            target_hx, target_hy = 28.0 * self.direction, -12.0 + 8.0 * rec
            target_tongue_ext = 1.45
        elif st == "land_ninja_slide":
            target_sx, target_sy = 1.44, 0.62
            target_bob, target_rear_bob = 14.0, 10.0
            target_tilt = -8.0 * self.direction
            target_hx, target_hy = 36.0 * self.direction, -10.0
            target_ear_sp = 20.0
        elif st in ("land_tiptoe_grace", "land_gymnast_salute"):
            target_sx, target_sy = 0.88, 1.22
            target_bob, target_rear_bob = -10.0, -8.0
            target_hx, target_hy = 24.0 * self.direction, -38.0
            target_neck = 10.0
            target_leg_ext = 1.38
        elif st in ("land_butt_bounce", "land_pudding_jiggle", "land_spring_bounce", "groom_fluffy_shake"):
            b_w = math.sin(t * 22.0) * safe_timer
            target_sx = 1.22 + b_w * 0.16
            target_sy = 0.82 - b_w * 0.14
            target_bob = 4.0 - abs(b_w) * 9.0
            target_rear_bob = 8.0 - abs(b_w) * 12.0
            target_hx, target_hy = 24.0 * self.direction, -26.0 - abs(b_w) * 5.0
            if st == "groom_fluffy_shake":
                target_hrot = math.sin(t * 32.0) * 16.0
        elif st == "land_spin_pose":
            target_sx, target_sy = 0.90, 1.16
            target_bob, target_rear_bob = -6.0, 8.0
            target_hx, target_hy = 22.0 * self.direction, -38.0
            target_hrot = math.sin(t * 18.0) * 14.0
            target_tail_sc = 1.35
        elif st == "feather_high_swat":
            sway = math.sin(t * 16.0) * 3.0
            target_sx, target_sy = 0.78, 1.36
            target_bob, target_rear_bob = -16.0, 10.0
            target_neck = 14.0
            target_hx = (16.0 + sway) * self.direction
            target_hy = -50.0
            target_hrot = -24.0 * self.direction
            target_leg_ext = 1.38
            target_pupil = 1.42
        elif st in ("feather_stalk_wiggle", "laser_stalk_freeze"):
            target_sx, target_sy = 1.34, 0.66
            target_bob = 12.0
            target_rear_bob = 4.0 + (0.0 if st == "laser_stalk_freeze" else math.sin(t * 32.0) * 5.0)
            target_hx = 34.0 * self.direction
            target_hy = -22.0
            target_hrot = -22.0 * self.direction
            target_pupil = 1.45
        elif st in ("feather_leap_grab", "jump_wave_two_paws", "jump_rocket_launch", "jump_cheerleader_pom", "stretch_sky_reach", "scratch_stretch_tiptoe"):
            target_sx, target_sy = 0.80, 1.34
            target_tilt = -12.0 * self.direction if st in ("feather_leap_grab", "jump_rocket_launch") else 0.0
            target_hx, target_hy = 20.0 * self.direction, -44.0
            target_hrot = -18.0 * self.direction
            target_leg_ext = 1.40
        elif st in ("fall_parachute", "fall_skydiver", "fall_feather_float", "fall_cat_twist", "jump_all_four_spread", "jump_starfish_soar", "jump_windmill_flail", "jump_split_kick", "jump_double_paw_clap"):
            target_sx, target_sy = (1.36, 0.76) if st != "fall_cat_twist" else (1.06, 0.96)
            target_tilt = math.sin(t * 8.0) * 14.0
            target_leg_ext = 1.38
        elif st == "fall_bullet_dive":
            target_sx, target_sy = 0.74, 1.42
            target_tilt = 28.0 * self.direction
            target_hx, target_hy = 28.0 * self.direction, -10.0
        elif st in ("high_jump", "ultra_jump", "super_jump", "jump_tail_helicopter", "jump_crescent_arch", "jump_frog_leap_high"):
            target_sx, target_sy = 0.78, 1.36
            target_tilt = max(-38.0, min(38.0, vy * 0.028 * self.direction))
            target_hx, target_hy = 26.0 * self.direction, -40.0
            target_neck, target_leg_ext = 12.0, 1.38
        elif st in ("jump_evasive_vault", "jump_arc_graceful", "jump_frog_bound", "jump_bunny_hop_paws", "jump_running_air_kick", "jump_superman_fly", "jump_tuck_cannonball", "jump_flutter_kick", "pouncing", "pounce_catch", "shadow_hunt_pounce"):
            target_sx, target_sy = (1.42, 0.68) if st == "jump_superman_fly" else ((1.02, 0.98) if st == "jump_tuck_cannonball" else (1.28, 0.80))
            target_tilt = max(-26.0, min(26.0, vy * 0.028 * self.direction))
            target_hx, target_hy = 34.0 * self.direction, -22.0
            target_leg_ext = 1.30
        elif st == "land_superhero":
            target_sx, target_sy = 1.52, 0.54
            target_bob, target_rear_bob = 15.0, 14.0
            target_hx, target_hy = 28.0 * self.direction, -12.0
        elif st in ("patty_cake", "social_bap_duel"):
            target_sx, target_sy = 0.88, 1.15
            target_bob = -5.0 + math.sin(t * 14.0) * 2.5
            target_rear_bob = 8.0
            target_hx = 20.0 * self.direction
            target_hy = -34.0
            target_hrot = math.sin(t * 14.0) * 5.0
            target_leg_ext = 1.32
        elif st in EAT_FAMILY:
            chomp_f = 22.0 if st in ("eat_greedy_gobble", "eat_cheek_stuff_hamster") else 14.0
            target_sx, target_sy = 1.08, 0.90
            target_bob = 6.0
            target_hx = 34.0 * self.direction
            target_hy = -8.0 + abs(math.sin(t * chomp_f)) * 5.5
            target_hrot = math.sin(t * chomp_f) * 9.0 * self.direction
            if st in ("eat_happy_tail_wag", "eat_tail_helicop_feast"):
                target_tail_sc = 1.45
        elif st in DRINK_FAMILY:
            lap_f = 22.0 if st in ("drink_rapid_lap", "drink_messy_splash") else 14.0
            target_sx, target_sy = 1.12, 0.86
            target_bob, target_rear_bob = 8.0, -2.0
            target_neck = 8.0
            target_hx = 36.0 * self.direction
            target_hy = -6.0 + math.sin(t * lap_f) * 3.0
            target_hrot = 14.0 * self.direction
            target_tongue_ext = 1.50
            target_eye = 0.20
        elif st in WALK_FAMILY or st in ("carrying", "carrying_trash", "seeking_icon", "carrying_icon", "seeking_social", "play_victory_prance"):
            freq = 16.0 if st in ("walk_excited_scurry", "walk_ninja_tiptoe_fast") else (6.5 if st in ("walking_sneaky", "walk_tiptoe", "walk_sniff_trail", "walk_low_panther", "perch_balance_walk", "walk_stealth_wiggle") else 11.0)
            amp = 3.0 if st in ("walking_sneaky", "walk_tiptoe", "perch_balance_walk") else (8.0 if st in ("walk_happy_skip", "walk_sideways_hop", "walk_zig_zag_play") else 5.0)
            target_bob = -abs(math.sin(t * freq)) * amp
            target_rear_bob = -abs(math.cos(t * freq)) * amp + (math.sin(t * 22.0) * 5.5 if st in ("walk_stealth_wiggle", "walk_swag_hip_swing") else 0.0)
            target_sx = 1.26 if st in ("walking_sneaky", "walk_sniff_trail", "walk_low_panther", "walk_stealth_wiggle", "walk_lazy_drag") else 1.06
            target_sy = 0.74 if st in ("walking_sneaky", "walk_sniff_trail", "walk_low_panther", "walk_stealth_wiggle", "walk_lazy_drag") else 0.92
            target_hy = -14.0 if st in ("walk_sniff_trail", "walk_low_panther", "walk_sniff_zigzag") else -25.0 + math.sin(t * freq) * 2.5
            target_hrot = math.sin(t * freq * 0.5) * v_tilt_bias
        elif st in STRETCH_FAMILY:
            target_sx, target_sy = 1.42, 0.70
            target_bob = -6.0 if st == "stretch_cobra_pose" else 12.0
            target_rear_bob = 12.0 if st in ("stretch_big_arch", "stretch_cobra_pose") else -12.0
            target_hx, target_hy = 38.0 * self.direction, -12.0
            if st == "stretch_twist_yawn":
                target_hrot = -18.0 * self.direction
                target_eye = 0.05
            target_leg_ext = 1.38
        elif st in ("super_jump_prep", "high_jump_prep", "ultra_jump_prep", "pounce_prep", "play_wiggle_warmup", "play_pounce_feint", "play_shadow_pounce"):
            target_sx, target_sy = 1.32, 0.66
            target_bob = 13.0
            target_rear_bob = 6.0 + math.sin(t * 28.0) * 4.0
            target_hx, target_hy = 34.0 * self.direction, -10.0
            target_pupil, target_leg_ext = 1.42, 0.68
        elif st in SPLOOT_FAMILY:
            wob_s = math.sin(t * v_freq) * 2.5
            target_sx = 1.42 + (v_seed % 5) * 0.02
            target_sy = 0.62 - (v_seed % 4) * 0.015
            target_bob = (4.0 if st == "sploot_seal_pose" else 14.0) + wob_s * 0.4
            target_rear_bob = 14.0 - wob_s * 0.4
            target_hx = (26.0 + (v_seed % 7)) * self.direction
            target_hy = (-26.0 if st == "sploot_seal_pose" else -10.0) + wob_s * 0.5
            target_hrot = v_tilt_bias * math.sin(t * 2.5)
            target_ear_sp = v_ear_bias
            target_leg_ext = 1.32
            target_eye = 0.35 if st == "sploot_sun_nap" else 0.75
        elif st in LOAF_FAMILY:
            vib = math.sin(t * 32.0) * 0.8 if st == "loaf_purr_vibrate" else (math.sin(t * 6.0) * 4.0 if st in ("loaf_hover_levitate", "loaf_rocking_horse", "loaf_boat_sway") else math.sin(t * v_freq) * 1.5)
            target_sx = 1.20 + (v_seed % 5) * 0.02
            target_sy = 0.78 - (v_seed % 4) * 0.015
            target_bob, target_rear_bob = 12.0 + vib, 12.0 - (vib if st == "loaf_rocking_horse" else -vib)
            target_hx = (14.0 if st in ("loaf_head_tuck_sleep", "loaf_tuck_chin_sleepy", "loaf_croissant_curve") else 24.0) * self.direction
            target_hy = (-8.0 if st in ("loaf_chin_rest", "loaf_head_tuck_sleep", "loaf_tuck_chin_sleepy") else -14.0)
            target_hrot = (16.0 * self.direction) if st in ("loaf_curious_tilt", "loaf_croissant_curve") else v_tilt_bias
            target_ear_sp = v_ear_bias
            target_eye = 0.15 if st in ("loaf_purr_toast", "loaf_zen_cozy", "loaf_tucked", "loaf_half_asleep", "loaf_head_tuck_sleep", "loaf_tuck_chin_sleepy", "perch_loaf_cloud", "loaf_cozy_cloud", "loaf_sleepy_purr") else 0.75
        elif st in SLEEP_FAMILY or st in BED_FAMILY or st in SUN_FAMILY or st in ("social_cuddle_nap", "box_sleep_cozy", "roomba_sleepy_loaf"):
            is_curled = st in ("sleeping_curled", "sleep_crescent", "sleep_donut_tight", "social_cuddle_nap", "sleep_moon_curl", "sleep_purr_ball", "sleep_shrimp_curl", "sleep_hug_tail", "sleep_curled_tight_ball")
            breath = math.sin(t * (5.0 if st == "sleep_snore_belly_heave" else 2.2)) * (0.06 if st == "sleep_snore_belly_heave" else 0.025)
            target_sx, target_sy = (1.16 if is_curled else 1.28) + breath, 0.72 - breath * 0.5
            target_bob, target_rear_bob = 13.0, 13.0
            target_hx = (10.0 if st in ("sleep_shrimp_curl", "sleep_curled_tight_ball") else (14.0 if is_curled else 24.0)) * self.direction
            target_hy = (-2.0 if st == "sleep_head_hang" else -8.0)
            target_hrot = (26.0 * self.direction) if st in ("sleep_head_hang", "sleep_shrimp_curl") else v_tilt_bias * 0.5
            target_eye = 0.25 if st == "sleep_half_open_eye" else 0.0
        elif st in GROOM_FAMILY or st in MUTUAL_GROOM_STATES:
            target_sx, target_sy = 0.92, 1.10
            target_bob, target_rear_bob = 2.0, 6.0
            if st in ("groom_tail_base", "groom_tail_hug_lick", "groom_ankle_bite", "groom_hind_toe_spread"):
                target_hx = -6.0 * self.direction
                target_hy = -16.0 + math.sin(t * 14.0) * 3.5
                target_hrot = 26.0 * self.direction
            elif st in MUTUAL_GROOM_STATES:
                target_neck = 9.0
                target_hx = 26.0 * self.direction
                target_hy = (-28.0 if st in ("mutual_groom_head_top", "mutual_groom_forehead_kiss") else -22.0) + math.sin(t * 12.0) * 3.5
                target_hrot = (8.0 + math.sin(t * 12.0) * 7.0) * self.direction
                target_tongue_ext = 1.45
            else:
                target_hx = (18.0 + (v_seed % 8)) * self.direction
                target_hy = (-36.0 if st == "groom_neck_stretch_lick" else -18.0) + math.sin(t * (11.0 + (v_seed % 6))) * 3.5
                target_hrot = (-20.0 if st == "groom_neck_stretch_lick" else (14.0 + (v_seed % 10))) * self.direction
            target_eye = 0.12
        elif st in DANCE_FAMILY:
            beat = math.sin(t * 12.0)
            sway = math.cos(t * 6.0)
            target_sx = 0.86 + abs(beat) * 0.08
            target_sy = 1.20 - abs(beat) * 0.08
            target_bob = -8.0 + abs(beat) * 6.0
            target_rear_bob = 8.0
            target_tilt = sway * 10.0
            target_hx = (12.0 + sway * 10.0) * self.direction
            target_hy = -38.0 + (abs(beat) * 12.0 if st == "dance_headbang_rock" else abs(beat) * 4.0)
            target_hrot = sway * 16.0
        else:
            sway_d = math.sin(t * v_freq) * (7.0 if st in ("sit_dreamy_sway", "sit_peek_side_lean") else 2.5)
            vib_s = math.sin(t * 30.0) * 1.2 if st in ("sit_proud_vibrato", "happy_quiver", "beg_tail_wrap_quiver") else 0.0
            target_sx = 0.82 if st == "sit_neck_crane" else (1.14 if st == "sit_shoulder_shrug" else 0.88 + (v_seed % 4) * 0.02)
            target_sy = 1.28 if st == "sit_neck_crane" else (0.86 if st == "sit_shoulder_shrug" else 1.14 - (v_seed % 4) * 0.02)
            target_bob = (-6.0 if st != "sit_shoulder_shrug" else 4.0) + vib_s + math.sin(t * v_freq) * 1.8
            target_rear_bob = 8.0
            target_neck = 14.0 if st in ("sit_neck_crane", "sit_royal_posture") else ((v_seed % 4) * 2.0)
            target_hx = (28.0 if st in ("perch_eagle_watch", "sit_neck_crane", "sit_peek_side_lean") else (16.0 + (v_seed % 7))) * self.direction
            target_hy = (-48.0 if st == "sit_neck_crane" else (-22.0 if st == "sit_shoulder_shrug" else -35.0 - (v_seed % 6))) + math.sin(t * v_freq) * 1.5
            target_hrot = (22.0 * self.direction if st in ("beg_head_tilt_blink", "head_tilt") else sway_d + v_tilt_bias)
            target_ear_sp = 22.0 if st == "sit_ear_airplane" else v_ear_bias
            if st == "sit_yawn_stretch_paw":
                target_eye = 0.05
                target_tongue_ext = 1.35
            elif st == "sit_zen_meditate":
                target_eye = 0.0

        if self.is_petted:
            target_eye = 0.0
            target_sy *= 0.92
            target_sx *= 1.06

        speed = (8.5 + 4.0 * self.state_blend) * dt
        self.stretch_x = lerp(self.stretch_x, target_sx, speed)
        self.stretch_y = lerp(self.stretch_y, target_sy, speed)
        self.bob_y = lerp(self.bob_y, target_bob, speed)
        self.rear_bob_y = lerp(self.rear_bob_y, target_rear_bob, speed)
        self.body_tilt = lerp(self.body_tilt, target_tilt, speed * 1.3)
        self.head_off_x = lerp(self.head_off_x, target_hx, speed * 1.25)
        self.head_off_y = lerp(self.head_off_y, target_hy, speed * 1.25)
        self.head_rot = lerp(self.head_rot, target_hrot, speed)
        self.eye_open = lerp(self.eye_open, target_eye, speed * 2.0)
        self.pupil_scale = lerp(self.pupil_scale, target_pupil, speed * 1.6)
        self.neck_ext = lerp(self.neck_ext, target_neck, speed * 1.3)
        self.ear_scale_y = lerp(self.ear_scale_y, target_ear_sy, speed * 1.4)
        self.ear_spread = lerp(self.ear_spread, target_ear_sp, speed * 1.4)
        self.leg_ext = lerp(self.leg_ext, target_leg_ext, speed * 1.3)
        self.tongue_ext = lerp(self.tongue_ext, target_tongue_ext, speed * 1.5)
        self.tail_scale = lerp(self.tail_scale, target_tail_sc, speed * 1.2)

    def contains_point(self, px, py):
        cx, cy = self.soft_body.center_body.position
        return math.hypot(px - cx, py - cy) < 62

    def draw(self, painter, mouse_pos):
        cx, cy = self.soft_body.center_body.position
        if math.isnan(cx) or math.isnan(cy):
            return
        painter.save()
        try:
            for img in self.afterimages:
                painter.save()
                try:
                    painter.setOpacity(max(0.0, min(1.0, img["life"] * 1.2)))
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QBrush(QColor(self.breed["body"])))
                    painter.drawEllipse(QPointF(img["x"], img["y"]), 34, 22)
                finally:
                    painter.restore()

            if self.standing_on_cat is None and self.current_container is None:
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor(0, 0, 0, 42)))
                painter.drawEllipse(QPointF(cx, cy + 31), 38 * self.stretch_x, 7)

            painter.save()
            try:
                painter.translate(cx, cy)
                painter.rotate(self.body_tilt)
                painter.translate(-cx, -cy)

                front_tail_states = (
                    "sitting_tail_wrap", "sit_tail_curl", "sit_happy_tail_coil",
                    "sit_tail_mustache", "sit_tail_hug_paws", "sit_tail_tip_curious_watch",
                    "beg_tail_wrap_quiver", "groom_tail_tip", "groom_tail_base",
                    "groom_tail_hug_lick", "groom_tail_chase_lick", "groom_tail_tip_nibble",
                    "sleep_crescent", "sleep_donut_tight", "sleep_moon_curl",
                    "sleep_tail_pillow", "sleep_shrimp_curl", "sleep_hug_tail",
                    "sleep_curled_tight_ball", "sleep_tail_nose_cover",
                    "social_tail_slap", "social_tail_intertwine", "perch_tail_dangle"
                )
                if self.fsm.state not in front_tail_states:
                    self.draw_tail(painter, cx, cy)
                self.draw_legs(painter, cx, cy, back_layer=True)
                self.draw_liquid_body(painter, cx, cy)
                self.draw_legs(painter, cx, cy, back_layer=False)
                if self.fsm.state in front_tail_states:
                    self.draw_tail(painter, cx, cy)
                self.draw_head(painter, cx, cy, mouse_pos)
            finally:
                painter.restore()

            self.draw_particles(painter, cx, cy)
        except Exception:
            pass
        finally:
            painter.restore()

    def draw_liquid_body(self, painter, cx, cy):
        st = self.fsm.state
        if st in ("shadow_hunt_stalk", "shadow_hunt_pounce"):
            painter.save()
            bug_x = cx + (48.0 + math.sin(self.anim_time * 18.0) * 8.0) * self.direction
            bug_y = cy + 28.0
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(15, 23, 42, 180)))
            painter.drawEllipse(QPointF(bug_x, bug_y), 6.5, 4.0)
            painter.setBrush(QBrush(QColor(56, 189, 248, 160)))
            painter.drawEllipse(QPointF(bug_x, bug_y - 1), 3.0, 2.0)
            painter.restore()

        if st == "screen_glass_tap":
            painter.save()
            rip_r = 12.0 + ((self.anim_time * 28.0) % 22.0)
            painter.setPen(QPen(QColor(56, 189, 248, 155), 2.2))
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(QPointF(cx + 22 * self.direction, cy - 18), rip_r, rip_r)
            painter.restore()

        if st in BOX_FAMILY:
            if st == "box_paw_ambush":
                painter.save()
                c_paw = QColor(self.breed["belly"] if self.breed["pattern"] != "solid" else self.breed["body"])
                painter.setBrush(QBrush(c_paw))
                painter.setPen(QPen(QColor(self.breed["stroke"]), 4.0))
                reach = abs(math.sin(self.anim_time * 16.0)) * 22.0
                painter.drawRoundedRect(QRectF(cx + (20 + reach) * self.direction - 8, cy - 16, 22, 11), 5, 5)
                painter.restore()
            return

        if st == "rummage_trash":
            painter.save()
            bx = cx + math.sin(self.anim_time * 18.0) * 5.0
            by = cy - 18
            painter.setBrush(QBrush(QColor(self.breed["body"])))
            painter.setPen(QPen(QColor(self.breed["stroke"]), 5.0))
            painter.drawEllipse(QPointF(bx, by), 26, 22)
            for lx_off in (-16, 16):
                kick = math.sin(self.anim_time * 22.0 + lx_off) * 7.0
                painter.drawRoundedRect(QRectF(bx + lx_off - 6, by - 20 + kick * 0.5, 12, 18), 6, 6)
            painter.restore()
            return

        if st in GLASS_FAMILY:
            painter.save()
            liquid_path = QPainterPath()
            wave_spd = 12.0 if st == "glass_liquid_swirl" else 4.0
            wave_amp = 5.5 if st == "glass_liquid_swirl" else 2.5
            wave = math.sin(self.anim_time * wave_spd) * wave_amp
            liquid_path.moveTo(cx - 33, cy - 16 + wave)
            liquid_path.quadTo(cx, cy - 24 - wave, cx + 33, cy - 16 + wave)
            liquid_path.lineTo(cx + 26, cy + 32)
            liquid_path.quadTo(cx, cy + 40, cx - 26, cy + 32)
            liquid_path.closeSubpath()
            painter.setBrush(QBrush(QColor(self.breed["body"])))
            painter.setPen(QPen(QColor(self.breed["stroke"]), 4.5))
            painter.drawPath(liquid_path)
            painter.restore()
            return

        sc_x = getattr(self.soft_body, "smooth_scale_x", self.soft_body.target_scale_x)
        sc_y = getattr(self.soft_body, "smooth_scale_y", self.soft_body.target_scale_y)
        rx = 38.0 * self.stretch_x * (sc_x / 1.15)
        ry = 28.0 * self.stretch_y * (sc_y / 0.88)
        ground_drop = max(0.0, (27.0 - ry) * 0.65) if st not in AIR_STATES else 0.0

        pts = []
        num = len(self.soft_body.nodes)
        for i, b in enumerate(self.soft_body.nodes):
            angle = (2 * math.pi * i) / num
            cos_a = math.cos(angle)
            local_bob = (self.bob_y if (cos_a * self.direction) >= 0 else self.rear_bob_y) + ground_drop
            ideal_x = cx + rx * cos_a
            ideal_y = cy + local_bob + ry * math.sin(angle)
            node_dx = (b.position.x - cx) * (rx / 30.0)
            node_dy = (b.position.y - cy) * (ry / 25.0)
            pts.append(QPointF(lerp(ideal_x, cx + node_dx, 0.20), lerp(ideal_y, cy + local_bob + node_dy, 0.20)))

        path = QPainterPath()
        start_mid = QPointF((pts[0].x() + pts[-1].x()) / 2, (pts[0].y() + pts[-1].y()) / 2)
        path.moveTo(start_mid)
        for i in range(num):
            p1 = pts[i]
            p2 = pts[(i + 1) % num]
            path.quadTo(p1, QPointF((p1.x() + p2.x()) / 2, (p1.y() + p2.y()) / 2))
        path.closeSubpath()

        painter.save()
        painter.setBrush(QBrush(QColor(self.breed["body"])))
        painter.setPen(Qt.NoPen)
        painter.drawPath(path)

        painter.setClipPath(path)
        by = cy + (self.bob_y + self.rear_bob_y) * 0.5 + ground_drop
        belly_up = st in ("rolling", "play_roll_cozy", "sleeping_belly_up", "belly_up_snore", "sleep_upside_down_twist", "sploot_belly_cooler", "bed_belly_sprawl", "sun_bask_stretch_roll", "sun_bask_belly_toast")
        if self.breed["pattern"] not in ("solid",):
            painter.setBrush(QBrush(QColor(self.breed["belly"])))
            belly_y = by - ry * 0.20 if belly_up else by + ry * 0.55
            painter.drawEllipse(QPointF(cx, belly_y), rx * 0.82, ry * 0.65)

        p_col = QColor(self.breed.get("pCol", "#222222"))
        painter.setBrush(QBrush(p_col))
        if self.breed["pattern"] in ("cow", "calico"):
            patch_y = by + ry * 0.35 if belly_up else by - ry * 0.4
            painter.drawEllipse(QPointF(cx - 12 * self.direction, patch_y), 18, 15)
            if self.breed["pattern"] == "calico":
                painter.setBrush(QBrush(QColor("#222831")))
                painter.drawEllipse(QPointF(cx + 10 * self.direction, by - ry * 0.1), 14, 14)
        elif self.breed["pattern"] == "stripes":
            painter.setPen(QPen(p_col, 5.5, Qt.SolidLine, Qt.RoundCap))
            for offset in (-14, 0, 14):
                painter.drawLine(QPointF(cx + offset, by - ry), QPointF(cx + offset, by - ry * 0.2))
        elif self.breed["pattern"] == "leopard":
            for offset in (-15, 0, 15):
                painter.drawEllipse(QPointF(cx + offset, by - 5), 5, 4)
        painter.restore()

        painter.setPen(QPen(QColor(self.breed["stroke"]), 5.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path)

        if st in ("paw_tuck_loaf", "loaf_purr_toast", "loaf_chin_rest", "loaf_warm_muffin", "sleep_paw_pillow", "perch_loaf_cloud", "loaf_cozy_cloud", "loaf_wink_toast", "bed_knead_snuggle", "sleep_paw_twitch_dream"):
            painter.save()
            painter.setBrush(QBrush(QColor(self.breed["belly"])))
            painter.setPen(QPen(QColor(self.breed["stroke"]), 3.5))
            knead_dy = math.sin(self.anim_time * 16.0) * 3.5 if st in ("bed_knead_snuggle", "sleep_paw_twitch_dream") else 0.0
            painter.drawEllipse(QPointF(cx + 18 * self.direction, by + ry * 0.65 + knead_dy), 8, 5)
            painter.drawEllipse(QPointF(cx + 28 * self.direction, by + ry * 0.65 - knead_dy), 8, 5)
            painter.restore()
        elif belly_up:
            painter.save()
            c_paw = QColor(self.breed["belly"] if self.breed["pattern"] != "solid" else self.breed["body"])
            painter.setBrush(QBrush(c_paw))
            painter.setPen(QPen(QColor(self.breed["stroke"]), 4.0))
            for px_off in (-16, 10):
                painter.drawRoundedRect(QRectF(cx + px_off * self.direction - 7, by - 7, 14, 11), 5, 5)
            painter.restore()

    def draw_legs(self, painter, cx, cy, back_layer=False):
        st = self.fsm.state
        hidden_leg_states = (
            set(SLEEP_FAMILY) | set(LOAF_FAMILY) | set(BOX_FAMILY) | set(GLASS_FAMILY) | {
                "rolling", "play_roll_cozy", "on_bed", "bed_knead_snuggle", "bed_pillow_hug",
                "melting", "liquid_puddle", "sploot_melted_cheese", "sploot_belly_cooler",
                "sploot_flat_pancake", "riding_roomba", "roomba_dj_spin", "roomba_sleepy_loaf",
                "rummage_trash", "social_cuddle_nap"
            }
        ) - {"sleep_running_dream", "sleep_shrimp_curl", "sleep_hug_tail", "bed_dream_bicycle"}
        if st in hidden_leg_states:
            return
        t = self.anim_time
        ext = getattr(self, "leg_ext", 1.0)
        c_body = QColor(self.breed["pCol"] if self.breed["pattern"] == "points" else self.breed["body"])
        if back_layer:
            c_body = c_body.darker(115)

        painter.save()
        painter.setBrush(QBrush(c_body))
        painter.setPen(QPen(QColor(self.breed["stroke"]), 5.0, Qt.SolidLine, Qt.RoundCap))

        if st in ("patty_cake", "social_bap_duel"):
            rx = cx - 14 * self.direction
            painter.drawRoundedRect(QRectF(rx - 10, cy + 19, 20, 12), 6, 6)
            phase = 0.0 if not back_layer else math.pi
            spd = 20.0 if st == "social_bap_duel" else 15.0
            reach_x = math.sin(t * spd + phase) * 15.0
            reach_y = math.cos(t * spd + phase) * 9.0
            fx = cx + (30 + reach_x) * self.direction
            fy = cy - 9 + reach_y
            painter.save()
            painter.translate(fx, fy)
            painter.rotate((-14 + reach_y * 1.5) * self.direction)
            painter.drawRoundedRect(QRectF(-16, -6, 32 * ext, 12), 6, 6)
            if not back_layer:
                painter.setBrush(QBrush(QColor("#fda4af")))
                painter.drawEllipse(QPointF(12 * ext * self.direction, 0), 4.0, 4.0)
            painter.restore()
            painter.restore()
            return

        if st in ("dancing", "sync_dance", "sombrero_spin", "dance_headbang_rock", "dance_shuffle_step", "dance_tail_conductor"):
            clk = time.perf_counter() if st == "sync_dance" else t
            step_y = max(0.0, math.sin(clk * 13.0 + (0 if back_layer else math.pi))) * -8.0
            rx = cx + (-12 if back_layer else 12)
            ry = cy + 14 + step_y
            painter.drawRoundedRect(QRectF(rx - 7.5, ry - 2, 15, 20), 7.5, 7.5)
            wave_ang = math.sin(clk * 13.0 + (0.6 if back_layer else 0.0)) * 36.0 - 115.0
            fx = cx + (-20 if back_layer else 20)
            fy = cy - 15
            painter.save()
            painter.translate(fx, fy)
            painter.rotate(wave_ang if not back_layer else -wave_ang)
            painter.drawRoundedRect(QRectF(-6.5, -4, 13, 24), 6.5, 6.5)
            if not back_layer:
                painter.setBrush(QBrush(QColor("#fda4af")))
                painter.drawEllipse(QPointF(0, 16), 3.6, 3.6)
            painter.restore()
            painter.restore()
            return

        if st in ("breakdance", "dance_moonwalk_spin"):
            for ox in (-18, 18):
                kick = math.sin(t * 20.0 + ox + (0 if back_layer else 2.0)) * 12.0
                lx = cx + ox * self.direction
                ly = cy - 20 + kick * 0.6
                painter.drawRoundedRect(QRectF(lx - 7, ly - 8, 14, 21), 7, 7)
            painter.restore()
            return

        if st in ("shadow_box", "screen_glass_tap"):
            rx = cx - 16 * self.direction
            painter.drawRoundedRect(QRectF(rx - 8, cy + 15, 16, 18), 7.5, 7.5)
            jab = max(0.0, math.sin(t * 24.0 + (0 if back_layer else math.pi))) * 22.0 * ext
            fx = cx + (22 + jab) * self.direction
            fy = cy - 12 + (4 if back_layer else -4)
            painter.drawRoundedRect(QRectF(fx - 8, fy - 6, 19 * ext, 13), 6.5, 6.5)
            if not back_layer:
                painter.setBrush(QBrush(QColor("#fda4af")))
                painter.drawEllipse(QPointF(fx + 6 * self.direction, fy), 3.6, 3.6)
            painter.restore()
            return

        if st in ("ear_scratch", "groom_ear_deep_clean"):
            fx = cx + 12 * self.direction
            painter.drawRoundedRect(QRectF(fx - 7, cy + 12, 14, 20), 7, 7)
            if back_layer:
                rx = cx - 14 * self.direction
                painter.drawRoundedRect(QRectF(rx - 10, cy + 20, 20, 12), 6, 6)
            else:
                kick = math.sin(t * 28.0) * 16.0
                painter.save()
                painter.translate(cx + 8 * self.direction, cy - 6)
                painter.rotate((-55 + kick) * self.direction)
                painter.drawRoundedRect(QRectF(-7, -16, 14, 24), 7, 7)
                painter.setBrush(QBrush(QColor("#fda4af")))
                painter.drawEllipse(QPointF(0, -12), 3.6, 3.6)
                painter.restore()
            painter.restore()
            return

        if st in CLIMB_FAMILY:
            climb_shift = math.sin(t * 18.0 + (0 if back_layer else math.pi)) * 11.0
            side = -1 if back_layer else 1
            fx = cx + side * 26
            fy = cy - 14 + climb_shift
            bx = cx + side * 24
            by = cy + 14 - climb_shift
            painter.drawRoundedRect(QRectF(fx - 8, fy - 7, 16, 18), 7, 7)
            painter.drawRoundedRect(QRectF(bx - 8, by - 7, 16, 18), 7, 7)
            painter.restore()
            return

        if st in ("groom_hind_leg", "groom_hind_toe_spread", "groom_ankle_bite"):
            fx = cx + 12 * self.direction
            painter.drawRoundedRect(QRectF(fx - 7, cy + 12, 14, 20), 7, 7)
            if not back_layer:
                painter.save()
                painter.translate(cx - 10 * self.direction, cy + 8)
                painter.rotate(-122 * self.direction)
                painter.drawRoundedRect(QRectF(-7, -4, 14, 30 * ext), 7, 7)
                painter.setBrush(QBrush(QColor("#fda4af")))
                painter.drawEllipse(QPointF(0, 22 * ext), 4.0, 4.0)
                painter.restore()
            painter.restore()
            return

        if st in ("belly_groom", "groom_belly_twist", "groom_rapid_chest", "groom_chest_fluff"):
            fx = cx + 10 * self.direction
            painter.drawRoundedRect(QRectF(fx - 7, cy + 12, 14, 20), 7, 7)
            if not back_layer:
                painter.save()
                painter.translate(cx - 6 * self.direction, cy + 6)
                painter.rotate(-45 * self.direction)
                painter.drawRoundedRect(QRectF(-7, -16, 14, 24), 7, 7)
                painter.restore()
            painter.restore()
            return

        if st in ("kneading", "sit_knead_floor"):
            for ox in (-18, 18):
                lift = max(0.0, math.sin(t * 8.0 + (0 if back_layer else math.pi))) * -11.0 if ox > 0 else 0.0
                lx = cx + ox * self.direction
                ly = cy + 14 + lift
                painter.drawRoundedRect(QRectF(lx - 7.5, ly - 2, 15, 19), 7.5, 7.5)
            painter.restore()
            return

        if st in ("bunny_kick", "sploot_back_kick_idle", "stretch_hind_leg_shake"):
            fx = cx + 16 * self.direction
            painter.drawRoundedRect(QRectF(fx - 7, cy + 14, 14, 18), 7, 7)
            kick = math.sin(t * 24.0 + (0 if back_layer else math.pi)) * 14.0
            rx = cx - (22 + kick * 0.5) * self.direction
            ry = cy + 14 + kick * 0.25
            painter.drawRoundedRect(QRectF(rx - 10, ry - 6, 24, 12), 6, 6)
            painter.restore()
            return

        if st in ("pounce_catch", "jump_double_paw_clap", "shadow_hunt_pounce"):
            rx = cx - 22 * self.direction
            painter.drawRoundedRect(QRectF(rx - 7, cy + 12, 14, 20), 7, 7)
            clap = math.sin(t * 20.0) * 6.0
            fx = cx + 34 * self.direction
            fy = cy - 4 + (clap if back_layer else -clap)
            painter.save()
            painter.translate(fx, fy)
            painter.rotate(-62 * self.direction)
            painter.drawRoundedRect(QRectF(-7, -4, 14, 26 * ext), 7, 7)
            if not back_layer:
                painter.setBrush(QBrush(QColor("#fda4af")))
                painter.drawEllipse(QPointF(0, 18 * ext), 4.0, 4.0)
            painter.restore()
            painter.restore()
            return

        if st in ("jump_superman_fly", "jump_rocket_launch"):
            painter.save()
            painter.translate(cx - 24 * self.direction, cy + 12)
            painter.rotate(68 * self.direction)
            painter.drawRoundedRect(QRectF(-6.5, -2, 13, 24 * ext), 6.5, 6.5)
            painter.restore()
            painter.save()
            painter.translate(cx + 28 * self.direction, cy - 8)
            painter.rotate(-82 * self.direction)
            painter.drawRoundedRect(QRectF(-6.5, -2, 13, 26 * ext), 6.5, 6.5)
            if not back_layer:
                painter.setBrush(QBrush(QColor("#fda4af")))
                painter.drawEllipse(QPointF(0, 20 * ext), 3.6, 3.6)
            painter.restore()
            painter.restore()
            return

        if st == "jump_tuck_cannonball":
            for ox in (-12, 14):
                painter.drawEllipse(QPointF(cx + ox * self.direction, cy + 10), 9, 8)
            painter.restore()
            return

        if st == "jump_split_kick":
            for ox, ang in [(-24, 84), (24, -84)]:
                painter.save()
                painter.translate(cx + ox * self.direction, cy + 8)
                painter.rotate(ang * self.direction)
                painter.drawRoundedRect(QRectF(-7, -2, 14, 26 * ext), 7, 7)
                painter.restore()
            painter.restore()
            return

        if st in ("jump_cheerleader_pom", "land_gymnast_salute", "dance_disco_point", "roomba_surf_balance"):
            rx = cx - 14 * self.direction
            painter.drawRoundedRect(QRectF(rx - 7.5, cy + 12, 15, 20), 7.5, 7.5)
            for side_ang in (-135, -45):
                if back_layer and side_ang == -45:
                    continue
                if not back_layer and side_ang == -135 and st == "dance_disco_point":
                    side_ang = 35
                painter.save()
                painter.translate(cx + 16 * self.direction, cy - 18)
                painter.rotate(side_ang * self.direction)
                painter.drawRoundedRect(QRectF(-6.5, -4, 13, 25 * ext), 6.5, 6.5)
                if not back_layer:
                    painter.setBrush(QBrush(QColor("#fda4af")))
                    painter.drawEllipse(QPointF(0, 18 * ext), 3.6, 3.6)
                    painter.setBrush(QBrush(c_body))
                painter.restore()
            painter.restore()
            return

        if st in ("beg_dramatic_faint", "bed_dream_bicycle"):
            for ox in (-20, 18):
                twitch = math.sin(t * 22.0 + ox) * 18.0
                painter.save()
                painter.translate(cx + ox * self.direction, cy + 4)
                painter.rotate((-135 + twitch) * self.direction)
                painter.drawRoundedRect(QRectF(-6.5, -2, 13, 20), 6.5, 6.5)
                painter.restore()
            painter.restore()
            return

        if st in ("begging", "beg_spin", "air_biscuit", "beg_double_paw_wave"):
            rx = cx - 14 * self.direction
            painter.drawRoundedRect(QRectF(rx - 10, cy + 19, 20, 12), 6, 6)
            pray = math.sin(t * 18.0 + (0.4 if back_layer else 0.0)) * 18.0
            fx = cx + (22 if not back_layer else 14) * self.direction
            fy = cy - 14
            painter.save()
            painter.translate(fx, fy)
            painter.rotate((-55 + pray) * self.direction)
            painter.drawRoundedRect(QRectF(-6.5, -4, 13, 22 * ext), 6.5, 6.5)
            if not back_layer:
                painter.setBrush(QBrush(QColor("#fda4af")))
                painter.drawEllipse(QPointF(0, 15 * ext), 3.6, 3.6)
            painter.restore()
            painter.restore()
            return

        if st in ("run_cheetah_sprint", "run_rocket_zoom"):
            stride = math.sin(t * 24.0 + (0.0 if not back_layer else 0.6)) * 52.0
            for ox, mult in [(-22, -1.0), (24, 1.0)]:
                painter.save()
                painter.translate(cx + ox * self.direction, cy + 12)
                painter.rotate(stride * mult * self.direction)
                painter.drawRoundedRect(QRectF(-7, -2, 14, 24 * ext), 7, 7)
                painter.restore()
            painter.restore()
            return

        if st == "run_bunny_gallop":
            gallop = math.sin(t * 16.0) * 42.0
            for ox, sign in [(-20, 1.0), (22, -1.0)]:
                painter.save()
                painter.translate(cx + ox * self.direction, cy + 10 + (2 if back_layer else 0))
                painter.rotate(gallop * sign * self.direction)
                painter.drawRoundedRect(QRectF(-7, -2, 14, 21), 7, 7)
                painter.restore()
            painter.restore()
            return

        if st in ("run_turbo_drift", "run_drift_corner_spark"):
            for idx_l, ox in enumerate((-18, 20)):
                wheel_ang = (t * 720.0 + idx_l * 120.0 + (180.0 if back_layer else 0.0)) % 360.0
                painter.save()
                painter.translate(cx + ox * self.direction, cy + 14)
                painter.rotate(wheel_ang * self.direction)
                painter.drawRoundedRect(QRectF(-6.5, -4, 13, 19), 6.5, 6.5)
                painter.restore()
            painter.restore()
            return

        if st == "walk_march_soldier":
            phase = 0.0 if not back_layer else math.pi
            lift_f = max(0.0, math.sin(t * 12.0 + phase)) * -65.0
            swing_r = math.sin(t * 12.0 + phase + math.pi) * 25.0
            painter.save()
            painter.translate(cx - 18 * self.direction, cy + 13)
            painter.rotate(swing_r * self.direction)
            painter.drawRoundedRect(QRectF(-7, -2, 14, 19), 7, 7)
            painter.restore()
            painter.save()
            painter.translate(cx + 20 * self.direction, cy + 12)
            painter.rotate(lift_f * self.direction)
            painter.drawRoundedRect(QRectF(-7, -2, 14, 21), 7, 7)
            painter.restore()
            painter.restore()
            return

        if st == "walk_catwalk_model":
            phase = 0.0 if not back_layer else math.pi
            cross = math.sin(t * 9.0 + phase) * 18.0
            for ox in (-16, 18):
                painter.save()
                painter.translate(cx + ox * self.direction, cy + 10)
                painter.rotate((cross if ox > 0 else -cross) * self.direction)
                painter.drawRoundedRect(QRectF(-6, -2, 12, 22), 6, 6)
                painter.restore()
            painter.restore()
            return

        if st == "sleep_shrimp_curl":
            if not back_layer:
                painter.save()
                painter.translate(cx + 8 * self.direction, cy + 14)
                painter.rotate(-72 * self.direction)
                painter.drawRoundedRect(QRectF(-6.5, -4, 13, 32), 6.5, 6.5)
                painter.setBrush(QBrush(QColor("#fda4af")))
                painter.drawEllipse(QPointF(0, 24), 3.8, 3.8)
                painter.restore()
            painter.restore()
            return

        if st == "sleep_hug_tail":
            if not back_layer:
                for py_off in (8, 16):
                    painter.drawRoundedRect(QRectF(cx + 4 * self.direction - 8, cy + py_off, 20, 10), 5, 5)
            painter.restore()
            return

        if st in ("jump_starfish_soar", "fall_feather_float"):
            wing_flap = math.sin(t * 22.0) * 14.0
            for ox, base_ang in [(-26, 74), (26, -74)]:
                painter.save()
                painter.translate(cx + ox * self.direction, cy + (2 if not back_layer else 7))
                painter.rotate((base_ang + (wing_flap if ox > 0 else -wing_flap)) * self.direction)
                painter.drawRoundedRect(QRectF(-7, -4, 14, 26 * ext), 7, 7)
                if not back_layer:
                    painter.setBrush(QBrush(QColor("#fda4af")))
                    painter.drawEllipse(QPointF(0, 19 * ext), 3.8, 3.8)
                    painter.setBrush(QBrush(c_body))
                painter.restore()
            painter.restore()
            return

        if st == "jump_windmill_flail":
            for idx_l, ox in enumerate((-22, 22)):
                spin_ang = (t * 540.0 + idx_l * 140.0 + (90.0 if back_layer else 0.0)) % 360.0
                painter.save()
                painter.translate(cx + ox * self.direction, cy + 6)
                painter.rotate(spin_ang * self.direction)
                painter.drawRoundedRect(QRectF(-6.5, -4, 13, 24 * ext), 6.5, 6.5)
                if not back_layer:
                    painter.setBrush(QBrush(QColor("#fda4af")))
                    painter.drawEllipse(QPointF(0, 18 * ext), 3.6, 3.6)
                    painter.setBrush(QBrush(c_body))
                painter.restore()
            painter.restore()
            return

        if st == "land_ninja_slide":
            rx = cx - 26 * self.direction
            painter.drawRoundedRect(QRectF(rx - 12, cy + 19, 24, 12), 6, 6)
            fx = cx + (30 if not back_layer else 14) * self.direction
            painter.drawRoundedRect(QRectF(fx - 7, cy + 15, 16, 16), 7, 7)
            painter.restore()
            return

        if st == "land_tiptoe_grace":
            for ox in (-14, 14):
                lx = cx + (ox + (4 if not back_layer else -4)) * self.direction
                painter.drawRoundedRect(QRectF(lx - 6, cy + 6, 12, 25), 6, 6)
            painter.restore()
            return

        if st in ("feather_high_swat", "feather_leap_grab", "jump_wave_two_paws", "stretch_sky_reach", "scratch_stretch_tiptoe", "long_cat_reach", "meerkat_stand"):
            rx = cx - (14 if not back_layer else 6) * self.direction
            painter.drawRoundedRect(QRectF(rx - 7.5, cy + 12, 15, 22), 7.5, 7.5)
            wave = math.sin(t * 24.0 + (0.0 if not back_layer else math.pi)) * 28.0
            fx = cx + (20 if not back_layer else 10) * self.direction
            fy = cy - 26
            painter.save()
            painter.translate(fx, fy)
            painter.rotate((-125 + wave) * self.direction)
            painter.drawRoundedRect(QRectF(-6.5, -4, 13, 28 * ext), 6.5, 6.5)
            if not back_layer:
                painter.setBrush(QBrush(QColor("#fda4af")))
                painter.drawEllipse(QPointF(0, 20 * ext), 3.8, 3.8)
            painter.restore()
            painter.restore()
            return

        if st in ("fall_parachute", "fall_skydiver", "jump_all_four_spread"):
            for ox, ang in [(-24, 58), (24, -58)]:
                painter.save()
                painter.translate(cx + ox * self.direction, cy + (4 if not back_layer else 8))
                wiggle_a = math.sin(t * 20.0 + ox) * 10.0
                painter.rotate((ang + wiggle_a) * self.direction)
                painter.drawRoundedRect(QRectF(-7, -4, 14, 24 * ext), 7, 7)
                if not back_layer:
                    painter.setBrush(QBrush(QColor("#fda4af")))
                    painter.drawEllipse(QPointF(0, 18 * ext), 3.6, 3.6)
                    painter.setBrush(QBrush(c_body))
                painter.restore()
            painter.restore()
            return

        if st in ("jump_running_air_kick", "jump_flutter_kick"):
            for ox in (-18, 20):
                pedal = math.sin(t * 36.0 + ox + (0.0 if not back_layer else math.pi)) * 45.0
                painter.save()
                painter.translate(cx + ox * self.direction, cy + 8)
                painter.rotate(pedal * self.direction)
                painter.drawRoundedRect(QRectF(-7, -2, 14, 21), 7, 7)
                painter.restore()
            painter.restore()
            return

        if st in ("jump_bunny_hop_paws", "play_bunny_hop_spin"):
            rx = cx - 20 * self.direction
            painter.drawRoundedRect(QRectF(rx - 7.5, cy + 12, 15, 20), 7.5, 7.5)
            fx = cx + (24 if not back_layer else 16) * self.direction
            painter.drawRoundedRect(QRectF(fx - 6, cy - 2, 12, 14), 6, 6)
            painter.restore()
            return

        if st in ("land_superhero", "eat_paw_hold"):
            rx = cx - 22 * self.direction
            painter.drawRoundedRect(QRectF(rx - 9, cy + 19, 20, 12), 6, 6)
            fx = cx + (28 if not back_layer else 16) * self.direction
            painter.drawRoundedRect(QRectF(fx - 7, cy + 14, 15, 17), 7, 7)
            painter.restore()
            return

        if st == "stretch_leg_kick_back":
            fx = cx + 22 * self.direction
            painter.drawRoundedRect(QRectF(fx - 7, cy + 12, 14, 20), 7, 7)
            if back_layer:
                painter.drawRoundedRect(QRectF(cx - 18 * self.direction - 7, cy + 12, 14, 20), 7, 7)
            else:
                painter.drawRoundedRect(QRectF(cx - 44 * self.direction, cy + 8, 28, 12), 6, 6)
            painter.restore()
            return

        if st in STRETCH_FAMILY or st in ("booty_dance", "elevator_butt"):
            rear_x = cx - 22 * self.direction
            painter.drawRoundedRect(QRectF(rear_x - 7.5, cy + 10, 15, 22), 7.5, 7.5)
            front_x = cx + 32 * self.direction
            painter.drawRoundedRect(QRectF(front_x - 10, cy + 20, 22, 12), 6, 6)
            painter.restore()
            return

        if st in ("laser_swat", "laser_rapid_drum", "laser_frenzy_spin_swat", "box_scratch", "post_scratch", "scratch_rapid_shred", "scratching", "batting", "toy_juggle_kick", "play_air_swat_combo", "sit_happy_bongo"):
            rear_x = cx - 18 * self.direction
            rear_y = cy + 14 + self.rear_bob_y * 0.5
            painter.drawRoundedRect(QRectF(rear_x - 7.5, rear_y - 2, 15, 20), 7.5, 7.5)
            spd = 32.0 if st in ("laser_rapid_drum", "scratch_rapid_shred") else 22.0
            swat = math.sin(t * spd + (0 if back_layer else math.pi)) * 16.0
            fx = cx + (28 + swat * 0.4) * self.direction
            fy = cy - 8 + swat * 0.7
            painter.drawRoundedRect(QRectF(fx - 7, fy - 7, 18 * ext, 13), 6.5, 6.5)
            if not back_layer:
                painter.setBrush(QBrush(QColor("#fda4af")))
                painter.drawEllipse(QPointF(fx + 5 * self.direction, fy), 3.5, 3.5)
            painter.restore()
            return

        if st in ("grooming", "groom_paw_circle", "groom_ear_pull", "groom_behind_ear", "groom_nose_swipe", "groom_face_wash", "groom_double_paw_wash", "groom_paw_nibbles", "groom_whisker_clean", "groom_whisker_pull", "sit_paw_wave_hi", "sit_paw_lick_chill", "drink_paw_dip_lick"):
            rx = cx - 14 * self.direction
            painter.drawRoundedRect(QRectF(rx - 10, cy + 19, 20, 12), 6, 6)
            if back_layer:
                painter.drawRoundedRect(QRectF(cx + 10 * self.direction - 7, cy + 12, 14, 20), 7, 7)
            else:
                cir_x = math.cos(t * 14.0) * 6.0
                cir_y = math.sin(t * 14.0) * 6.0
                painter.save()
                painter.translate(cx + (24 + cir_x) * self.direction, cy - (18 if st == "sit_paw_wave_hi" else 12) + cir_y)
                painter.rotate((-65 if st == "sit_paw_wave_hi" else -40) * self.direction)
                painter.drawRoundedRect(QRectF(-6.5, -10, 13, 20), 6.5, 6.5)
                painter.setBrush(QBrush(QColor("#fda4af")))
                painter.drawEllipse(QPointF(0, -6), 3.8, 3.5)
                painter.restore()
            painter.restore()
            return

        if st in ("poke_tag", "nudge_icon", "icon_tap_play", "play_gentle_pat", "sit_one_paw_up", "sit_yawn_stretch_paw", "corner_fish_out", "beg_polite_tap"):
            rx = cx - 18 * self.direction
            painter.drawRoundedRect(QRectF(rx - 7.5, cy + 15, 15, 16), 7.5, 7.5)
            if back_layer:
                painter.drawRoundedRect(QRectF(cx + 12 * self.direction - 7, cy + 15, 14, 16), 7.5, 7.5)
            else:
                extend = abs(math.sin(t * 14.0)) * 22.0 * ext
                painter.drawRoundedRect(QRectF(cx + 14 * self.direction, cy - 8, 22 + extend, 12), 6, 6)
                painter.setBrush(QBrush(QColor("#fda4af")))
                painter.drawEllipse(QPointF(cx + (34 + extend) * self.direction, cy - 2), 3.8, 3.8)
            painter.restore()
            return

        if st in SPLOOT_FAMILY or st in ("sad_mew", "land_heavy", "land_splat_pancake", "walk_lazy_drag"):
            swim = math.sin(t * 18.0 + (0.0 if not back_layer else math.pi)) * 10.0 if st in ("sploot_floor_swim", "sploot_swimming_kick", "sploot_carpet_scoot", "walk_lazy_drag") else 0.0
            fx = cx + (28 + swim if not back_layer else 22) * self.direction
            bx = cx - (38 - swim if not back_layer else 32) * self.direction
            wiggle = math.sin(t * 18.0) * 4.0 if st in ("sploot_wiggle_toes", "sploot_happy_kick", "sploot_frog_kick") else 0.0
            painter.drawRoundedRect(QRectF(fx - 8, cy + 20, 22 * ext, 11), 5.5, 5.5)
            painter.drawRoundedRect(QRectF(bx - 12, cy + 20 + wiggle, 24 * ext, 11), 5.5, 5.5)
            painter.restore()
            return

        if st in AIR_STATES:
            for ox, angle_off in [(-22, 35), (24, -40)]:
                painter.save()
                painter.translate(cx + ox * self.direction, cy + 10)
                painter.rotate(angle_off * self.direction)
                painter.drawRoundedRect(QRectF(-7, -2, 14, 20), 7, 7)
                painter.restore()
            painter.restore()
            return

        if st in ("sit_crossed_paws", "sit_zen_meditate"):
            rx = cx - 14 * self.direction
            painter.drawRoundedRect(QRectF(rx - 10, cy + 19, 20, 12), 6, 6)
            painter.save()
            painter.translate(cx + 16 * self.direction, cy + 20)
            painter.rotate((28 if not back_layer else -28) * self.direction)
            painter.drawRoundedRect(QRectF(-6, -10, 12, 22), 6, 6)
            painter.restore()
            painter.restore()
            return

        if st in SIT_FAMILY or st in GROOM_FAMILY or st in MUTUAL_GROOM_STATES or st in ("proud_sit", "happy_quiver", "ekekek", "glare_contest", "victory_wiggle", "social_nose_boop", "social_tail_slap", "land_butt_bounce", "land_spin_pose", "land_pudding_jiggle", "beg_head_tilt_blink", "beg_tail_wrap_quiver", "roomba_king_pose", "meow_serenade"):
            fx = cx + (12 if not back_layer else 6) * self.direction
            painter.drawRoundedRect(QRectF(fx - 7, cy + 11, 14, 20), 7, 7)
            rx = cx - 14 * self.direction
            painter.drawRoundedRect(QRectF(rx - 10, cy + 19, 20, 12), 6, 6)
            painter.restore()
            return

        freq = 22.0 if st in ("walk_excited_scurry", "walk_ninja_tiptoe_fast") else (16.0 if st == "zoomies" else (7.0 if st in ("walk_aristocrat_pace", "walk_chonk_waddle") else 10.5))
        moving_legs = set(WALK_FAMILY) | set(RUN_FAMILY) | {"tail_chase", "zoom_tail_tornado", "carrying", "carrying_trash", "seeking_icon", "carrying_icon", "seeking_social", "happy_hop", "bed_bounce", "crab_walk", "zombie_stretch", "tube_stuck_walk", "play_victory_prance"}
        swing = math.sin(t * freq) * (14.0 if st in ("walk_retro_strut", "walk_swag_hip_swing") else 11.0) if st in moving_legs else 0.0
        if back_layer:
            swing = -swing

        leg_h = 14 if st in ("walk_chonk_waddle", "walk_low_panther", "walking_sneaky", "walk_tiptoe", "shadow_hunt_stalk") else 18
        for ox, oy, b_off in [(-18, 13, self.rear_bob_y), (18, 13, self.bob_y)]:
            lx = cx + ox * self.direction + (swing if ox > 0 else -swing) * 0.65
            ly = cy + oy + b_off * 0.4
            painter.drawRoundedRect(QRectF(lx - 7.5, ly - 1, 15, leg_h), 7.5, 7.5)
        painter.restore()

    def draw_tail(self, painter, cx, cy):
        st = self.fsm.state
        if st in ("in_box", "box_peek_ears", "box_paw_ambush", "box_sleep_cozy", "box_jack_in_box", "in_glass", "loaf_tucked", "loaf_burnt_bun"):
            return
        painter.save()
        t_style = getattr(self, "tail_style", "normal")
        style_len_map = {"normal": 1.0, "long": 1.38, "short": 0.62, "bobtail": 0.35, "fluffy": 1.15}
        style_thick_map = {"normal": 1.0, "long": 0.92, "short": 1.05, "bobtail": 1.35, "fluffy": 1.62}
        style_spd_map = {"normal": 1.0, "long": 0.85, "short": 1.45, "bobtail": 1.60, "fluffy": 0.90}

        sc = getattr(self, "tail_scale", 1.0) * style_len_map.get(t_style, 1.0)
        tx = cx - 28 * self.direction * self.stretch_x
        ty = cy + 2 + self.rear_bob_y

        fast_wag = st in (
            "pounce_prep", "play_wiggle_warmup", "feather_stalk_wiggle", "tail_chase",
            "laser_swat", "laser_rapid_drum", "laser_frenzy_spin_swat", "glare_contest",
            "tail_wiggle_sit", "sit_tail_flick_sass", "sit_tail_thump_sass", "sit_tail_flick_rythm",
            "eat_happy_tail_wag", "eat_tail_helicop_feast", "crab_walk",
            "sploot_tail_propeller", "sploot_tail_wag_flat", "social_tail_slap",
            "fall_parachute", "jump_starfish_soar", "jump_windmill_flail",
            "jump_tail_helicopter", "land_spin_pose", "zoom_tail_tornado", "dance_tail_conductor"
        )
        wag_speed = (22.0 if fast_wag else (6.5 if st == "sit_tail_pendulum" else 3.8)) * style_spd_map.get(t_style, 1.0)
        wag = math.sin(self.anim_time * wag_speed) * (20.0 if fast_wag else 12.0) * sc

        t_col = QColor(self.breed["pCol"] if self.breed["pattern"] in ("points", "cow") else self.breed["body"])
        stroke_col = QColor(self.breed["stroke"])

        if st == "box_periscope_tail":
            path = QPainterPath()
            path.moveTo(cx, cy - 18)
            path.cubicTo(cx, cy - 42, cx + wag * 0.7, cy - 60, cx + 14 * self.direction + wag * 0.5, cy - 52)
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(stroke_col, 13, Qt.SolidLine, Qt.RoundCap))
            painter.drawPath(path)
            painter.setPen(QPen(t_col, 7.5, Qt.SolidLine, Qt.RoundCap))
            painter.drawPath(path)
            painter.restore()
            return

        if t_style == "bobtail":
            bx = tx - 9 * self.direction
            by = ty - 2 + wag * 0.35
            painter.setPen(QPen(stroke_col, 4.5))
            painter.setBrush(QBrush(t_col))
            painter.drawEllipse(QPointF(bx, by), 11, 10)
            painter.restore()
            return

        path = QPainterPath()
        if st in ("walk_tail_high_radar", "walk_curious_stop_go", "sit_curious_chirp", "sit_ear_radar", "sit_double_ear_perk"):
            path.moveTo(tx, ty)
            path.cubicTo(
                tx - 8 * self.direction, ty - 28 * sc,
                tx - 18 * self.direction + wag * 0.25, ty - 54 * sc,
                tx + 10 * self.direction + wag * 0.3, ty - 48 * sc
            )
        elif st in ("jump_tail_helicopter", "eat_tail_helicop_feast", "sploot_tail_propeller", "zoom_tail_tornado"):
            rot_x = math.cos(self.anim_time * 28.0) * 38.0 * sc
            rot_y = math.sin(self.anim_time * 28.0) * 26.0 * sc
            path.moveTo(tx, ty)
            path.quadTo(tx - 18 * self.direction + rot_x * 0.5, ty - 18 + rot_y * 0.5, tx - 24 * self.direction + rot_x, ty - 12 + rot_y)
        elif st in ("run_cheetah_sprint", "run_turbo_drift", "run_rocket_zoom", "jump_superman_fly"):
            path.moveTo(tx, ty + 4)
            path.cubicTo(tx - 28 * self.direction * sc, ty + 6, tx - 52 * self.direction * sc, ty + 2 + wag * 0.3, tx - 72 * self.direction * sc, ty + 4 + wag * 0.4)
        elif st == "perch_tail_dangle":
            path.moveTo(tx, ty + 8)
            path.quadTo(tx - 10 * self.direction, ty + 38 * sc, tx + wag * 0.6, ty + 56 * sc)
        elif st == "sleep_hug_tail":
            path.moveTo(tx, ty + 12)
            path.cubicTo(cx - 10 * self.direction, cy + 32, cx + 18 * self.direction, cy + 24, cx + 14 * self.direction, cy + 8)
        elif st in ("sitting_tail_wrap", "sit_tail_curl", "sit_happy_tail_coil", "beg_tail_wrap_quiver", "groom_tail_tip", "groom_tail_base", "groom_tail_hug_lick", "sleep_crescent", "sleep_donut_tight", "sleep_moon_curl", "sleep_tail_pillow", "sleep_shrimp_curl", "sleep_curled_tight_ball", "social_cuddle_nap"):
            path.moveTo(cx - 18 * self.direction, cy + 24)
            path.quadTo(cx, cy + 31, cx + 25 * self.direction, cy + 23)
        else:
            path.moveTo(tx, ty)
            path.cubicTo(
                tx - 24 * self.direction * sc, ty + 10,
                tx - 46 * self.direction * sc, ty - 22 * sc + wag,
                tx - 58 * self.direction * sc, ty - 6 * sc + wag
            )

        thick_boost = (1.35 if st in ("puffed", "startled", "startled_arch", "crab_walk", "glare_contest", "groom_fluffy_shake") else 1.0) * style_thick_map.get(t_style, 1.0)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(stroke_col, 13 * thick_boost, Qt.SolidLine, Qt.RoundCap))
        painter.drawPath(path)
        painter.setPen(QPen(t_col, 7.5 * thick_boost, Qt.SolidLine, Qt.RoundCap))
        painter.drawPath(path)
        painter.restore()

    def draw_head(self, painter, cx, cy, mouse_pos):
        st = self.fsm.state
        if st in ("rummage_trash", "box_periscope_tail"):
            return

        sc_y = getattr(self.soft_body, "smooth_scale_y", self.soft_body.target_scale_y)
        ry = 28.0 * self.stretch_y * (sc_y / 0.88)
        ground_drop = max(0.0, (27.0 - ry) * 0.55) if st not in AIR_STATES else 0.0
        hx = cx + self.head_off_x
        hy = max(cy - 58.0, min(cy + 14.0, cy + self.head_off_y + self.bob_y + ground_drop))

        near_f = getattr(self, "mouse_near_factor", 0.0)
        if near_f > 0.05 and st in STATIONARY_STATES and st not in SLEEP_FAMILY:
            mdx = max(-10.0, min(10.0, (mouse_pos[0] - hx) * 0.04)) * near_f
            mdy = max(-8.0, min(8.0, (mouse_pos[1] - hy) * 0.04)) * near_f
            hx += mdx
            hy += mdy

        if st == "box_peek_ears":
            hy = cy - 12.0 + math.sin(self.anim_time * 4.0) * 3.0
            hx = cx
        elif st == "box_jack_in_box":
            pop = abs(math.sin(self.anim_time * 8.0)) * 28.0
            hy = cy - 16.0 - pop
            hx = cx
        elif st == "glass_snorkel_nose":
            hy = cy - 12.0
            hx = cx
        elif st in ("special_zen_levitate_meditate", "loaf_levitating_cloud_nine", "sleep_cosmic_astral_snooze"):
            hy -= 10.0 + math.sin(self.anim_time * 4.0) * 5.0
        elif st == "beg_empty_bowl_push":
            hy += 10.0 + abs(math.sin(self.anim_time * 8.0)) * 3.0
        elif st == "beg_sniff_air_hungry":
            hy -= 8.0 + abs(math.sin(self.anim_time * 12.0)) * 4.0

        painter.save()
        painter.translate(hx, hy)
        if st in ("beg_kawaii_head_tilt_bounce", "beg_cursor_follow_plead"):
            painter.rotate(math.sin(self.anim_time * 7.0) * 18.0)
        else:
            painter.rotate(self.head_rot)

        pen_stroke = QPen(QColor(self.breed["stroke"]), 5.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        c_body = QColor(self.breed["body"])
        c_ear = QColor(self.breed["pCol"] if self.breed["pattern"] in ("points", "cow") else self.breed["body"])
        expr = getattr(self, "expression", "normal")
        ear_droop = st in ("solitary_ear_droop_think", "beg_sad_tail_droop_sit", "beg_double_ear_fold_whine") or expr in ("pouty_hungry_cheeks", "teary_chibi_beg")
        ear_sy = getattr(self, "ear_scale_y", 1.0) * (1.28 if st in ("sit_double_ear_perk", "sit_ear_twitch_alert") else (0.68 if ear_droop else 1.0))
        ear_sp = getattr(self, "ear_spread", 0.0) + (22.0 if ear_droop else 0.0)
        t_ext = getattr(self, "tongue_ext", 1.0)

        ear_twitch = math.sin(self.anim_time * 16.0) * 5.5 if (st in EAT_FAMILY or st in DRINK_FAMILY or near_f > 0.2 or st in ("pounce_prep", "ekekek", "sit_ear_radar", "sit_curious_chirp", "sit_double_ear_perk", "sit_ear_twitch_alert", "sit_ear_wiggle_sync", "sit_happy_ear_propeller", "sleep_ear_flick_dream")) else 0.0
        for side in (-1, 1):
            painter.save()
            painter.translate(side * 15, -18)
            painter.rotate(side * (12 + ear_sp) + (ear_twitch if side > 0 or st in ("sit_ear_wiggle_sync", "sit_happy_ear_propeller") else 0))
            painter.scale(1.0, ear_sy)
            ear_path = QPainterPath()
            if self.breed.get("isFold") or st == "beg_double_ear_fold_whine":
                ear_path.moveTo(-12, 0)
                ear_path.quadTo(0, -12, 12, 0)
            else:
                ear_path.moveTo(-13, 5)
                ear_path.quadTo(-9, -22, 0, -26)
                ear_path.quadTo(9, -22, 13, 5)
            painter.setBrush(QBrush(c_ear))
            painter.setPen(pen_stroke)
            painter.drawPath(ear_path)
            if not self.breed.get("isFold") and st != "beg_double_ear_fold_whine":
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor("#fbcfe8")))
                inner = QPainterPath()
                inner.moveTo(-6, 2)
                inner.quadTo(-3, -14, 0, -18)
                inner.quadTo(3, -14, 6, 2)
                painter.drawPath(inner)
            painter.restore()

        chew_puff = (8.5 if expr in ("hamster_pouch_munch", "boba_chew_bliss", "michelin_star_bliss", "pouty_hungry_cheeks") or st in ("eat_cheek_stuff_hamster", "boba_pearl_chew", "glass_marshmallow_squish", "drink_boba_double_straw", "loaf_toasted_brioche_puff") else (abs(math.sin(self.anim_time * 16.0)) * 4.5 if (st in EAT_FAMILY or expr in ("eat_nom_squeeze", "eat_chew_puff")) else 0.0))
        painter.setBrush(QBrush(c_body))
        painter.setPen(pen_stroke)
        painter.drawEllipse(QPointF(0, 0), 31 + chew_puff, 25)

        if st == "solitary_turn_back":
            p_col = QColor(self.breed.get("pCol", "#222222"))
            if self.breed["pattern"] in ("cow", "calico", "points"):
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(p_col))
                painter.drawEllipse(QPointF(-8, -4), 14, 12)
            painter.restore()
            return

        if self.breed["pattern"] == "points":
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(self.breed["pCol"])))
            painter.drawEllipse(QPointF(0, 5), 17, 13)
        elif self.breed["pattern"] not in ("solid",):
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(self.breed["belly"])))
            painter.drawEllipse(QPointF(0, 9), 19, 12)

        if st == "tube_stuck_walk":
            painter.setPen(QPen(QColor("#1e293b"), 3.0))
            painter.setBrush(QBrush(QColor("#d97706")))
            painter.drawRoundedRect(QRectF(-10, -16, 48, 30), 8, 8)
            painter.restore()
            return

        w_ang = math.sin(self.anim_time * (18.0 if st in ("sniff_inspect", "beg_sniff_air_hungry", "sit_whisker_twitch", "sleep_twitching_whiskers_symphony", "eat") else 3.5)) * 2.5
        painter.setPen(QPen(QColor(self.breed["stroke"]), 2.2, Qt.SolidLine, Qt.RoundCap))
        for w_side in (-1, 1):
            wx_start = w_side * (24.0 + chew_puff * 0.6)
            wx_end = w_side * (39.0 + chew_puff * 0.8)
            painter.drawLine(QPointF(wx_start, 2), QPointF(wx_end, -1 + w_ang * w_side))
            painter.drawLine(QPointF(wx_start, 7), QPointF(wx_end, 8 - w_ang * w_side))

        if expr in ("zen_aura_glow", "astral_dreamy_halo") or st in ("special_zen_levitate_meditate", "social_telepathic_forehead_link"):
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(56, 189, 248, 210)))
            painter.drawEllipse(QPointF(0, -12), 4.5, 4.5)
            painter.setBrush(QBrush(QColor(254, 240, 138, 235)))
            painter.drawEllipse(QPointF(0, -12), 2.4, 2.4)

        painter.setPen(pen_stroke)
        sleep_closed = (
            self.eye_open < 0.30
            or (st in SLEEP_FAMILY and st != "sleep_half_open_eye")
            or st in ("on_bed", "bed_knead_snuggle", "bed_pillow_hug", "bed_dream_bicycle", "groomed_bliss", "groomed_purr_lean", "social_cuddle_nap", "box_sleep_cozy", "roomba_sleepy_loaf", "solitary_zen_breath", "solitary_quiet_paw_tuck", "special_zen_levitate_meditate")
            or expr in ("zen_peace", "zen_lotus_smile", "zen_aura_glow", "gourmet_chef_kiss", "michelin_star_bliss", "content_purr", "sleepy_blink", "drink_lap_squint", "sleepy_drool_bubble", "sleepy_yawn_tears", "sleepy_teardrop_yawn", "sparkle_bliss_squint", "boba_chew_bliss", "cash_rain_bliss", "prankster_snicker")
        )

        if expr == "cyber_visor_glow" or st in ("dance_cyberpunk_neon_wave", "run_cyber_parkour_dash", "run_warp_speed_overdrive"):
            painter.setPen(QPen(QColor("#0284c7"), 2.5))
            painter.setBrush(QBrush(QColor(6, 182, 212, 220)))
            painter.drawRoundedRect(QRectF(-24, -8, 48, 12), 4, 4)
            painter.setPen(QPen(QColor("#e0f2fe"), 2.0))
            painter.drawLine(QPointF(-18, -2), QPointF(18, -2))
        elif expr == "rich_sunglasses_gold":
            painter.setPen(QPen(QColor("#78350f"), 3.0))
            painter.setBrush(QBrush(QColor("#facc15")))
            painter.drawRoundedRect(QRectF(-23, -9, 19, 13), 3, 3)
            painter.drawRoundedRect(QRectF(4, -9, 19, 13), 3, 3)
            painter.drawLine(QPointF(-4, -3), QPointF(4, -3))
            painter.setPen(QPen(QColor("#ffffff"), 2.0))
            painter.drawLine(QPointF(-14, -7), QPointF(-14, 1))
            painter.drawLine(QPointF(13, -7), QPointF(13, 1))
        elif st in ("riding_roomba", "roomba_dj_spin", "roomba_surf_balance", "walk_moonwalk_glide", "dance_disco_point", "dance_moonwalk_spin") or expr == "pixel_sunglasses":
            painter.setPen(QPen(QColor("#0f172a"), 3.0))
            painter.setBrush(QBrush(QColor("#1e293b")))
            painter.drawRoundedRect(QRectF(-22, -8, 18, 12), 3, 3)
            painter.drawRoundedRect(QRectF(4, -8, 18, 12), 3, 3)
            painter.drawLine(QPointF(-4, -3), QPointF(4, -3))
            painter.setPen(QPen(QColor("#ffffff"), 2.0))
            painter.drawLine(QPointF(-18, -5), QPointF(-12, 1))
            painter.drawLine(QPointF(8, -5), QPointF(14, 1))
        elif expr in ("deadpan", "squinting"):
            painter.setPen(QPen(QColor(self.breed["stroke"]), 4.2, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(QPointF(-17, -2), QPointF(-5, -2))
            painter.drawLine(QPointF(5, -2), QPointF(17, -2))
            if expr == "deadpan":
                painter.setBrush(QBrush(QColor("#64748b")))
                painter.setPen(Qt.NoPen)
                painter.drawEllipse(QPointF(-11, 1), 3.8, 2.5)
                painter.drawEllipse(QPointF(11, 1), 3.8, 2.5)
        elif expr in ("eat_nom_squeeze", "brain_freeze_shock"):
            painter.setPen(QPen(QColor("#0284c7" if expr == "brain_freeze_shock" else self.breed["stroke"]), 3.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawLine(QPointF(-16, -6), QPointF(-8, -2))
            painter.drawLine(QPointF(-16, 2), QPointF(-8, -2))
            painter.drawLine(QPointF(16, -6), QPointF(8, -2))
            painter.drawLine(QPointF(16, 2), QPointF(8, -2))
        elif sleep_closed or expr in ("eat_savor_bliss", "eat_chew_puff", "pure_joy_beam"):
            painter.setBrush(Qt.NoBrush)
            arc_dir = 180 * 16 if expr in ("content_purr", "drink_lap_squint", "eat_savor_bliss", "eat_chew_puff", "pure_joy_beam", "sparkle_bliss_squint", "zen_lotus_smile", "zen_aura_glow", "gourmet_chef_kiss", "michelin_star_bliss", "boba_chew_bliss", "cash_rain_bliss", "prankster_snicker") else -180 * 16
            painter.drawArc(QRectF(-17, -5, 11, 8), 0, arc_dir)
            painter.drawArc(QRectF(6, -5, 11, 8), 0, arc_dir)
            if expr in ("sparkle_bliss_squint", "boba_chew_bliss", "gourmet_chef_kiss", "michelin_star_bliss"):
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor("#fef08a")))
                painter.drawEllipse(QPointF(-21, -6), 3.4, 3.4)
                painter.drawEllipse(QPointF(21, -6), 3.4, 3.4)
            elif expr == "cash_rain_bliss":
                painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
                painter.setPen(QPen(QColor("#16a34a"), 2.0))
                painter.drawText(QPointF(-24, -8), "$")
                painter.drawText(QPointF(16, -8), "$")
            elif expr in ("sleepy_yawn_tears", "sleepy_teardrop_yawn"):
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor("#38bdf8")))
                painter.drawEllipse(QPointF(-17, 1), 2.8, 3.6)
                painter.drawEllipse(QPointF(17, 1), 2.8, 3.6)
        elif expr in ("happy", "proud", "blush_shy"):
            painter.setBrush(Qt.NoBrush)
            painter.drawArc(QRectF(-17, -6, 11, 9), 0, 180 * 16)
            painter.drawArc(QRectF(6, -6, 11, 9), 0, 180 * 16)
        elif expr in ("love_eyes", "heart_pupils"):
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor("#f43f5e")))
            for ex in (-11, 11):
                painter.drawEllipse(QPointF(ex - 2.5, -4), 4.2, 4.2)
                painter.drawEllipse(QPointF(ex + 2.5, -4), 4.2, 4.2)
                painter.drawPolygon([QPointF(ex - 6.2, -2.5), QPointF(ex + 6.2, -2.5), QPointF(ex, 5.5)])
        elif expr == "fish_daydream_eyes":
            for ex in (-11, 11):
                painter.setPen(QPen(QColor("#0369a1"), 2.0))
                painter.setBrush(QBrush(QColor("#0ea5e9")))
                painter.drawEllipse(QPointF(ex, -2), 9.4, 9.4)
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor("#facc15")))
                painter.drawEllipse(QPointF(ex - 1.5, -2), 5.0, 3.2)
                painter.drawPolygon([QPointF(ex + 2.5, -2), QPointF(ex + 6.5, -5.0), QPointF(ex + 6.5, 1.0)])
                painter.setBrush(QBrush(QColor("#ffffff")))
                painter.drawEllipse(QPointF(ex - 3.5, -5.0), 2.4, 2.4)
        elif expr in ("money_eyes", "gold_coin_eyes", "diamond_sparkle_eyes"):
            for ex in (-11, 11):
                if expr == "diamond_sparkle_eyes":
                    painter.setPen(QPen(QColor("#0369a1"), 2.0))
                    painter.setBrush(QBrush(QColor("#38bdf8")))
                    painter.drawPolygon([QPointF(ex, -11), QPointF(ex + 8, -2), QPointF(ex, 7), QPointF(ex - 8, -2)])
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QBrush(QColor("#ffffff")))
                    painter.drawEllipse(QPointF(ex - 2, -4), 2.8, 2.8)
                else:
                    bg_col = "#eab308" if expr == "gold_coin_eyes" else "#16a34a"
                    fg_col = "#78350f" if expr == "gold_coin_eyes" else "#fef08a"
                    painter.setPen(QPen(QColor("#14532d"), 2.2))
                    painter.setBrush(QBrush(QColor(bg_col)))
                    painter.drawEllipse(QPointF(ex, -2), 9.2, 9.2)
                    painter.setPen(QPen(QColor(fg_col), 2.4, Qt.SolidLine, Qt.RoundCap))
                    painter.drawLine(QPointF(ex, -8.5), QPointF(ex, 4.5))
                    painter.setBrush(Qt.NoBrush)
                    painter.drawArc(QRectF(ex - 4.0, -6.5, 8.0, 4.5), 30 * 16, 210 * 16)
                    painter.drawArc(QRectF(ex - 4.0, -2.0, 8.0, 4.5), -150 * 16, 210 * 16)
        elif expr in ("dizzy", "dizzy_spiral", "hypno_eyes"):
            for ex in (-11, 11):
                painter.setPen(QPen(QColor("#9333ea" if expr == "hypno_eyes" else "#1e293b"), 2.6))
                painter.setBrush(Qt.NoBrush)
                painter.drawEllipse(QPointF(ex, -2), 8.2, 8.2)
                painter.drawEllipse(QPointF(ex, -2), 4.5, 4.5)
                spin_x = math.cos(self.anim_time * 16.0 + ex) * 3.0
                spin_y = math.sin(self.anim_time * 16.0 + ex) * 3.0
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor("#1e293b")))
                painter.drawEllipse(QPointF(ex + spin_x, -2 + spin_y), 2.8, 2.8)
        elif expr in ("shocked", "scared_wide"):
            for ex in (-11, 11):
                painter.setPen(QPen(QColor("#1e293b"), 2.5))
                painter.setBrush(QBrush(QColor("#ffffff")))
                painter.drawEllipse(QPointF(ex, -2), 9.6, 9.6)
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor("#0f172a")))
                painter.drawEllipse(QPointF(ex, -2), 2.6, 3.8)
        else:
            dx = mouse_pos[0] - hx
            dy = mouse_pos[1] - hy
            angle = math.atan2(dy, dx)
            dist = min(3.2, math.hypot(dx, dy) * 0.015)
            px = math.cos(angle) * dist
            py = math.sin(angle) * dist
            if expr in ("side_eye", "introvert_shy_glance", "tsundere_blush_glare"):
                px = (4.2 if expr == "side_eye" else -3.8) * self.direction
                py = 1.0 if expr == "introvert_shy_glance" else 0.0
            base_r = 8.2 * (1.26 if expr in ("starving_sparkle_plead", "teary_chibi_beg", "zoomie_eyes", "eat_wide_chomp", "eat_starry_feast", "star_struck_blush", "galaxy_eyes", "astral_dreamy_halo", "lovestruck_sparkle", "dramatic_teary_wail", "opera_dramatic_vibrato", "crying_tears", "starry_hyped_grin", "hyper_lightning_eyes") else self.pupil_scale)
            iris_pair = EYE_IRIS_COLORS.get(getattr(self, "eye_color", "amber"), ("#d97706", "#d97706"))

            for idx_e, ex in enumerate((-11, 11)):
                is_wink = (idx_e == 0 and expr == "wink_left") or (idx_e == 1 and expr in ("wink_right", "sassy_wink_tongue", "cool_smirk_wink"))
                if is_wink:
                    painter.setPen(QPen(QColor(self.breed["stroke"]), 3.6, Qt.SolidLine, Qt.RoundCap))
                    painter.setBrush(Qt.NoBrush)
                    painter.drawArc(QRectF(ex - 6, -5, 12, 8), 0, 180 * 16)
                    continue

                asym_scale = 1.24 if (expr in ("curious", "confused_question") and idx_e == 0) else (0.76 if (expr in ("curious", "confused_question") and idx_e == 1) else 1.0)
                r_eye = base_r * asym_scale

                if expr in ("galaxy_eyes", "astral_dreamy_halo"):
                    iris_hex = "#6366f1" if idx_e == 0 else "#a855f7"
                elif expr == "matrix_code_eyes":
                    iris_hex = "#10b981"
                elif expr == "lovestruck_sparkle":
                    iris_hex = "#ec4899"
                elif expr in ("fierce_hunter_glow", "superman_hero_glare", "valkyrie_heroic_fierce", "angry_hiss", "fierce_fangs", "hyper_lightning_eyes"):
                    iris_hex = "#facc15"
                elif expr == "laser_target_lock":
                    iris_hex = "#ef4444"
                else:
                    iris_hex = iris_pair[idx_e]

                wob_y = math.sin(self.anim_time * 24.0 + idx_e) * 1.6 if expr in ("pudding_wobble_eyes", "starving_sparkle_plead", "teary_chibi_beg") else 0.0
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor(iris_hex)))
                painter.drawEllipse(QPointF(ex, -2 + wob_y), r_eye, r_eye * self.eye_open)

                cross_off = (3.4 if idx_e == 0 else -3.4) if expr in ("hyper_derp_cross", "derp") else 0.0
                pupil_w = r_eye * (0.30 if expr in ("hunter_narrow_glint", "fierce_hunter_glow", "valkyrie_heroic_fierce", "laser_target_lock", "angry_hiss", "fierce_fangs") else 0.68)
                pupil_h = r_eye * 0.80 * self.eye_open
                painter.setBrush(QBrush(QColor("#090d16")))
                painter.drawEllipse(QPointF(ex + px * 0.4 + cross_off, -2 + py * 0.4 + wob_y), pupil_w, pupil_h)

                if expr == "laser_target_lock":
                    painter.setPen(QPen(QColor("#fca5a5"), 1.5))
                    painter.drawLine(QPointF(ex - 5, -2), QPointF(ex + 5, -2))
                    painter.drawLine(QPointF(ex, -7), QPointF(ex, 3))
                    painter.setPen(Qt.NoPen)
                elif expr == "matrix_code_eyes":
                    painter.setPen(QPen(QColor("#a7f3d0"), 1.5))
                    painter.drawLine(QPointF(ex - 3, -5), QPointF(ex - 3, 1))
                    painter.drawLine(QPointF(ex + 3, -4), QPointF(ex + 3, 2))
                    painter.setPen(Qt.NoPen)

                if expr in ("smug", "glare", "grumpy", "mischievous", "evil_grin", "focused", "angry_hiss", "fierce_fangs", "hunter_narrow_glint", "fierce_hunter_glow", "superman_hero_glare", "valkyrie_heroic_fierce", "cat_smirk_fang", "introvert_calm_gaze", "introvert_shy_glance", "tsundere_blush_glare", "royal_monocle_smirk", "pouty_hungry_cheeks"):
                    painter.setBrush(QBrush(c_body))
                    lid_h = r_eye * (0.95 if expr in ("introvert_calm_gaze", "introvert_shy_glance") else 0.78)
                    painter.drawRect(QRectF(ex - r_eye - 1, -r_eye - 3, r_eye * 2 + 2, lid_h))
                    painter.setPen(QPen(QColor(self.breed["stroke"]), 3.6, Qt.SolidLine, Qt.RoundCap))
                    if expr == "pouty_hungry_cheeks":
                        slant = -3.4 if ex < 0 else 3.4
                    else:
                        slant = 3.2 if (ex < 0 and expr not in ("smug", "introvert_calm_gaze", "introvert_shy_glance", "royal_monocle_smirk")) else (-3.2 if expr not in ("smug", "introvert_calm_gaze", "introvert_shy_glance", "royal_monocle_smirk") else 0.0)
                    painter.drawLine(QPointF(ex - r_eye, -3 - slant), QPointF(ex + r_eye, -3 + slant))
                    painter.setPen(Qt.NoPen)

                painter.setBrush(QBrush(QColor("#fef08a" if expr in ("eat_starry_feast", "star_struck_blush", "galaxy_eyes", "astral_dreamy_halo", "lovestruck_sparkle", "superman_hero_glare", "valkyrie_heroic_fierce", "starry_hyped_grin", "hyper_lightning_eyes", "starving_sparkle_plead") else "#ffffff")))
                glint_r = 4.6 if expr in ("starving_sparkle_plead", "teary_chibi_beg", "pleading", "starry", "awe_sparkle", "eat_starry_feast", "eat_wide_chomp", "star_struck_blush", "galaxy_eyes", "astral_dreamy_halo", "lovestruck_sparkle", "dramatic_teary_wail", "opera_dramatic_vibrato", "crying_tears", "starry_hyped_grin") else 3.2
                painter.drawEllipse(QPointF(ex - 2.2 + px + cross_off * 0.5, -3.6 + py + wob_y), glint_r, glint_r * self.eye_open)
                painter.drawEllipse(QPointF(ex + 2.2 + px, 1.6 + py + wob_y), 2.0, 2.0 * self.eye_open)
                if expr in ("starving_sparkle_plead", "teary_chibi_beg"):
                    painter.drawEllipse(QPointF(ex - 3.0, 2.2 + wob_y), 1.6, 1.6 * self.eye_open)

                if expr in ("crying_tears", "dramatic_teary_wail", "opera_dramatic_vibrato", "teary_chibi_beg"):
                    painter.setBrush(QBrush(QColor("#38bdf8")))
                    tear_fall = (self.anim_time * 12.0 + idx_e * 2.0) % 8.0
                    painter.drawEllipse(QPointF(ex + (4.5 if ex > 0 else -4.5), 3.0 + tear_fall), 2.8, 4.2)
                    if expr == "dramatic_teary_wail":
                        painter.drawRoundedRect(QRectF(ex - 2.5, 4.0, 5.0, 9.5), 2.0, 2.0)

            if expr == "royal_monocle_smirk":
                painter.setPen(QPen(QColor("#facc15"), 2.6))
                painter.setBrush(QBrush(QColor(254, 240, 138, 65)))
                painter.drawEllipse(QPointF(11, -2), 10.5, 10.5)
                painter.drawLine(QPointF(21, 0), QPointF(23, 14))
            elif expr == "confused_question" or st == "ai_quantum_calculation_gaze":
                painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
                painter.setPen(QPen(QColor("#38bdf8"), 2.5))
                sym_q = "∑π" if st == "ai_quantum_calculation_gaze" else "?"
                painter.drawText(QPointF(14, -24 - abs(math.sin(self.anim_time * 6.0)) * 5.0), sym_q)

        painter.setPen(Qt.NoPen)
        blush_alpha = 245 if expr in ("star_struck_blush", "blush_shy", "pure_joy_beam", "lovestruck_sparkle", "hamster_pouch_munch", "sparkle_bliss_squint", "boba_chew_bliss", "michelin_star_bliss", "introvert_shy_glance", "tsundere_blush_glare", "pouty_hungry_cheeks", "starving_sparkle_plead", "teary_chibi_beg") else 210
        painter.setBrush(QBrush(QColor(255, 145, 178, blush_alpha)))
        painter.drawEllipse(QPointF(-20 - chew_puff * 0.3, 5), 6.5 + chew_puff * 0.65, 4.5 + chew_puff * 0.35)
        painter.drawEllipse(QPointF(20 + chew_puff * 0.3, 5), 6.5 + chew_puff * 0.65, 4.5 + chew_puff * 0.35)

        painter.setBrush(QBrush(QColor("#ff6b81")))
        nose = QPainterPath()
        nose.moveTo(-4, 5)
        nose.lineTo(4, 5)
        nose.lineTo(0, 9.5)
        nose.closeSubpath()
        painter.drawPath(nose)

        if expr == "drink_milk_stache" or st == "drink_milk_beard_lick":
            painter.setPen(QPen(QColor("#ffffff"), 3.8, Qt.SolidLine, Qt.RoundCap))
            painter.drawArc(QRectF(-12, 6, 12, 6), 0, 180 * 16)
            painter.drawArc(QRectF(0, 6, 12, 6), 0, 180 * 16)

        painter.setPen(QPen(QColor(self.breed["stroke"]), 3.0, Qt.SolidLine, Qt.RoundCap))
        painter.setBrush(Qt.NoBrush)

        if expr in ("deadpan", "introvert_calm_gaze"):
            painter.drawLine(QPointF(-5.0, 11.5), QPointF(5.0, 11.5))
        elif expr in ("glare", "grumpy", "tsundere_blush_glare", "pouty_hungry_cheeks"):
            frown = QPainterPath()
            frown.moveTo(-5.5, 13.5)
            frown.quadTo(0, 9.5, 5.5, 13.5)
            painter.drawPath(frown)
        elif expr in ("crying_tears", "dramatic_teary_wail", "opera_dramatic_vibrato", "brain_freeze_shock", "teary_chibi_beg"):
            wob_m = math.sin(self.anim_time * 18.0) * (2.5 if expr == "opera_dramatic_vibrato" else 1.5)
            painter.setBrush(QBrush(QColor("#38bdf8" if expr == "brain_freeze_shock" else "#fb7185")))
            painter.drawEllipse(QPointF(0, 13.0), 4.2 + abs(wob_m), 3.0 + abs(wob_m))
        elif expr in ("angry_hiss", "fierce_fangs", "valkyrie_heroic_fierce", "evil_grin", "starry_hyped_grin"):
            painter.setBrush(QBrush(QColor("#e11d48")))
            painter.drawRoundedRect(QRectF(-6.5, 9.5, 13.0, 6.5), 3.0, 3.0)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor("#ffffff")))
            painter.drawPolygon([QPointF(-5.0, 9.5), QPointF(-2.5, 9.5), QPointF(-3.8, 13.5)])
            painter.drawPolygon([QPointF(2.5, 9.5), QPointF(5.0, 9.5), QPointF(3.8, 13.5)])
        elif expr in ("drooling", "fish_daydream_eyes", "starving_sparkle_plead"):
            mouth = QPainterPath()
            mouth.moveTo(-6.5, 9.5)
            mouth.quadTo(-3.2, 14, 0, 9.5)
            mouth.quadTo(3.2, 14, 6.5, 9.5)
            painter.drawPath(mouth)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor("#38bdf8")))
            drop_len = 4.5 + abs(math.sin(self.anim_time * 5.5)) * 5.0
            painter.drawRoundedRect(QRectF(3.5, 11.0, 3.2, drop_len), 1.6, 1.6)
        elif expr in ("cat_smirk_fang", "cool_smirk_wink", "mischievous", "royal_monocle_smirk", "prankster_snicker"):
            smirk = QPainterPath()
            smirk.moveTo(-6.0, 11.0)
            smirk.quadTo(0, 14.5, 7.5 * self.direction, 8.5)
            painter.drawPath(smirk)
            if expr != "mischievous":
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor("#ffffff")))
                fx = 4.2 * self.direction
                painter.drawPolygon([QPointF(fx - 2.0, 10.5), QPointF(fx + 2.0, 10.5), QPointF(fx, 15.0)])
        elif st in ("drink_boba_tea", "boba_straw_slurp", "boba_pearl_chew", "boba_bubble_blow", "boba_cup_hug_sip", "boba_brain_freeze", "drink_boba_double_straw", "drink_boba_chew_dance", "drink_boba_happy_wiggle", "drink_boba_joy_spin", "drink_boba_slurp_spin_happy", "drink_boba_ecstasy_glow", "drink_boba_galaxy_slurp"):
            painter.setBrush(QBrush(QColor("#fb7185")))
            painter.drawEllipse(QPointF(0, 11.5), 3.5, 3.5)
            painter.save()
            painter.translate(10 * self.direction, 22)
            painter.setPen(QPen(QColor("#ec4899"), 4.0, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(QPointF(-8 * self.direction, -10), QPointF(0, 8))
            pearl_t = (self.anim_time * 4.5) % 1.0
            px = -8 * self.direction * pearl_t
            py = 8 - 18 * pearl_t
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor("#0f172a")))
            painter.drawEllipse(QPointF(px, py), 2.8, 2.8)
            painter.setPen(QPen(QColor("#1e293b"), 2.4))
            painter.setBrush(QBrush(QColor("#fde68a")))
            painter.drawRoundedRect(QRectF(-10, -2, 20, 22), 4, 4)
            painter.setBrush(QBrush(QColor("#7e22ce" if st == "drink_boba_galaxy_slurp" else "#d97706")))
            painter.drawRoundedRect(QRectF(-8, 4, 16, 14), 3, 3)
            painter.setBrush(QBrush(QColor("#0f172a")))
            for bpx, bpy in [(-4, 14), (0, 15), (4, 13)]:
                painter.drawEllipse(QPointF(bpx, bpy), 2.0, 2.0)
            painter.restore()
        elif st in DRINK_FAMILY or st in GROOM_FAMILY or st in MUTUAL_GROOM_STATES or st == "victory_wiggle" or expr in ("drink_lap_squint", "drink_milk_stache", "lick_lips_yummy"):
            mouth = QPainterPath()
            mouth.moveTo(-6, 9.5)
            mouth.quadTo(-3, 13, 0, 9.5)
            mouth.quadTo(3, 13, 6, 9.5)
            painter.drawPath(mouth)
            lap = (math.sin(self.anim_time * (20.0 if st in DRINK_FAMILY else 13.0)) + 1.0) * 0.5
            if lap > 0.14:
                painter.save()
                if st in MUTUAL_GROOM_STATES:
                    painter.translate(5 * self.direction, 10)
                    painter.rotate(-25 * self.direction)
                else:
                    painter.translate(0, 10)
                painter.setPen(QPen(QColor("#be123c"), 2.0))
                painter.setBrush(QBrush(QColor("#fb7185")))
                painter.drawRoundedRect(QRectF(-3.5, 0, 7.0, (4.5 + lap * 10.5) * t_ext), 3.0, 3.0)
                painter.restore()
        elif st in EAT_FAMILY or st in ("meow_serenade", "beg_opera_singer_solo") or expr in ("eat_nom_squeeze", "eat_savor_bliss", "eat_wide_chomp", "eat_chew_puff", "eat_starry_feast", "hamster_pouch_munch"):
            chomp = (math.sin(self.anim_time * (10.0 if st in ("meow_serenade", "beg_opera_singer_solo") else 18.0)) + 1.0) * 0.5
            painter.setBrush(QBrush(QColor("#fb7185")))
            painter.drawEllipse(QPointF(0, 12.5), 5.8, 2.2 + chomp * 5.8)
            if expr in ("eat_wide_chomp", "eat_starry_feast") and chomp > 0.35:
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor("#ffffff")))
                painter.drawPolygon([QPointF(-3.8, 9.5), QPointF(-1.5, 9.5), QPointF(-2.6, 13.0)])
                painter.drawPolygon([QPointF(1.5, 9.5), QPointF(3.8, 9.5), QPointF(2.6, 13.0)])
        elif st == "blep_sit" or expr in ("blep", "derp", "sassy_wink_tongue", "hyper_derp_cross", "pudding_wobble_eyes"):
            mouth = QPainterPath()
            mouth.moveTo(-6.5, 9.5)
            mouth.quadTo(-3.2, 14, 0, 9.5)
            mouth.quadTo(3.2, 14, 6.5, 9.5)
            painter.drawPath(mouth)
            painter.setPen(QPen(QColor("#be123c"), 1.8))
            painter.setBrush(QBrush(QColor("#fb7185")))
            painter.drawRoundedRect(QRectF(-3.2, 10.0, 6.4, 6.8 * t_ext), 3.0, 3.0)
        elif st in ("yawning", "stretch_morning_yawn", "stretch_twist_yawn", "sit_yawn_stretch_paw") or expr in ("yawn_wide", "sleepy_yawn_tears", "sleepy_teardrop_yawn"):
            painter.setBrush(QBrush(QColor("#e11d48")))
            painter.drawEllipse(QPointF(0, 14), 9.0, 8.5)
        else:
            mouth = QPainterPath()
            mouth.moveTo(-6.5, 9.5)
            mouth.quadTo(-3.2, 14.2, 0, 9.5)
            mouth.quadTo(3.2, 14.2, 6.5, 9.5)
            painter.drawPath(mouth)

        if st == "sun_bask_paw_shield":
            c_paw = QColor(self.breed["belly"] if self.breed["pattern"] != "solid" else self.breed["body"])
            painter.setPen(QPen(QColor(self.breed["stroke"]), 4.0))
            painter.setBrush(QBrush(c_paw))
            painter.drawRoundedRect(QRectF(-16, -12, 28, 10), 5, 5)
        elif st in ("sleep_bubble_snore", "belly_up_snore", "sleep_snore_puff", "sleep_jelly_blob", "glass_bubble_blow", "boba_bubble_blow") or expr == "sleepy_drool_bubble":
            bub_r = 6.5 + math.sin(self.anim_time * 2.6) * 3.5
            b_col = QColor(244, 114, 182, 165) if st == "boba_bubble_blow" else QColor(224, 242, 254, 135)
            painter.setPen(QPen(QColor(125, 211, 252, 210), 2.0))
            painter.setBrush(QBrush(b_col))
            painter.drawEllipse(QPointF(10 * self.direction, 6 - bub_r * 0.4), bub_r, bub_r)

        painter.restore()

    def draw_particles(self, painter, cx, cy):
        painter.save()
        for p in self.particles:
            painter.setOpacity(max(0.0, min(1.0, p["life"])))
            pt = p["type"]
            if pt == "milk_drop":
                painter.setPen(QPen(QColor("#cbd5e1"), 1.5))
                painter.setBrush(QBrush(QColor("#ffffff")))
                painter.drawEllipse(QPointF(cx + p["x"], cy + p["y"]), 4.0, 4.0)
            elif pt == "crumb":
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor("#d97706")))
                painter.drawEllipse(QPointF(cx + p["x"], cy + p["y"]), 3.5, 3.5)
            else:
                painter.setFont(QFont("Segoe UI Emoji", 15))
                sym_map = {
                    "heart": "❤️", "zzz": "💤", "water": "💦",
                    "star": "⭐", "dust": "💨", "music": "🎵",
                    "sparkle": "✨", "hungry_fish": "🐟",
                    "anger": "💢", "shock": "❗", "dizzy_star": "💫",
                    "idea_bulb": "💡"
                }
                painter.drawText(QPointF(cx + p["x"], cy + p["y"]), sym_map.get(pt, "✨"))

        if self.fsm.state == "ai_eureka_lightbulb_perk":
            pulse = abs(math.sin(self.anim_time * 8.0)) * 4.0
            painter.setOpacity(0.95)
            painter.setPen(QPen(QColor("#eab308"), 2.2))
            painter.setBrush(QBrush(QColor(254, 240, 138, 220)))
            painter.drawEllipse(QPointF(cx, cy - 68.0 - pulse), 10.0, 10.0)
            painter.setFont(QFont("Segoe UI Emoji", 14))
            painter.drawText(QPointF(cx - 10.0, cy - 62.0 - pulse), "💡")
        painter.restore()

    def pick_escape_target(self, other_cats=None):
        cx, _ = self.soft_body.center_body.position
        candidates = [random.uniform(160, self.screen_w - 160) for _ in range(5)]
        if other_cats:
            best_x = max(candidates, key=lambda c: min([abs(c - o.soft_body.center_body.position.x) for o in other_cats if o is not self] or [999.0]))
            self.target_x = best_x
        else:
            self.target_x = random.choice(candidates)

    def start_climbing(self, tx, ty):
        self.leave_container()
        self.release_grabbed_icon_safe()
        cx, cy = self.soft_body.center_body.position
        self.climb_target_x = max(80.0, min(self.screen_w - 80.0, tx))
        self.climb_target_y = max(90.0, min(self.screen_h - 120.0, ty))
        self.direction = 1 if self.climb_target_x >= cx else -1
        dist = math.hypot(self.climb_target_x - cx, self.climb_target_y - cy)
        c_style = self.pick_unique_state(CLIMB_FAMILY)
        self.fsm.change_state(c_style, max(1.2, min(4.5, dist / 145.0)), allow_unique_remap=False)
        self.jump_cooldown = 1.2

    def set_direction(self, new_dir, force=False):
        if new_dir == 0 or new_dir == self.direction:
            return
        if force or self.dir_flip_cooldown <= 0.0:
            self.direction = 1 if new_dir > 0 else -1
            self.dir_flip_cooldown = 0.42

    def start_jump_down(self, target_x=None, target_y=None):
        if self.is_dragging or self.current_container is not None:
            return False
        cx, cy = self.soft_body.center_body.position
        if cy >= self.screen_h - 120 and self.standing_on_cat is None:
            return False
        self.standing_on_cat = None
        self.grounded_time = 0.0
        self.peak_fall_vy = 260.0
        self.stack_cooldown = 1.6
        self.one_way_timer = 0.72
        self.soft_body.set_one_way_pass(True)
        if target_x is not None:
            dx = target_x - cx
            self.set_direction(1 if dx >= 0 else -1, force=True)
            hop_vx = max(-340.0, min(340.0, dx * 1.25))
            self.target_x = target_x
        else:
            hop_vx = self.direction * random.uniform(130.0, 200.0)
        self.soft_body.set_position(cx + self.direction * 10, cy + 14, hop_vx, 110.0)
        self.fsm.change_state("jump_down", 1.0, allow_unique_remap=False)
        self.jump_cooldown = 1.1
        self.drop_target_x = None
        return True

    def perform_backflip(self):
        if not self.can_jump():
            return False
        self.leave_container()
        cx, cy = self.soft_body.center_body.position
        self.grounded_time = 0.0
        self.peak_fall_vy = 320.0
        self.soft_body.set_one_way_pass(True)
        self.soft_body.set_position(cx, cy - 14, -self.direction * 90.0, -610.0)
        self.fsm.change_state("backflip", 0.72, allow_unique_remap=False)
        self.jump_cooldown = 1.3
        self.spawn_particle("star", 0, -20)
        return True

    def perform_super_jump(self, target_x=None, target_y=None):
        return self.perform_ultra_jump(target_x, target_y)

    def perform_pounce_catch(self, target_x, target_y):
        self.leave_container()
        cx, cy = self.soft_body.center_body.position
        dx = target_x - cx
        dy = target_y - cy
        self.set_direction(1 if dx >= 0 else -1, force=True)
        flight_t = max(0.36, min(0.72, math.hypot(dx, dy) / 560.0))
        vx = max(-680.0, min(680.0, dx / flight_t))
        vy = max(-1180.0, min(-340.0, (dy - 0.5 * 980.0 * (flight_t ** 2)) / flight_t))
        self.standing_on_cat = None
        self.grounded_time = 0.0
        self.peak_fall_vy = 280.0
        self.soft_body.set_one_way_pass(True)
        self.soft_body.set_position(cx, cy - 12, vx, vy)
        self.fsm.change_state("pounce_catch", flight_t + 0.20, allow_unique_remap=False)
        self.jump_cooldown = 1.0
        self.spawn_particle("dust", 0, 18)

    def perform_wall_parkour(self):
        self.leave_container()
        cx, cy = self.soft_body.center_body.position
        bounce_dir = 1 if cx < self.screen_w * 0.5 else -1
        self.set_direction(bounce_dir, force=True)
        self.grounded_time = 0.0
        self.peak_fall_vy = 360.0
        self.soft_body.set_one_way_pass(True)
        self.soft_body.set_position(cx + bounce_dir * 18, cy - 16, bounce_dir * 360.0, -640.0)
        self.fsm.change_state("wall_parkour", 0.75, allow_unique_remap=False)
        self.jump_cooldown = 1.3
        self.spawn_particle("sparkle", 0, 10)
        return True

    def seek_desktop_icon_play(self, force_heist=False):
        if not self.icon_mgr or not self.icon_mgr.enabled:
            return False
        cx, cy = self.soft_body.center_body.position
        is_organizer = self.has_trait("icon_organizer") and not force_heist
        if hasattr(self.icon_mgr, "get_icon_for_cat"):
            ic = self.icon_mgr.get_icon_for_cat(cx, cy, organizer_mode=is_organizer)
        elif hasattr(self.icon_mgr, "get_random_icon_target"):
            ic = self.icon_mgr.get_random_icon_target(cx, cy)
        else:
            ic = None
        if not ic:
            return False
        self.icon_target = ic
        self.icon_organizer_mode = is_organizer
        self.target_x = ic["x"]
        self.icon_nudge_cooldown = 5.0 if (self.has_trait("icon_thief") or self.has_trait("icon_organizer") or self.has_trait("mischievous")) else 8.5
        if cy - ic["y"] > 130.0 and self.can_jump() and random.random() < 0.55:
            self.perform_pounce(ic["x"], ic["y"] + 16.0, style="jump_wave_two_paws")
            return True
        self.fsm.change_state("seeking_icon", 4.5, allow_unique_remap=False)
        return True

    def begin_carrying_icon(self):
        if not self.icon_mgr or not self.icon_target:
            self.release_grabbed_icon_safe()
            self.fsm.change_state(self.pick_unique_state(SIT_FAMILY), 5.0, allow_unique_remap=False)
            return
        cx, cy = self.soft_body.center_body.position
        is_org = getattr(self, "icon_organizer_mode", False) or self.has_trait("icon_organizer")
        is_thief = self.has_trait("icon_thief") or self.has_trait("mischievous")
        carry_prob = 0.88 if (is_org or is_thief) else 0.50

        if random.random() < carry_prob and hasattr(self.icon_mgr, "grab_icon") and self.icon_mgr.grab_icon(self.cat_id, cx, cy, self.icon_target):
            self.grabbed_icon = self.icon_target
            self.heist_hold_timer = 0.0
            if is_org and hasattr(self.icon_mgr, "get_neat_corner_slot"):
                dest = self.icon_mgr.get_neat_corner_slot(exclude_idx=self.icon_target.get("idx", -1))
                self.target_x = dest[0]
                self.icon_heist_dest = dest
            elif hasattr(self.icon_mgr, "get_chaotic_target"):
                dest = self.icon_mgr.get_chaotic_target(cx, cy)
                self.target_x = dest[0]
                self.icon_heist_dest = dest
            else:
                self.pick_random_target()
            self.fsm.change_state("carrying_icon", 3.5, allow_unique_remap=False)
            return

        self.release_grabbed_icon_safe()
        self.icon_mgr.nudge_icon_near(cx, cy, self.direction * random.randint(45, 95), random.randint(-35, 35))
        self.spawn_particle("sparkle", 24 * self.direction, -10)
        self.fsm.change_state(random.choice(["icon_tap_play", "nudge_icon"]), 1.8, allow_unique_remap=False)

    def finish_icon_heist(self):
        self.release_grabbed_icon_safe()
        self.target_x = None
        self.spawn_particle("sparkle", 0, -32)
        self.fsm.change_state("proud_sit", 4.0, allow_unique_remap=False)

    def enforce_screen_bounds(self):
        cx, cy = self.soft_body.center_body.position
        vx, vy = self.soft_body.center_body.velocity
        if math.isnan(cx) or math.isnan(cy) or math.isinf(cx) or math.isinf(cy):
            self.soft_body.set_position(self.screen_w * 0.5, self.screen_h * 0.5, 0.0, 0.0)
            self.soft_body.reset_nodes_exact()
            return
        if math.isnan(vx) or math.isnan(vy) or math.isinf(vx) or math.isinf(vy):
            vx, vy = 0.0, 0.0
        vx = max(-1800.0, min(1800.0, vx))
        vy = max(-2000.0, min(2000.0, vy))

        margin = 42.0
        clamped_x = max(margin, min(self.screen_w - margin, cx))
        clamped_y = max(48.0, min(self.screen_h - 48.0, cy))
        if abs(clamped_x - cx) > 1.0 or abs(clamped_y - cy) > 1.0:
            new_vx = -vx * 0.5 if abs(clamped_x - cx) > 1.0 else vx
            new_vy = 0.0 if clamped_y < cy else vy
            self.soft_body.set_position(clamped_x, clamped_y, new_vx, new_vy)
        else:
            self.soft_body.center_body.velocity = (vx, vy)

    def perform_double_flip(self):
        if not self.can_jump():
            return False
        self.leave_container()
        cx, cy = self.soft_body.center_body.position
        self.grounded_time = 0.0
        self.peak_fall_vy = 450.0
        self.soft_body.set_one_way_pass(True)
        self.soft_body.set_position(cx, cy - 16, -self.direction * 105.0, -720.0)
        self.fsm.change_state("double_flip", 0.92, allow_unique_remap=False)
        self.jump_cooldown = 1.5
        self.spawn_particle("star", -12, -24)
        self.spawn_particle("star", 12, -24)
        return True

    def has_trait(self, t_key):
        return t_key == self.trait_type or t_key in getattr(self, "traits", [])

    def trigger_smart_hunger_behavior(self):
        cx, cy = self.soft_body.center_body.position
        mx, my = getattr(self, "last_mouse_pos", (self.screen_w * 0.5, cy))
        if abs(mx - cx) > 130.0 and not self.is_on_perch() and random.random() < 0.36:
            offset = -45.0 if mx >= cx else 45.0
            self.target_x = max(90.0, min(self.screen_w - 90.0, mx + offset))
            self.set_direction(1 if mx >= cx else -1, force=True)
            self.fsm.change_state("walk_hungry_food_search", random.uniform(3.2, 5.2), allow_unique_remap=False)
            return
        self.set_direction(1 if mx >= cx else -1, force=True)
        beg_pool = BEG_FAMILY + ["sit_hunger_drool_watch", "ai_food_radar_scan", "ai_cursor_hypnosis_beg"]
        chosen_beg = self.pick_unique_state(beg_pool)
        self.fsm.change_state(chosen_beg, random.uniform(4.5, 7.2), allow_unique_remap=False)

    def sanitize_stats_and_memory(self):
        for k in ("hunger", "happiness", "energy", "hygiene"):
            val = self.stats.get(k, 85.0)
            if not isinstance(val, (int, float)) or math.isnan(val) or math.isinf(val):
                val = 85.0
            self.stats[k] = max(0.0, min(100.0, float(val)))
        if hasattr(self, "state_play_counts") and len(self.state_play_counts) > 400:
            top_s = sorted(self.state_play_counts.items(), key=lambda x: x[1], reverse=True)[:300]
            self.state_play_counts = dict(top_s)
        if hasattr(self, "expr_play_counts") and len(self.expr_play_counts) > 120:
            top_e = sorted(self.expr_play_counts.items(), key=lambda x: x[1], reverse=True)[:90]
            self.expr_play_counts = dict(top_e)

    def gain_ai_xp(self, amount=1.0):
        if not hasattr(self, "ai_memory") or not isinstance(self.ai_memory, dict):
            self.ai_memory = {"xp": 0.0, "level": 1, "mood_state": "playful", "item_preferences": {}, "social_bonds": {}, "bestie_name": ""}
        cur_xp = float(self.ai_memory.get("xp", 0.0)) + float(amount)
        if math.isnan(cur_xp) or math.isinf(cur_xp):
            cur_xp = 0.0
        self.ai_memory["xp"] = min(999999.0, cur_xp)
        new_lvl = max(1, min(99, 1 + int(cur_xp // 65.0)))
        if new_lvl > int(self.ai_memory.get("level", 1)):
            self.ai_memory["level"] = new_lvl
            self.spawn_particle("star", 0, -46)

    def record_item_preference(self, item_type, boost=2.5):
        if not hasattr(self, "ai_memory") or not isinstance(self.ai_memory, dict):
            return
        prefs = self.ai_memory.setdefault("item_preferences", {})
        prefs[item_type] = min(100.0, float(prefs.get(item_type, 10.0)) + boost)
        self.gain_ai_xp(2.0)

    def record_social_bond(self, other_cat, boost=4.0):
        if other_cat is None or not hasattr(self, "ai_memory") or not isinstance(self.ai_memory, dict):
            return
        bonds = self.ai_memory.setdefault("social_bonds", {})
        key = str(getattr(other_cat, "name", f"Cat_{getattr(other_cat, 'cat_id', 0)}"))
        bonds[key] = min(100.0, float(bonds.get(key, 15.0)) + boost)
        if bonds:
            best_k = max(bonds.items(), key=lambda x: x[1])[0]
            self.ai_memory["bestie_name"] = best_k
        self.gain_ai_xp(3.0)

    def sanitize_stats_and_memory(self):
        for k in ("hunger", "happiness", "energy", "hygiene"):
            val = self.stats.get(k, 85.0)
            if not isinstance(val, (int, float)) or math.isnan(val) or math.isinf(val):
                val = 85.0
            self.stats[k] = max(0.0, min(100.0, float(val)))
        if hasattr(self, "state_play_counts") and len(self.state_play_counts) > 400:
            top_s = sorted(self.state_play_counts.items(), key=lambda x: x[1], reverse=True)[:300]
            self.state_play_counts = dict(top_s)
        if hasattr(self, "expr_play_counts") and len(self.expr_play_counts) > 120:
            top_e = sorted(self.expr_play_counts.items(), key=lambda x: x[1], reverse=True)[:90]
            self.expr_play_counts = dict(top_e)

    def gain_ai_xp(self, amount=1.0):
        if not hasattr(self, "ai_memory") or not isinstance(self.ai_memory, dict):
            self.ai_memory = {"xp": 0.0, "level": 1, "mood_state": "playful", "item_preferences": {}, "social_bonds": {}, "bestie_name": ""}
        cur_xp = float(self.ai_memory.get("xp", 0.0)) + float(amount)
        if math.isnan(cur_xp) or math.isinf(cur_xp):
            cur_xp = 0.0
        self.ai_memory["xp"] = min(999999.0, cur_xp)
        new_lvl = max(1, min(99, 1 + int(cur_xp // 65.0)))
        if new_lvl > int(self.ai_memory.get("level", 1)):
            self.ai_memory["level"] = new_lvl
            self.spawn_particle("star", 0, -46)

    def record_item_preference(self, item_type, boost=2.5):
        if not hasattr(self, "ai_memory") or not isinstance(self.ai_memory, dict):
            return
        prefs = self.ai_memory.setdefault("item_preferences", {})
        prefs[item_type] = min(100.0, float(prefs.get(item_type, 10.0)) + boost)
        self.gain_ai_xp(2.0)

    def record_social_bond(self, other_cat, boost=4.0):
        if other_cat is None or not hasattr(self, "ai_memory") or not isinstance(self.ai_memory, dict):
            return
        bonds = self.ai_memory.setdefault("social_bonds", {})
        key = str(getattr(other_cat, "name", f"Cat_{getattr(other_cat, 'cat_id', 0)}"))
        bonds[key] = min(100.0, float(bonds.get(key, 15.0)) + boost)
        if bonds:
            best_k = max(bonds.items(), key=lambda x: x[1])[0]
            self.ai_memory["bestie_name"] = best_k
        self.gain_ai_xp(3.0)

    def gain_ai_xp(self, amount=1.0):
        if not hasattr(self, "ai_memory") or not isinstance(self.ai_memory, dict):
            self.ai_memory = {"xp": 0.0, "level": 1, "mood_state": "playful", "item_preferences": {}, "social_bonds": {}, "bestie_name": ""}
        cur_xp = float(self.ai_memory.get("xp", 0.0)) + float(amount)
        self.ai_memory["xp"] = cur_xp
        new_lvl = max(1, min(99, 1 + int(cur_xp // 65.0)))
        if new_lvl > int(self.ai_memory.get("level", 1)):
            self.ai_memory["level"] = new_lvl
            self.spawn_particle("star", 0, -46)

    def record_item_preference(self, item_type, boost=2.5):
        if not hasattr(self, "ai_memory") or not isinstance(self.ai_memory, dict):
            return
        prefs = self.ai_memory.setdefault("item_preferences", {})
        prefs[item_type] = min(100.0, float(prefs.get(item_type, 10.0)) + boost)
        self.gain_ai_xp(2.0)

    def record_social_bond(self, other_cat, boost=4.0):
        if other_cat is None or not hasattr(self, "ai_memory") or not isinstance(self.ai_memory, dict):
            return
        bonds = self.ai_memory.setdefault("social_bonds", {})
        key = str(getattr(other_cat, "name", f"Cat_{getattr(other_cat, 'cat_id', 0)}"))
        bonds[key] = min(100.0, float(bonds.get(key, 15.0)) + boost)
        if bonds:
            best_k = max(bonds.items(), key=lambda x: x[1])[0]
            self.ai_memory["bestie_name"] = best_k
        self.gain_ai_xp(3.0)

    def release_grabbed_icon_safe(self):
        if self.icon_mgr is not None:
            cx, cy = self.soft_body.center_body.position
            drop_y = self.icon_heist_dest[1] if getattr(self, "icon_heist_dest", None) else cy
            if hasattr(self.icon_mgr, "release_grabbed_icon"):
                try:
                    self.icon_mgr.release_grabbed_icon(self.cat_id, cx, drop_y)
                except Exception:
                    pass
        self.grabbed_icon = None
        self.icon_target = None
        self.icon_heist_dest = None
        self.heist_hold_timer = 0.0
