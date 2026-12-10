/* Killzone 2 port, an earlier change: host bodies for the walker's render-state setters and the command context's
 * buffer-full wrapper (port/kz2/ppu_overrides.txt rows 00399E98 .. 00398480; 1.29 EBOOT only). The logic and the
 * method table are in kz2_walk_state.h; this file is the glue: the mode, guest memory, the lifted bodies, the flip
 * count, thread names and the [walk-state] lines.
 *
 * KZ2_WALK_STATE_FILTER=0 (default, also unset or any other value): every override calls its lifted body and
 * returns; nothing else runs (one load and branch per call), so the ring is the one the lift writes today.
 * =1: the C setters with the per-context shadow (ENHANCEMENT: repeated render-state writes left out).
 * =2: the lifted setters run unchanged; their words are checked against the C setters and every call is counted.
 * Modes 1 and 2 print "[walk-state]" lines every 10 s and at exit (format: kz2_walk_state.h kz2_ws_print,
 * the RE notes "An earlier change"). */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <chrono>
#include <mutex>

#include "ppu_overrides.h"   /* ppu_recomp.h + the PPU_OVERRIDE_* announcements */

#if defined(PPU_OVERRIDE_00398480) && defined(PPU_OVERRIDE_00399E98) && defined(PPU_OVERRIDE_00399920) && \
    defined(PPU_OVERRIDE_0039B5E8) && defined(PPU_OVERRIDE_0039B568) && defined(PPU_OVERRIDE_00399898) && \
    defined(PPU_OVERRIDE_00399340) && defined(PPU_OVERRIDE_00399C30) && defined(PPU_OVERRIDE_00399B78) && \
    defined(PPU_OVERRIDE_00399AE0) && defined(PPU_OVERRIDE_00399CC8) && defined(PPU_OVERRIDE_00399DE8)

#ifdef _WIN32
#include <windows.h>
#endif

extern "C" unsigned cellGcm_flip_request_count(void);                 /* libs/video/cellGcmSys.c */
extern "C" const char* ppu_thread_name_for_os_tid(unsigned long os_tid);   /* runtime/syscalls/sys_ppu_thread.c */
extern "C" PPU_THREAD_LOCAL void (*g_trampoline_fn)(void*);

static void kz2_ws_drain(ppu_context* ctx)
{
    while (g_trampoline_fn) { void (*f)(void*) = g_trampoline_fn; g_trampoline_fn = 0; f(ctx); }
}

/* The wrapper @0x00398480(ctx, words) called from a C setter: a 0x70-byte frame below r1 as the original setter has
 * one, so the callee's LR save lands in it; lr = the setter's entry (diagnostics only). */
static uint32_t kz2_ws_flush(ppu_context* c, uint32_t ctxea, uint32_t n, uint32_t setter)
{
    const uint64_t sp = c->gpr[1], lr = c->lr;
    c->gpr[1] = sp - 0x70;
    vm_write64(c->gpr[1], sp);
    c->gpr[3] = ctxea; c->gpr[4] = n; c->lr = setter;
    func_00398480(c); kz2_ws_drain(c);
    const uint32_t r = (uint32_t)c->gpr[3];
    c->gpr[1] = sp; c->lr = lr;
    return r;
}
static void kz2_ws_lifted(ppu_context* c, int id);
static thread_local uint32_t t_ws_setter;   /* the setter running on this thread (for the flush's lr) */

static uint64_t kz2_ws_now_ms(void)
{
    static const auto t0 = std::chrono::steady_clock::now();
    return (uint64_t)std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - t0).count();
}

#define KZ2_WS_RD(ea) vm_read32(ea)
#define KZ2_WS_WR(ea, v) vm_write32((ea), (v))
#define KZ2_WS_FLUSH(g, ctx, n) kz2_ws_flush((ppu_context*)(g), (ctx), (n), t_ws_setter)
#define KZ2_WS_CALL_LIFTED(g, id) kz2_ws_lifted((ppu_context*)(g), (id))
#define KZ2_WS_FLIPS() ((uint32_t)cellGcm_flip_request_count())
#define KZ2_WS_NOW_MS() kz2_ws_now_ms()
#include "kz2_walk_state.h"

