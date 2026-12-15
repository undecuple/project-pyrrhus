/* Player gameplay settings (ENHANCEMENT, all off / original by default): aim_assist, crouch_toggle,
 * cover_toggle, motion (valves and charges; kz2_motion.h). Home: gameplay.ini beside keybinds.ini ([gameplay] section; display.ini
 * belongs to the display settings and the Display page's port rows, kz2_port_settings.cpp, and keybinds.ini to the capture
 * page; this file is only ever read). KZ2_AIM_ASSIST, KZ2_CROUCH_TOGGLE, KZ2_COVER_TOGGLE win for one run.
 * Pure logic (no guest memory) so tools/runtime/test_gameplay.sh tests it on the host; the guest glue (hooks on the
 * game's functions, addresses in comments) is in kz2_ppu_overrides.cpp. */
#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

enum { KZ2_AIM_AUTO = 0, KZ2_AIM_ON = 1, KZ2_AIM_OFF = 2 };

typedef struct {
    int aim_assist;     /* KZ2_AIM_* (default auto) */
    int crouch_toggle;  /* 0/1 (default 0) */
    int cover_toggle;   /* 0/1 (default 0) */
    /* [mouse] (ENHANCEMENT; model from Project Helghast's patch 2099, MIT): */
    int   mouse_look;   /* mouse_look 0/1 (default 1); KZ2_MOUSE_LOOK */
    float mouse_sens;   /* mouse_sensitivity, a factor on mouse_yaw (default 2.5); KZ2_MOUSE_SENS */
    float mouse_zoom;   /* mouse_zoom_sensitivity, extra factor while zoomed (default 1.0); KZ2_MOUSE_ZOOM_SENS */
    float mouse_yaw;    /* mouse_yaw, degrees per count at sensitivity 1 (default 0.022, Quake/Source m_yaw); KZ2_MOUSE_YAW */
    int   mouse_invert; /* mouse_invert_y 0/1 (default 0); KZ2_MOUSE_INVERT */
    /* an earlier change (ENHANCEMENT): */
    int   motion;       /* motion = auto|on|off, KZ2_MOTION_* in kz2_motion.h (default auto); KZ2_MOTION */
    /* an earlier change (ENHANCEMENT; from KZ3 patch 4028): the UDP port of a DSU (cemuhook) motion server on 127.0.0.1, 0 = off
     * (default). dsu_port = 0|off, on (= 26760, the cemuhook default) or 1024..65535; KZ2_DSU_PORT. cellPad patch 6062. */
    int   dsu_port;
    /* an earlier change (ENHANCEMENT): a factor on the game's own aim assist, 0..4, 1 = the game's
     * strength (default: nothing changes). It scales the softlock slowdown (the aim-cone factor f -> 1 - s(1 - f),
     * clamped to 0..1) and the pull (the stick change the pull adds, times s). aim_assist_strength,
     * KZ2_AIM_ASSIST_STRENGTH. 0 leaves the game's stick smoother on and every target help at nothing. */
    float aim_strength;
    /* [audio] (issue #119, D76; ENHANCEMENT): stereo = auto | 0 | 1; KZ2_AUDIO_STEREO. 1: the audio output queries say
     * "stereo TV" (patch 6111), so the game mixes for two channels itself; 0: they say 5.1/7.1 and cellAudio folds the
     * game's 5.1 mix down to stereo (the port's behaviour up to 0.1.14); auto (-1, the written default): the build's
     * default, KZ2_AUDIO_STEREO_DEFAULT. */
    int   audio_stereo;
} kz2_gameplay_cfg;

/* The build's default for [audio] stereo = auto: 0 = surround reported (5.1 folded to stereo), 1 = stereo reported.
 * ENHANCEMENT, issue #119: changing the default is this one line. 1 since an earlier change (D76 had it off
 * until a live check): the game makes its own stereo mix. Not yet heard in the game. */
#define KZ2_AUDIO_STEREO_DEFAULT 1

#define KZ2_DSU_PORT_DEFAULT 26760   /* the port DSU servers (DS4Windows, SteamDeckGyroDSU, ...) listen on by default */

#define KZ2_MOUSE_SENS_DEF 2.5f
#define KZ2_MOUSE_YAW_DEF  0.022f

