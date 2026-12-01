/* KZ2 host test for KZ2 patch 7025 (issue #121): the decaying reserved-line bitmap (KZ2_COH_DECAY_MS).
 *   ./t off  switch unset: a line stays marked after its reservation is consumed (the sticky bitmap, unchanged).
 *   ./t on   KZ2_COH_DECAY_MS set: a sweep unmarks a line with no live reservation; a live reservation, a pinned
 *            line (spu_coh_reserve(NULL, ...)) and a watched line stay marked; a GETLLAR after the sweep marks its
 *            line again, and a PPU store of the same bytes still fails the PUTLLC (Cell semantics); a PPU store to
 *            an unmarked line takes the plain path (no lost-reservation event); marks in several bitmap pages are
 *            all swept; stress: an SPU thread decrements a count with GETLLAR/PUTLLC while the PPU thread
 *            increments its own word of the same line and a third thread sweeps without pause: no update lost.
 * PPU stores go through ppu_memory.h's inline vm_write32 (VM_WRITE_COH), the path the lifted stores share.
 * Built and run by tools/spu/test_coh_decay.sh against work/ps3recomp-patched (SKIP without it). */
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static uint8_t g_guest_mem[1u << 20];
uint8_t* vm_base = g_guest_mem;
uint32_t ppu_vm_size = 0;
#include "spu_channels.c"
#include "ppu_memory.h"

extern unsigned long long g_spu_coh_swept;   /* spu_coherency.c (patch 7025): lines cleared by sweeps */
unsigned long long ps3_ms_now(void) { return 0; }
void ppu_resv_break_store(uint64_t ea) { (void)ea; }
void ps3_ww_report_inline(uint32_t a, uint64_t v, int w) { (void)a; (void)v; (void)w; }
uint32_t g_ww_lo = 0xFFFFFFFFu, g_ww_hi = 0;
int g_resv_store_active = 0;
uint32_t g_barrier_sync_watch = 0;
void (*g_spurs_kernel_hook)(uint32_t) = 0;
uint32_t g_ydkj_spurs_ctx_ea = 0, g_ydkj_real_spurs_ea = 0, g_ydkj_real_taskset_ea = 0, g_ydkj_real_taskid = 0;
void spurs_ef_set_from_spu(uint32_t ea, uint16_t bits) { (void)ea; (void)bits; }
void ydkj_wake_all_event_flags(void) {}
uint64_t spurs_pm_build_context(uint8_t* ls, uint32_t ts, uint32_t t, uint32_t a, uint32_t b)
{ (void)ls; (void)ts; (void)t; (void)a; (void)b; return 0; }
uint32_t g_spu_image_src_ea, g_spu_image_ls_start, g_spu_image_span;
void spu_thread_publish_ctx(uint32_t tid, void* ctx) { (void)tid; (void)ctx; }
__attribute__((weak)) int g_kz2_joblog = 0;
__attribute__((weak)) void kz2_joblog_entry(spu_context* c) { (void)c; }
__attribute__((weak)) void kz2_joblog_get(spu_context* c, uint32_t a, uint32_t b, uint32_t d) { (void)c; (void)a; (void)b; (void)d; }
__attribute__((weak)) void kz2_joblog_put(spu_context* c, uint32_t a, uint32_t b) { (void)c; (void)a; (void)b; }

static int g_pass, g_fail;
#define CHECK(cond, ...) do { if (cond) g_pass++; else { g_fail++; printf("FAIL %d: ", __LINE__); \
    printf(__VA_ARGS__); putchar('\n'); } } while (0)

#define LINE 0x00020000u /* count word at +0x00, PPU's word at +0x40 */
#define LSA 0x1000u
static spu_context g_s;
static void wrch(spu_context* c, uint32_t ch, uint32_t v) { spu_wrch(c, ch, spu_make_preferred_u32(v)); }
static void atomic_cmd(spu_context* c, uint32_t ea, uint32_t cmd)
{ wrch(c, MFC_LSA, LSA); wrch(c, MFC_EAH, 0); wrch(c, MFC_EAL, ea); wrch(c, MFC_Cmd, cmd); }
static uint32_t ls32(spu_context* c, uint32_t o)
{ const uint8_t* p = c->ls + LSA + o; return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) | ((uint32_t)p[2] << 8) | p[3]; }
static void ls32w(spu_context* c, uint32_t o, uint32_t v)
{ uint8_t* p = c->ls + LSA + o; p[0] = (uint8_t)(v >> 24); p[1] = (uint8_t)(v >> 16); p[2] = (uint8_t)(v >> 8); p[3] = (uint8_t)v; }
static uint32_t mem32(uint32_t ea)
{ const uint8_t* p = vm_base + ea; return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) | ((uint32_t)p[2] << 8) | p[3]; }
static int dec_once(void (*between)(void))
{
    atomic_cmd(&g_s, LINE, MFC_GETLLAR_CMD);
    if (between) between();
    ls32w(&g_s, 0, ls32(&g_s, 0) - 1);
    atomic_cmd(&g_s, LINE, MFC_PUTLLC_CMD);
    return (int)g_s.atomic_stat;
}
static void st_count_same(void) { vm_write32(LINE, mem32(LINE)); }
static int g_woke;
static void on_wake(void* o) { (void)o; g_woke++; }