static void kz2_ws_lifted(ppu_context* c, int id)
{
    switch (id) {
    case KZ2_WS_E98:  func_00399E98__lifted(c); break;
    case KZ2_WS_920:  func_00399920__lifted(c); break;
    case KZ2_WS_B5E8: func_0039B5E8__lifted(c); break;
    case KZ2_WS_B568: func_0039B568__lifted(c); break;
    case KZ2_WS_898:  func_00399898__lifted(c); break;
    case KZ2_WS_340:  func_00399340__lifted(c); break;
    case KZ2_WS_C30:  func_00399C30__lifted(c); break;
    case KZ2_WS_B78:  func_00399B78__lifted(c); break;
    case KZ2_WS_AE0:  func_00399AE0__lifted(c); break;
    case KZ2_WS_CC8:  func_00399CC8__lifted(c); break;
    default:          func_00399DE8__lifted(c); break;
    }
    kz2_ws_drain(c);
}

static int g_ws_mode = -1;
static std::mutex g_ws_print_mu;
static uint64_t g_ws_next_ms, g_ws_t0_ms;
static uint32_t g_ws_calls;

static void kz2_ws_exit(void)
{
    std::lock_guard<std::mutex> lk(g_ws_print_mu);
    char tag[32]; snprintf(tag, sizeof tag, "exit t=%llus", (unsigned long long)((kz2_ws_now_ms() - g_ws_t0_ms) / 1000));
    kz2_ws_print(stderr, tag, g_ws_mode, &kz2_ws_st, NULL);
}
static int kz2_ws_mode_init(void)
{
    static std::once_flag once;
    std::call_once(once, [] {
        const char* e = getenv("KZ2_WALK_STATE_FILTER");   /* KZ2_WALK_STATE_FILTER=1 skips repeated walker render-state writes, 2 counts them ([walk-state] every 10 s); default 0 = off. */
        const int m = (e && (e[0] == '1' || e[0] == '2') && !e[1]) ? e[0] - '0' : 0;
        if (m) {
            kz2_ws_reg_init();
            g_ws_t0_ms = kz2_ws_now_ms(); g_ws_next_ms = g_ws_t0_ms + 10000;
            atexit(kz2_ws_exit);
            fprintf(stderr, "[walk-state] on (KZ2_WALK_STATE_FILTER=%d): %s; lines every 10 s and at"
                    " exit\n", m, m == 1 ? "repeated render-state writes left out"
                                         : "counting only, the lifted setters write the ring");
        }
        __atomic_store_n(&g_ws_mode, m, __ATOMIC_RELEASE);
    });
    return g_ws_mode;
}
static inline int kz2_ws_mode(void)
{
    const int m = __atomic_load_n(&g_ws_mode, __ATOMIC_ACQUIRE);
    return m >= 0 ? m : kz2_ws_mode_init();
}

/* This host thread's counter row (its guest thread name, looked up once). */
static int kz2_ws_thread(void)
{
    static thread_local int ts = -1;
    if (ts >= 0) return ts;
    std::lock_guard<std::mutex> lk(g_ws_print_mu);
    const char* n = nullptr;
#ifdef _WIN32
    n = ppu_thread_name_for_os_tid(GetCurrentThreadId());
#endif
    char buf[40];
    if (n && *n) snprintf(buf, sizeof buf, "%s", n); else snprintf(buf, sizeof buf, "host-%d", kz2_ws_nthr);
    for (int i = 0; i < kz2_ws_nthr; i++) if (!strcmp(kz2_ws_thr_name[i], buf)) { ts = i; break; }
    if (ts < 0) {
        if (kz2_ws_nthr < KZ2_WS_NTHR) {
            ts = kz2_ws_nthr;
            snprintf(kz2_ws_thr_name[ts], sizeof kz2_ws_thr_name[ts], "%s", buf);
            kz2_ws_nthr++;
            fprintf(stderr, "[walk-state] thread '%s': counter row %d\n", buf, ts);
        } else ts = KZ2_WS_NTHR - 1;   /* shared last row (counts may race) */
    }
    return ts;
}