/* "auto"/"on"/"off" (case-insensitive; also 1/0/true/false/yes/no for on/off) -> KZ2_AIM_*; NULL, "" or anything else -> -1. */
int kz2_gp_parse_aim(const char* s);
/* motion: "auto"/"on"/"off" (also 1/0/true/false/yes/no for on/off) -> KZ2_MOTION_* (kz2_motion.h); else -1. */
int kz2_gp_parse_motion(const char* s);
/* KZ2_MOTION (NULL = unset) overrides the file; a bad value is ignored and counted. */
int kz2_gp_apply_motion_env(kz2_gameplay_cfg* c, const char* motion);
/* dsu_port: a boolean off (0/off/false/no) -> 0, a boolean on (1/on/true/yes) -> KZ2_DSU_PORT_DEFAULT, a decimal
 * 1024..65535 -> that port; NULL, "" or anything else (a port under 1024, a word) -> -1. */
int kz2_gp_parse_dsu(const char* s);
/* KZ2_DSU_PORT (NULL = unset) overrides the file; a bad value is ignored and counted. */
int kz2_gp_apply_dsu_env(kz2_gameplay_cfg* c, const char* port);
/* "0"/"1"/"on"/"off"/"true"/"false"/"yes"/"no" -> 0/1; NULL, "" or anything else -> -1. */
int kz2_gp_parse_bool(const char* s);
/* Defaults, then the [gameplay] section of an ini text (other sections ignored; "key = value", '#'/';' comments, a bad
 * value keeps the default and is counted). Returns the number of bad values. */
int kz2_gp_ini_parse(const char* text, kz2_gameplay_cfg* c);
/* Environment values (NULL = unset) override the file; a bad value is ignored and counted. */
int kz2_gp_apply_env(kz2_gameplay_cfg* c, const char* aim, const char* crouch, const char* cover);

/* Mouse environment values (NULL = unset: KZ2_MOUSE_LOOK, _SENS, _ZOOM_SENS, _YAW, _INVERT) override the file; a bad value
 * is ignored and counted. */
int kz2_gp_apply_mouse_env(kz2_gameplay_cfg* c, const char* look, const char* sens, const char* zoom, const char* yaw,
                           const char* invert);
/* Radians per count = sensitivity x degrees per count x pi/180 (no acceleration: the same factor for every speed). */
float kz2_mouse_rad_per_count(const kz2_gameplay_cfg* c);
/* One look update's mouse turn in radians: dyaw > 0 = mouse right, dpitch > 0 = mouse up (down with invert_y). */
void kz2_mouse_angles(const kz2_gameplay_cfg* c, int dx, int dy, int zoomed, float* dyaw, float* dpitch);
/* The soldier turns by a yaw RATE (SoldierJoystickController +0xF8, in stick units): the game's yaw-rate getter @0x167CF0
 * returns rate x turn speed (HumanoidResource +0x2A8, degrees per second) x pi/180, integrated over the update's dt. The
 * rate that turns by dyaw radians in one update: dyaw / (turn x pi/180 x dt); 0 when turn x dt is not usable. */
float kz2_mouse_rate_for(float dyaw, float turn_deg_s, float dt);
/* pitch + dpitch, clamped to [pmin, pmax] when that is a valid range (the game's limits E+0x1A4 / E+0x1A8). */
float kz2_mouse_pitch(float pitch, float dpitch, float pmin, float pmax);
/* Issue #124: the mounted gun and the follow camera keep absolute angles (yaw, pitch in radians) that their own update
 * then moves by the stick, wraps and limits. One update's mouse turn added to them: mouse right turns right = yaw
 * DOWN (the stick's x is negated before it is added: 0x1020C0 / 0xBF368, as the soldier's rate is positive to the
 * left), mouse up = pitch UP (dpitch > 0, as on foot; invert_y is in kz2_mouse_angles). */
void kz2_mouse_mount_add(float* yaw, float* pitch, float dyaw, float dpitch);

/* Issue #124, an earlier change: the EXO (ExoSkeletonJoystickController) keeps no absolute yaw. Its update @0x22CF60 turns the
 * stick's x into a body turn rate (C+0x114 = -x x ...), and ExoSkeletonMover's update @0x228A40 adds one heading step
 * f31 = rate x 1/15 to the heading of the body's direction (0x589A0's result, `fadds f1,f1,f31` @0x228ED0). The mouse's
 * turn is added to that step: mouse right turns right = heading DOWN (the same sign as kz2_mouse_mount_add's yaw). A
 * non-finite dyaw leaves the step as it is. */