#define STRESS_N 200000
static volatile int g_stop;
static void* ppu_thread(void* a) { (void)a; for (uint32_t i = 1; i <= STRESS_N; i++) vm_write32(LINE + 0x40, i); return NULL; }
static void* spu_thread(void* a)
{
    (void)a;
    for (int i = 0; i < STRESS_N; i++)
        for (;;) {
            atomic_cmd(&g_s, LINE, MFC_GETLLAR_CMD);
            ls32w(&g_s, 0, ls32(&g_s, 0) - 1);
            atomic_cmd(&g_s, LINE, MFC_PUTLLC_CMD);
            if (g_s.atomic_stat == 0) break;
        }
    return NULL;
}
static void* sweep_thread(void* a) { (void)a; unsigned long n = 0; while (!g_stop) { spu_coh_decay_sweep_now(); n++; } return (void*)n; }

int main(int argc, char** argv)
{
    const int on = argc > 1 && !strcmp(argv[1], "on");
    spu_context_init(&g_s, 0);
    g_s.spu_id = 0;
    memset(vm_base + LINE, 0, 128);
    vm_write32(LINE, 10);
    int rc = dec_once(NULL);
    CHECK(rc == 0 && mem32(LINE) == 9, "control: PUTLLC rc=%d count=%u", rc, mem32(LINE));
    CHECK(spu_coh_is_reserved(LINE), "a reserved line is marked");
    if (!on) {
        for (int i = 0; i < 4096; i++) atomic_cmd(&g_s, LINE + 0x1000, MFC_GETLLAR_CMD);   /* no sweep without the switch */
        CHECK(spu_coh_is_reserved(LINE), "switch off: the line stays marked after its reservation is consumed");
        printf("test_coh_decay off: pass=%d fail=%d\n", g_pass, g_fail);
        return g_fail ? 1 : 0;
    }
    /* 1: consumed reservation -> unmarked by a sweep; a PPU store then takes the plain path. */
    spu_coh_decay_sweep_now();
    CHECK(!spu_coh_is_reserved(LINE), "1 a sweep unmarks a line with no live reservation");
    const unsigned long lr0 = g_spu_lr_raise;
    vm_write32(LINE + 0x40, 7);
    CHECK(mem32(LINE + 0x40) == 7 && g_spu_lr_raise == lr0, "1 a store to the unmarked line lands, no event");
    /* 2: a GETLLAR marks it again; a same-bytes PPU store still fails the PUTLLC. */
    rc = dec_once(st_count_same);
    CHECK(rc == 1 && mem32(LINE) == 9, "2 after the sweep, GETLLAR + same-bytes PPU store: PUTLLC rc=%d (want 1)", rc);
    /* 3: a live reservation survives a sweep, and a store still kills it. */
    atomic_cmd(&g_s, LINE, MFC_GETLLAR_CMD);
    spu_coh_decay_sweep_now();
    CHECK(spu_coh_is_reserved(LINE), "3 a live reservation's line stays marked through a sweep");
    st_count_same();
    ls32w(&g_s, 0, ls32(&g_s, 0) - 1);
    atomic_cmd(&g_s, LINE, MFC_PUTLLC_CMD);
    CHECK(g_s.atomic_stat == 1 && mem32(LINE) == 9, "3 the store after the sweep fails the PUTLLC (rc=%u)", g_s.atomic_stat);
    /* 4: pinned and watched lines never decay; the watch still fires. */
    spu_coh_reserve(NULL, LINE + 0x1000);
    spu_coh_watch watch;
    spu_lockline_lock(); spu_coh_watch_add(&watch, LINE + 0x2000, on_wake, NULL); spu_lockline_unlock();
    spu_coh_decay_sweep_now(); spu_coh_decay_sweep_now();
    CHECK(spu_coh_is_reserved(LINE + 0x1000) && spu_coh_is_reserved(LINE + 0x2000), "4 pinned and watched lines stay marked");
    vm_write32(LINE + 0x2000, 1);
    CHECK(g_woke == 1, "4 the watch fires after sweeps (%d)", g_woke);
    spu_lockline_lock(); spu_coh_watch_remove(&watch); spu_lockline_unlock();
    /* 5: marks in several bitmap pages (one page = 4 MiB of guest space) are all swept. */
    spu_context other; spu_context_init(&other, 1); other.spu_id = 1;
    const uint32_t far[] = { 0x01000000u, 0x14000080u, 0x15FFFF80u, 0xD0000000u };
    for (unsigned i = 0; i < 4; i++) spu_coh_reserve(&other, far[i]);
    const unsigned long long sw0 = g_spu_coh_swept;
    spu_coh_decay_sweep_now();
    int any = 0; for (unsigned i = 0; i < 4; i++) any |= spu_coh_is_reserved(far[i]);
    CHECK(!any && g_spu_coh_swept - sw0 >= 4, "5 marks in four pages swept (cleared %llu)", g_spu_coh_swept - sw0);
    spu_coh_unregister(&other);
    /* 6: stress with a sweeper running all the time. */
    memset(vm_base + LINE, 0, 128);
    vm_write32(LINE, STRESS_N);
    pthread_t p, s, w;
    pthread_create(&w, NULL, sweep_thread, NULL);
    pthread_create(&s, NULL, spu_thread, NULL);
    pthread_create(&p, NULL, ppu_thread, NULL);
    pthread_join(p, NULL); pthread_join(s, NULL);
    g_stop = 1; void* nsw; pthread_join(w, &nsw);
    printf("stress: count %u (want 0), PPU word %u (want %u), %lu sweeps\n", mem32(LINE), mem32(LINE + 0x40), STRESS_N,
           (unsigned long)(uintptr_t)nsw);
    CHECK(mem32(LINE) == 0 && mem32(LINE + 0x40) == STRESS_N, "6 stress lost an update");
    CHECK((uintptr_t)nsw > 100, "6 the sweeper ran (%lu sweeps)", (unsigned long)(uintptr_t)nsw);
    printf("test_coh_decay on: pass=%d fail=%d\n", g_pass, g_fail);
    return g_fail ? 1 : 0;
}