static void kz2_ws_tick(void)
{
    if ((__atomic_add_fetch(&g_ws_calls, 1u, __ATOMIC_RELAXED) & 1023u) != 0) return;
    const uint64_t now = kz2_ws_now_ms();
    if (now < __atomic_load_n(&g_ws_next_ms, __ATOMIC_RELAXED)) return;
    std::unique_lock<std::mutex> lk(g_ws_print_mu, std::try_to_lock);
    if (!lk.owns_lock() || now < g_ws_next_ms) return;
    g_ws_next_ms = now + 10000;
    char tag[32]; snprintf(tag, sizeof tag, "t=%llus", (unsigned long long)((now - g_ws_t0_ms) / 1000));
    kz2_ws_print(stderr, tag, g_ws_mode, &kz2_ws_st, &kz2_ws_prev);
    memcpy(&kz2_ws_prev, &kz2_ws_st, sizeof kz2_ws_st);
}

static void kz2_ws_run(ppu_context* ctx, int id, int mode)
{
    const uint32_t a[4] = { (uint32_t)ctx->gpr[4], (uint32_t)ctx->gpr[5], (uint32_t)ctx->gpr[6], (uint32_t)ctx->gpr[7] };
    t_ws_setter = kz2_ws_setter_ea[id];
    kz2_ws_setter(ctx, mode, kz2_ws_thread(), (uint32_t)ctx->lr, (uint32_t)ctx->gpr[3], id, a);
    kz2_ws_tick();
}

/* Mode 0 is the first test of every override: the lifted body, nothing else. */
#define KZ2_WS_OVERRIDE(ADDR, ID)                                                     \
    void func_##ADDR(ppu_context* ctx)   /* @0x##ADDR (1.29) */                       \
    {                                                                                 \
        const int mode = kz2_ws_mode();                                               \
        if (__builtin_expect(mode == 0, 1)) { func_##ADDR##__lifted(ctx); return; }   \
        kz2_ws_run(ctx, ID, mode);                                                    \
    }
KZ2_WS_OVERRIDE(00399E98, KZ2_WS_E98)    // @0x00399E98 setter (ctx, method, value & 0xFF)
KZ2_WS_OVERRIDE(00399920, KZ2_WS_920)    // @0x00399920 0x324 colour mask + 0x370
KZ2_WS_OVERRIDE(0039B5E8, KZ2_WS_B5E8)   // @0x0039B5E8 0x1830
KZ2_WS_OVERRIDE(0039B568, KZ2_WS_B568)   // @0x0039B568 0x1834
KZ2_WS_OVERRIDE(00399898, KZ2_WS_898)    // @0x00399898 0xA70
KZ2_WS_OVERRIDE(00399340, KZ2_WS_340)    // @0x00399340 0xA6C
KZ2_WS_OVERRIDE(00399C30, KZ2_WS_C30)    // @0x00399C30 0x310 + 0x36C
KZ2_WS_OVERRIDE(00399B78, KZ2_WS_B78)    // @0x00399B78 0x314 (2 words)
KZ2_WS_OVERRIDE(00399AE0, KZ2_WS_AE0)    // @0x00399AE0 0x320
KZ2_WS_OVERRIDE(00399CC8, KZ2_WS_CC8)    // @0x00399CC8 0x308 (2 words)
KZ2_WS_OVERRIDE(00399DE8, KZ2_WS_DE8)    // @0x00399DE8 0x1D78

/* @0x00398480 (1.29): the command context's buffer-full wrapper (ctx, words): calls the callback at ctx+0xC, returns 1
 * without one. Any call may move the ring (wrap or next segment), so modes 1 and 2 bump the shadow epoch before and
 * after it. Mode 0: the lifted body only. */
void func_00398480(ppu_context* ctx)   // @0x00398480 (1.29)
{
    if (__builtin_expect(kz2_ws_mode() == 0, 1)) { func_00398480__lifted(ctx); return; }
    kz2_ws_note_flush();
    func_00398480__lifted(ctx);
    kz2_ws_note_flush();
}

#endif   /* all twelve overrides announced by the lift */