float kz2_mouse_exo_step(float step, float dyaw);

/* The EXO's mouse yaw waits from the controller update (where the counts are taken) to the mover's next heading step.
 * One slot, keyed by the controller: add() starts over when the controller differs or the slot is older than `maxage`
 * seconds; take() returns the yaw only for the same controller within `maxage` and empties the slot (else 0). */
typedef struct { uint32_t C; float yaw; double t; } kz2_exo_yaw;
void  kz2_exo_yaw_add(kz2_exo_yaw* p, uint32_t C, float dyaw, double now, double maxage);
float kz2_exo_yaw_take(kz2_exo_yaw* p, uint32_t C, double now, double maxage);

/* Mouse counts shared by look readers that each read the whole right stick in one game update (the EXO's controller
 * and its follow camera in third person: the stick reaches both, the mouse counts are taken once). A reader k takes:
 * the counts newly read from the device (raw) go to every reader that took within `window` seconds (k included), a
 * reader idle for longer drops what it held; k's sum is returned and emptied. */
#define KZ2_MOUSE_SHARE_N 2
typedef struct { int dx[KZ2_MOUSE_SHARE_N], dy[KZ2_MOUSE_SHARE_N]; double seen[KZ2_MOUSE_SHARE_N]; int init; } kz2_mouse_share;
void kz2_mouse_share_take(kz2_mouse_share* s, int k, double now, double window, int raw_dx, int raw_dy, int* dx, int* dy);

/* Last look device for aim_assist=auto (Project Helghast's rule: no assist while the mouse drives the look). A look
 * update with mouse counts makes it the mouse; a right stick (pad or keyboard keys) past `dead` makes it the stick. */
typedef struct { int mouse; } kz2_look_src;
void kz2_look_note(kz2_look_src* s, float stick_x, float stick_y, float dead, int mouse_moved);

/* Aim assist is on? auto = on unless the look comes from the mouse (kz2_look_src.mouse). */
int kz2_gp_aim_on(const kz2_gameplay_cfg* c, int look_is_mouse);
/* what UpdateLook's ApplyInputModifier does. KZ2_AIM_MODE_SKIP: not run (the mouse looks and the assist is
 * auto or off: the smoother's ramp-in is the pad's, a mouse needs none; unchanged since an earlier change); KZ2_AIM_MODE_FULL:
 * the game's assist (scaled by aim_strength); KZ2_AIM_MODE_SMOOTH: a pad looks and aim_assist = off: the modifier runs
 * for its stick smoother only, the softlock search leaves no target and the aim cone returns 1 (no slowdown, no pull). */
enum { KZ2_AIM_MODE_SKIP = 0, KZ2_AIM_MODE_FULL = 1, KZ2_AIM_MODE_SMOOTH = 2 };
int kz2_gp_aim_mode(const kz2_gameplay_cfg* c, int look_is_mouse);
/* aim_assist_strength: a finite number 0..4 -> that; NULL, "", a word, < 0 or > 4 -> -1. */
float kz2_gp_parse_strength(const char* s);
/* KZ2_AIM_ASSIST_STRENGTH (NULL = unset) overrides the file; a bad value is ignored and counted. */
int kz2_gp_apply_strength_env(kz2_gameplay_cfg* c, const char* s);
/* [audio] stereo: "auto" -> -1, a boolean -> 0/1; NULL, "" or anything else -> -2. */
int kz2_gp_parse_stereo(const char* s);
/* KZ2_AUDIO_STEREO (NULL or "" = unset) overrides the file; a bad value is ignored and counted. */
int kz2_gp_apply_audio_env(kz2_gameplay_cfg* c, const char* stereo);
/* The resolved choice: 1 = report stereo output, 0 = report surround (auto = KZ2_AUDIO_STEREO_DEFAULT). */
int kz2_gp_audio_stereo(const kz2_gameplay_cfg* c);
/* The aim-cone factor (1 = no slowdown) at strength s: 1 - s (1 - f), clamped to 0..1; s = 1 returns f unchanged. */
float kz2_aim_scale_cone(float f, float s);
/* The pull's stick change at strength s: d x s; s = 1 returns d unchanged. */
float kz2_aim_scale_pull(float d, float s);
/* The UpdateLook call sites (return addresses, per EBOOT) of ApplyInputModifier / the shoot-zoom assist helper. A call
 * is skipped only when the assist is off AND its return address is one of these; the other callers (follow camera,
 * mounted gun) and the sprint slowdown (the modifier pointer is never touched) are not. */
int kz2_gp_aim_skip(int aim_on, uint32_t lr, const uint32_t* sites, int nsites);

/* Aim assist diagnostics (KZ2_AIM_LOG=1, off by default): what ApplyInputModifier @0x2F0120 and the target
 * search under it see in one window of look updates. Fed by the guest glue in kz2_ppu_overrides.cpp; pure so the host
 * test checks the counting and the line. "gather" = the candidate gather @0x2F9F50 (candidates after the range/cone test),
 * "find" = the target finder @0x2FAF70 (1 = a candidate passed the line-of-sight ray), "cone" = the aim-cone factor
 * @0x2EFC88 (1 = no target, < 1 = slow the stick), M+0x10 / M+0x0C = the modifier's rate-limited slowdown and softlock
 * factors after the call. */
typedef struct {
    unsigned mod, edits;            /* modifier calls at UpdateLook's site; calls that changed the stick */
    float max_in, max_dx;           /* largest |stick| in, largest |out - in| */
    float min_m10, max_m0c;         /* slowdown factor (1 = none), softlock factor (0 = none) */
    unsigned gather, gather_hit;    /* gather calls; calls with >= 1 candidate */
    unsigned cand_max, ents_max;    /* most candidates in one call; most entities in the game's list */
    unsigned find, found;           /* finder calls; calls that returned a target */
    unsigned cone, cone_lt1;        /* aim-cone calls; calls with a factor < 1 */
    float min_cone;
    unsigned soft, soft_found;      /* softlock search @0x2EFEB8 calls; calls that left a target (it gates the slowdown) */
} kz2_aim_stats;
void kz2_aim_stats_reset(kz2_aim_stats* s);
void kz2_aim_stats_mod(kz2_aim_stats* s, float x0, float y0, float x1, float y1, float m10, float m0c);
void kz2_aim_stats_gather(kz2_aim_stats* s, unsigned candidates, unsigned entities);
void kz2_aim_stats_find(kz2_aim_stats* s, int found);
void kz2_aim_stats_cone(kz2_aim_stats* s, float factor);
void kz2_aim_stats_soft(kz2_aim_stats* s, int found);
/* One "[aim] ..." summary line (no newline) into buf; returns its length. */
int kz2_aim_stats_line(const kz2_aim_stats* s, const char* aim_state, char* buf, int cap);
/* The first look update's line: "look device at start: stick (aim assist on, aim_assist auto)". */
int kz2_look_start_line(const kz2_gameplay_cfg* c, int look_is_mouse, char* buf, int cap);

/* Cover toggle latch. The game asks "is cover held" (held(11)) once per frame at one call site; with the toggle the
 * latch replaces the held bit. begin() before the game's cover function, held() at the query, end() after it. */
typedef struct { int latch; int queried; int found; } kz2_cover_latch;
void kz2_cover_begin(kz2_cover_latch* l);
/* The value to return for the held query. A sprint or jump press clears the latch (as the crouch toggle does), a cover
 * press flips it. enabled == 0: returns orig_held and keeps no state. */
int  kz2_cover_held(kz2_cover_latch* l, int enabled, int orig_held, int pressed_cover, int pressed_sprint, int pressed_jump);
/* The cover finder's result at its call site (0 = no cover near). */
void kz2_cover_found(kz2_cover_latch* l, int found);
/* After the cover function: the latch is dropped when the finder found nothing or was not reached at all (cover not
 * allowed this frame: weapon, input disabled), so a new wall never grabs the player later. */
void kz2_cover_end(kz2_cover_latch* l);

/* The settings of this run: defaults, gameplay.ini (Windows only: beside keybinds.ini; absent is fine), then the
 * KZ2_* variables. Read once on first use; one "[gameplay]" line on stderr says what was chosen and from where. */
const kz2_gameplay_cfg* kz2_gameplay_get(void);

#ifdef __cplusplus
}
#endif
